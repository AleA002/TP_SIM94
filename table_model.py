# table_model.py
# Implementación de QAbstractTableModel para mostrar la simulación

from PyQt5.QtCore import Qt, QAbstractTableModel, QVariant
from PyQt5.QtGui import QColor, QFont

class SimTableModel(QAbstractTableModel):
    """
    Modelo de tabla para presentar filas de simulación.
    Alterna colores de fondo y centra textos.
    """
    def __init__(self, columns, data_rows, first_row_number=1):
        super().__init__()
        self.columns = columns
        self.data_rows = data_rows
        self.first_row_number = first_row_number  # Guardar número inicial
        self.highlight_color = QColor(240, 248, 255)  # Color azul claro para filas alternas
        self.header_font = QFont()
        self.header_font.setBold(True)

    def rowCount(self, parent=None):
        return len(self.data_rows)

    def columnCount(self, parent=None):
        return len(self.columns)

    def data(self, index, role):
        if not index.isValid():
            return QVariant()
        
        row_idx = index.row()
        col_idx = index.column()

        # Manejar fila de fin de simulación
        if row_idx >= len(self.data_rows) or col_idx >= len(self.data_rows[row_idx]):
            return QVariant()

        value = self.data_rows[row_idx][col_idx]

        if role == Qt.DisplayRole:
            return str(value) if value is not None else ""

        if role == Qt.BackgroundRole:
            return self.highlight_color if row_idx % 2 == 0 else QColor(255, 255, 255)

        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter

        if role == Qt.FontRole and col_idx == 0:
            font = QFont()
            font.setBold(True)
            return font

        return QVariant()


    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                # Encabezados de columna (nombres de variables)
                return self.columns[section]
            else:
                # Numeración de filas (vertical)
                return str(section)
                
        if role == Qt.FontRole:
            return self.header_font
                
        if role == Qt.BackgroundRole:
            return QColor(220, 220, 220)
            
        if role == Qt.TextAlignmentRole:
            return Qt.AlignCenter
            
        return super().headerData(section, orientation, role)

    def flags(self, index):
        return Qt.ItemIsEnabled | Qt.ItemIsSelectable