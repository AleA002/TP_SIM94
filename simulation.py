import random
from modelos import Camion, Silo, Aspiradora

class Simulation:
    def __init__(self, n_iteraciones):
        # Parámetros iniciales
        self.n_iteraciones = n_iteraciones
        self.actual_time = 0.0
        self.ult_llegada = 0.0
        self.ult_evento_time = 0.0
        self.silos = [Silo() for _ in range(4)]
        self.aspiradora = Aspiradora()
        self.camiones = []
        self.cola_espera = [] # Cola de espera para camiones
        self.eventos = []
        self.data_rows = []
        self._generar_fila_inicial()  # Ahora es la primera fila (0)
        self.consumption_silo_idx = None
        self.fin_consumo_time = float('inf')

        # Columnas para la tabla de resultados
        self.columns = self._init_columns()

        # Generar fila inicial ANTES de programar eventos
        self._generar_fila_inicial()
        
        # Programar primera llegada (usando los valores de la fila inicial)
        self._programar_prox_evento(rnd=self.rnd_inicial, base_time=0.0)

        # Ejecutar simulación completa
        self.run_simulation()

    def _generar_fila_inicial(self):
        # Generar RND para primera llegada
        self.rnd_inicial = random.random()
        time_entre = 5 + self.rnd_inicial * 4
        
        # Construir fila inicial
        fila_inicial = [
            "Inicial",          # Evento
            "0.00",             # Reloj
            f"{self.rnd_inicial:.3f}",  # RND_llegada
            f"{time_entre:.3f}",        # Time_entre
            f"{time_entre:.2f}",        # Prox_llegada (0 + time_entre)
            "", "", "", "",             # RND_peso, Peso_camion, Fin_descarga, Cambio_silo
            "Libre"             # Aspiradora
        ]
        
        # Estados de los 4 silos (Libre y 0.00)
        for _ in range(4):
            fila_inicial += ["Libre", "0.00"]
        
        # Agregar fila inicial como primer elemento
        self.data_rows = [fila_inicial]


    def _init_columns(self):
        cols = [
            'Evento','Reloj','RND_llegada','Time_entre','Prox_llegada',
            'RND_peso','Peso_camion','Fin_descarga','Cambio_silo','Aspiradora'
        ]
        for i in range(1, 5):
            cols.append(f'Silo{i} Estado')
            cols.append(f'Silo{i} Cantidad')
        return cols

    def run_simulation(self):
        count = 0
        while count < self.n_iteraciones and self.eventos:
            time, tipo, datos = self.eventos.pop(0)
            # Actualizar consumo antes de manejar el evento
            self._update_consumption(time)
            self.ult_evento_time = time
            self.actual_time = time

            if tipo == 'llegada_camion':
                self._handle_llegada_cam(datos)
            elif tipo == 'fin_descarga':
                self._handle_fin_descarga(datos)
            elif tipo == 'cambio_silo':
                self._handle_cambio_silo(datos)
            elif tipo == 'fin_consumo':
                self._handle_fin_consumo(datos)

            self.data_rows.append(self.build_row(tipo, datos))
            count += 1

        self.data_rows.append(self.build_row('fin_simulacion', {}))

    def _handle_llegada_cam(self, datos):
        datos['time_entre'] = self.actual_time - self.ult_llegada
        self.ult_llegada = self.actual_time
        rnd_lleg = random.random()
        datos['prox_llegada'] = self.actual_time + (5 + rnd_lleg * 4)

        rnd_peso = random.random()
        peso = 10 if rnd_peso < 0.5 else 12
        datos.update({'rnd_llegada': rnd_lleg, 'rnd_peso': rnd_peso, 'peso': peso})

        cam = Camion(peso)
        self.camiones.append(cam)
        cam_idx = len(self.camiones) - 1

        col_estado = f'Camion{cam_idx+1} Estado'
        col_desc = f'Camion{cam_idx+1} a_descargar'
        if col_estado not in self.columns:
            self.columns += [col_estado, col_desc]

        if self._puede_iniciar_descarga():
            self._inicio_descarga(cam_idx, peso, datos)
        else:
            cam.estado = 'Esperando'
            self.cola_espera.append(cam_idx)

        self._programar_prox_evento(rnd=rnd_lleg, base_time=self.actual_time)

    def _handle_fin_descarga(self, datos):
        cam = self.camiones[datos['cam_idx']]
        sil = self.silos[datos['silo_idx']]

        cam.descargado += datos['a_desc']
        sil.cantidad += datos['a_desc']
        sil.estado = 'Lleno' if abs(sil.cantidad - sil.capacidad) < 1e-6 else 'Lleno Parcial'
        self.aspiradora.estado = 'Libre'

        # Cambio de silo si queda resto
        if datos['restante'] > 0:
            time_cambio = self.actual_time + 0.10
            self.eventos.append((time_cambio, 'cambio_silo', datos))
            self.eventos.sort(key=lambda e: e[0])

        cam.estado = ''
        self._serve_waiting_queue()

        # Iniciar consumo si el silo quedó lleno y no hay consumo activo
        if sil.estado == 'Lleno' and self.consumption_silo_idx is None:
            self.consumption_silo_idx = datos['silo_idx']
            sil.estado = 'Siendo Usado'
            self._programar_prox_consumo()

    def _handle_cambio_silo(self, datos):
        cam = self.camiones[datos['cam_idx']]
        rem = datos['restante']
        for i, s in enumerate(self.silos):
            if s.estado in ('Libre', 'Lleno Parcial') and s.cantidad < s.capacidad:
                espacio = s.capacidad - s.cantidad
                a_desc = min(rem, espacio)
                fin = self.actual_time + (a_desc / 5)

                s.estado = 'Siendo Llenado'
                self.aspiradora.estado = 'Ocupada'
                cam.estado = 'Descargando'

                self.eventos.append((fin, 'fin_descarga', {
                    'cam_idx': datos['cam_idx'],
                    'silo_idx': i,
                    'a_desc': a_desc,
                    'restante': rem - a_desc
                }))
                self.eventos.sort(key=lambda e: e[0])
                break

    def _handle_fin_consumo(self, datos):
        silo_idx = datos['silo_idx']
        sil = self.silos[silo_idx]
        sil.cantidad = 0.0
        sil.estado = 'Libre'
        self.consumption_silo_idx = None

        for j, next_s in enumerate(self.silos):
            if next_s.cantidad > 0:
                self.consumption_silo_idx = j
                next_s.estado = 'Siendo Usado'
                self._programar_prox_consumo()
                break

    def _puede_iniciar_descarga(self):
        if self.aspiradora.estado != 'Libre':
            return False
        return any(
            s.estado in ('Libre', 'Lleno Parcial') and s.cantidad < s.capacidad
            for s in self.silos
        )

    def _inicio_descarga(self, cam_idx, peso, datos):
        for i, s in enumerate(self.silos):
            if s.estado in ('Libre', 'Lleno Parcial') and s.cantidad < s.capacidad:
                espacio = s.capacidad - s.cantidad
                a_desc = min(peso, espacio)
                fin = self.actual_time + (a_desc / 5)

                s.estado = 'Siendo Llenado'
                self.aspiradora.estado = 'Ocupada'
                self.camiones[cam_idx].estado = 'Descargando'
                datos['fin_descarga'] = fin

                self.eventos.append((fin, 'fin_descarga', {
                    'cam_idx': cam_idx,
                    'silo_idx': i,
                    'a_desc': a_desc,
                    'restante': peso - a_desc
                }))
                self.eventos.sort(key=lambda e: e[0])
                break

    def _serve_waiting_queue(self):
        if self.cola_espera and self._puede_iniciar_descarga():
            next_cam = self.cola_espera.pop(0)
            datos = {'peso': self.camiones[next_cam].peso}
            self._inicio_descarga(next_cam, self.camiones[next_cam].peso, datos)

    def _update_consumption(self, time):
        if self.consumption_silo_idx is not None:
            sil = self.silos[self.consumption_silo_idx]
            delta = time - self.ult_evento_time
            if sil.cantidad <= 0:
                sil.estado = 'Libre'
                self.consumption_silo_idx = None
                return
            tiempo_hasta_vacio = sil.cantidad / 0.5
            if tiempo_hasta_vacio <= delta:
                sil.cantidad = 0.0
                sil.estado = 'Libre'
                self.consumption_silo_idx = None
            else:
                sil.cantidad = max(0.0, sil.cantidad - 0.5 * delta)

    def _programar_prox_consumo(self):
        if self.consumption_silo_idx is not None:
            sil = self.silos[self.consumption_silo_idx]
            tiempo_consumo = sil.cantidad / 0.5
            self.fin_consumo_time = self.actual_time + tiempo_consumo
            if not self._evento_ya_programado('fin_consumo', self.fin_consumo_time, self.consumption_silo_idx):
                self.eventos.append((self.fin_consumo_time, 'fin_consumo', {
                    'silo_idx': self.consumption_silo_idx
                }))
            self.eventos.sort(key=lambda e: e[0])

    def _programar_prox_evento(self, rnd=None, base_time=None):
        if rnd is None:
            rnd = random.random()
        if base_time is None:
            base_time = self.actual_time
        t = base_time + (5 + rnd * (9 - 5))

        """# Solo para debug: verificar que usa el RND inicial en primera programación
        if base_time == 0.0:
            print(f"[DEBUG] Primera llegada programada en t={t:.2f} usando RND={rnd:.3f}")
        """
        self.eventos.append((t, 'llegada_camion', {'rnd_llegada': rnd, 'time_entre': None}))
        self.eventos.sort(key=lambda e: e[0])

    def _evento_ya_programado(self, tipo_evento, tiempo, silo_idx, tol=1e-6):
        for e in self.eventos:
            if e[1] == tipo_evento and abs(e[0] - tiempo) < tol and e[2].get('silo_idx') == silo_idx:
                return True
        return False

    def build_row(self, evento, datos):
        # Para la fila inicial, usar los datos ya existentes
        if evento == "Inicial":
            return self.data_rows[0]
        
        row = [
            evento,
            f"{self.actual_time:.2f}",
            f"{datos.get('rnd_llegada',''):.3f}" if datos.get('rnd_llegada') else '',
            f"{datos.get('time_entre',''):.3f}" if datos.get('time_entre') else '',
            f"{datos.get('prox_llegada',''):.2f}" if datos.get('prox_llegada') else '',
            f"{datos.get('rnd_peso',''):.3f}" if datos.get('rnd_peso') else '',
            f"{datos.get('peso','')}",
            f"{datos.get('fin_descarga',''):.2f}" if datos.get('fin_descarga') else '',
            f"{datos.get('cambio_silo',''):.2f}" if datos.get('cambio_silo') and evento != 'cambio_silo' else '',
            self.aspiradora.estado
        ]
        for s in self.silos:
            row += [s.estado, f"{s.cantidad:.2f}"]
        for cam in self.camiones:
            restante = cam.peso - cam.descargado
            row += [cam.estado, f"{restante:.2f}"]
        while len(row) < len(self.columns):
            row.append("")
        return row
