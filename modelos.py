class Camion:
    def __init__(self, peso, estado='Esperando'):
        self.peso = peso
        self.estado = estado
        self.descargado = 0.0


class Silo:
    def __init__(self):
        self.estado = 'Libre'
        self.cantidad = 0.0
        self.capacidad = 23.0
        self.tiempo_ultimo_cambio = 0.0  # Nuevo: para rastrear cambios de estado


class Aspiradora:
    def __init__(self):
        self.estado = 'Libre'