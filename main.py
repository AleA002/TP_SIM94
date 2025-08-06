# main.py
# Punto de entrada: crea QApplication, pide iteraciones y lanza UI

import sys
from PyQt5.QtWidgets import (QApplication, QInputDialog, QTableView, 
                            QVBoxLayout, QWidget, QScrollArea)
from PyQt5.QtCore import Qt
from simulation import Simulation
from table_model import SimTableModel

class MainWindow(QWidget):
    def __init__(self, columns, data_rows, first_row_number=1):
        super().__init__()
        self.columns = columns
        self.data_rows = data_rows
        self.first_row_number = first_row_number
        self.initUI()
        
    def initUI(self):
        # Crear tabla con modelo
        self.table = QTableView()
        self.model = SimTableModel(
            columns=self.columns,
            data_rows=self.data_rows,
            first_row_number=self.first_row_number  # Pasar al modelo
        )
        self.table.setModel(self.model)
        
        # Configurar tabla
        self.table.setSizeAdjustPolicy(QScrollArea.AdjustToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(25)
        self.table.setAlternatingRowColors(True)
        
        # Layout principal
        layout = QVBoxLayout()
        layout.addWidget(self.table)
        self.setLayout(layout)
        
        # Configurar ventana
        self.setWindowTitle("Simulación de Fábrica de Galletitas")
        self.resize(1200, 600)
        self.show()

if __name__ == "__main__":
    # Crear aplicación Qt
    app = QApplication(sys.argv)
    
    # 1. Pedir parámetros (n, i, j) donde:
    #    - n: iteraciones totales a simular
    #    - j: iteración inicial (desde cuál empezar a mostrar)
    #    - i: iteración final (hasta cuál mostrar)
    n, ok_n = QInputDialog.getInt(None, "Iteraciones totales", "Total a simular (n):", min=1, value=100)
    j, ok_j = QInputDialog.getInt(None, "Iteración inicial", "Mostrar desde iteración (j):", min=0, max=n, value=0)
    i, ok_i = QInputDialog.getInt(None, "Última fila", "Mostrar hasta la fila:", min=j, max=n, value=min(j+9, n))  # Asegura que i >= j
    
    if not (ok_n and ok_j and ok_i):
        sys.exit(0)
    
    # 2. Ejecutar simulación completa
    sim = Simulation(n)
    
    # 3. Filtrar por rango (ajuste índices base-0)
    start_idx = j - 1  # Convertir a índice base-0
    end_idx = start_idx + i
    filtered_rows = sim.data_rows[j: i+1]
    #first_row_number = j  # La primera fila visible será j
    
    # 4. Pasar datos CON offset de numeración
    window = MainWindow(
        columns=sim.columns,
        data_rows=filtered_rows,
        first_row_number=j  # Número de la primera fila (base-1)
    )

    """# --- DEBUG: Mostrar todas las filas generadas ---
    print("\n" + "═"*80)
    print(f"DEBUG: TODAS LAS ITERACIONES SIMULADAS (Total={len(sim.data_rows)})")
    print("═"*80)

    for idx, row in enumerate(sim.data_rows, 1):  # enumerate empieza en 1
        evento = row[0] if len(row) > 0 else "N/A"
        reloj = row[1] if len(row) > 1 else "N/A"
        
        # Destacar filas filtradas
        es_fila_filtrada = (j <= idx <= i)
        prefix = ">>> " if es_fila_filtrada else "    "
        
        print(f"{prefix}Fila {idx:3d} | Evento: {evento:15} | Reloj: {reloj:7} | Estado Silos: {row[10] if len(row)>10 else 'N/A'}")

    print("═"*80)
    print(f"FILTRADO: Mostrando filas {j} a {i} (Total filtradas: {len(filtered_rows)})")
    print("═"*80 + "\n")"""


    sys.exit(app.exec_())