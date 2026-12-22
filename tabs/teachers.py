from PyQt5.QtWidgets import QWidget, QVBoxLayout, QComboBox, QGridLayout,\
      QLabel, QInputDialog, QMessageBox, QPushButton, QHBoxLayout, QDialogButtonBox, QSpinBox, \
      QCheckBox
from PyQt5 import QtCore
from data import Data, Teacher
from sqlalchemy.exc import IntegrityError
from functions import display_hour

cell_style = 'border: 1px solid black;'

class AvailabilityCell(QWidget):
    def __init__(self, row, col):
        super().__init__()
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_StyledBackground)
        self.setStyleSheet(cell_style)
        self.setMouseTracking(True)
        self.mouseMoveEvent= self.moved
        self.row = row
        self.col = col
        self.available = False
        self.mousePressEvent=self.clicked

    def set_highlight(self, highlight):
        self.setStyleSheet(cell_style + f'background: {"pink" if highlight else "white"}')
    
    def show_true_color(self):
        self.setStyleSheet(cell_style + f'background: {"red" if self.available else "white"}')


    def clicked(self, event):
        parent: AvFrame = self.parent()
        parent.change_availability = not parent.change_availability
        if parent.change_availability:
            parent.availability_mode = not self.available
            parent.start_highlight(self.row, self.col)
        else:
            parent.set_availability(self.row, self.col)

    def moved(self, event):
        if self.parent().change_availability:
            self.parent().highlight_to(self.row, self.col)
        
class AvFrame(QWidget):
    def __init__(self):
        super().__init__()
        self.change_availability = False
        self.availability = QGridLayout()
        self.availability.setSpacing(0)
        headers = 'Godzina: Poniedziałek: Wtorek: Środa: Czwartek: Piątek:'.split()
        for col, head in enumerate(headers):
            cell = QLabel(head)
            cell.setStyleSheet(cell_style)
            self.availability.addWidget(cell, 0, col)

        for n in range(8,16):
            cell_1 = QLabel(f'{n}:00-{n}:30')
            cell_2 = QLabel(f'{n}:30-{n+1}:00')
            cell_1.setStyleSheet(cell_style)
            cell_2.setStyleSheet(cell_style)
            row = (n-8)*2+1
            self.availability.addWidget(cell_1, row, 0)
            self.availability.addWidget(cell_2, row+1, 0)

        for col in range(1,6):
            for row in range(1,17):
                cell = AvailabilityCell(row, col)
                self.availability.addWidget(cell, row, col)

        self.setLayout(self.availability)

    
    def start_highlight(self, row, col):
        self.s_row = row
        self.s_col = col

    def highlight_to(self, e_row, e_col):
        s_row = min(self.s_row, e_row)
        e_row = max(self.s_row, e_row)
        s_col = min(self.s_col, e_col)
        e_col = max(self.s_col, e_col)
        for row in range(1,17):
            for col in range(1,6):
                if s_row <= row and row <= e_row and \
                   s_col <= col and col <= e_col:
                    self.availability.itemAtPosition(row, col).widget().set_highlight(self.availability_mode)
                else:
                    self.availability.itemAtPosition(row, col).widget().show_true_color()

    def set_availability(self, e_row, e_col):
        s_row = min(self.s_row, e_row)
        e_row = max(self.s_row, e_row)
        s_col = min(self.s_col, e_col)
        e_col = max(self.s_col, e_col)
        for row in range(1,17):
            for col in range(1,6):
                if s_row <= row and row <= e_row and \
                    s_col <= col and col <= e_col:
                    self.availability.itemAtPosition(row, col).widget().available = self.availability_mode
                self.availability.itemAtPosition(row, col).widget().show_true_color()
        self.parent().parent().save_av()

class TeachersWidget(QWidget):
    def __init__(self,parent):
        super().__init__(parent=parent)
        self.db:Data = parent.db

        layout= QVBoxLayout()
        top_row = QHBoxLayout()
        self.list = QComboBox(self)
        self.list.currentIndexChanged.connect(self.load_teacher_av)
        self.list.setEditable(True)
        self.list.setInsertPolicy(QComboBox.InsertAtCurrent)
        self.list.lineEdit().editingFinished.connect(self.update_teacher_name)
        top_row.addWidget(self.list)

        self.new_teacher_btn = QPushButton('Dodaj Nauczyciela')
        self.new_teacher_btn.clicked.connect(self.new_teacher)
        top_row.addWidget(self.new_teacher_btn)

        layout.addLayout(top_row)

        container = QWidget()
        container_layout = QHBoxLayout()
        container.setLayout(container_layout)

        self.frame = AvFrame()
        self.frame.setMinimumWidth(1000)
        container_layout.addWidget(self.frame)

        layout.addWidget(container)
        if not self.list.currentText():
            self.frame.hide()

        self.right_column = QVBoxLayout()
        container_layout.addLayout(self.right_column)

        hours_row = QHBoxLayout()
        hours_row.addWidget(QLabel('Godziny pracy:'))
        self.hours_spin = QSpinBox()
        self.hours_spin.valueChanged.connect(self.update_teacher_working_hours)
        hours_row.addWidget(self.hours_spin)
        hours_row.addStretch()

        self.time_stats_widget = QWidget()
        self.right_column.addWidget(self.time_stats_widget)
        # right_column.addWidget(QLabel('Przedmioty'))

        self.assign_duties = QCheckBox('Przydzielaj dyżury')
        self.assign_duties.toggled.connect(self.update_teacher_assign_duties)
        self.right_column.addWidget(self.assign_duties)

        self.right_column.addLayout(hours_row)
        self.right_column.addStretch()

        self.button_row = QDialogButtonBox()
        del_teacher_btn = self.button_row.addButton('Usuń nauczyciela', QDialogButtonBox.ButtonRole.ActionRole)
        del_teacher_btn.clicked.connect(self.del_teacher)
        layout.addWidget(self.button_row)
        self.setLayout(layout)
        self.load_data(self.db)

    def new_teacher(self):
        teacher_name, ok = QInputDialog.getText(self, 'Dodaj Nauczyciela', 'Nauczyciel:')
        if ok and teacher_name:
            try:
                teacher = self.db.create_teacher(teacher_name)
                self.list.addItem(teacher_name, teacher)
                self.list.setCurrentIndex(self.list.count()-1)
            except IntegrityError:
                QMessageBox.warning(self, 'Uwaga', 'Taki nauczyciel już istnieje')

    def update_teacher_name(self):
        teacher_name = self.list.currentText()
        teacher = self.list.currentData()
        if not teacher:
            return False
        try:
            self.db.update_teacher_name(teacher, teacher_name)
        except IntegrityError:
            QMessageBox.warning(self, 'Uwaga', 'Taki nauczyciel już istnieje')
        self.load_data(self.db)



    def del_teacher(self):
        teacher = self.list.currentData()
        if QMessageBox.question(self, 'Uwaga', f'Czy na pewno chcesz usunąć: {teacher.name}') != QMessageBox.StandardButton.Yes:
                return False
        self.list.removeItem(self.list.currentIndex())
        self.db.delete_teacher(teacher)
        

    def load_teacher_av(self):
        teacher: Teacher = self.list.currentData()
        if not teacher:
            self.frame.hide()
            return False
        self.frame.show()
        av = self.db.read_teacher_av(teacher)
        for row in range(1,17):
            for col in range(1,6):
                cell = self.frame.availability.itemAtPosition(row, col).widget()
                cell.available = av[col-1]>>row-1 & 1
                cell.show_true_color()
        self.hours_spin.blockSignals(True)
        self.hours_spin.setValue(teacher.working_hours)
        self.hours_spin.blockSignals(False)
        self.assign_duties.blockSignals(True)
        self.assign_duties.setChecked(teacher.assign_duties)
        self.assign_duties.blockSignals(False)
        self.load_time_stats()

    def save_av(self):
        teacher = self.list.currentData()
        if not teacher:
            return False
        av = [0] * 5
        for row in range(16):
            for col in range(5):
                val = self.frame.availability.itemAtPosition(row+1, col+1).widget().available
                av[col] |= val << row
        self.db.update_teacher_av(teacher, av)

    def update_teacher_working_hours(self, hours):
        self.db.update_teacher_working_hours(self.list.currentData(), hours)
        self.load_time_stats()

    def update_teacher_assign_duties(self, assign):
        self.db.update_teacher_assign_duties(self.list.currentData(), assign)

    def load_time_stats(self):
        teacher = self.list.currentData()
        if not teacher:
            return
        self.time_stats_widget.deleteLater()
        self.time_stats_widget = QWidget()
        self.right_column.insertWidget(3, self.time_stats_widget)
        grid = QGridLayout()
        self.time_stats_widget.setLayout(grid)
        total, les_t, dut_t, br_t, perc = teacher.time_stats()
        grid.addWidget(QLabel('Łączny czas pracy:'), 0, 0)
        grid.addWidget(QLabel(f'{display_hour(total, False)} ({perc}%)'), 0, 1)
        grid.addWidget(QLabel('Lekcje:'), 1, 0)
        grid.addWidget(QLabel(display_hour(les_t, False)), 1, 1)
        grid.addWidget(QLabel('Dyżury'), 2, 0)
        grid.addWidget(QLabel(display_hour(dut_t, False)), 2, 1)
        grid.addWidget(QLabel('Przerwy'), 3, 0)
        grid.addWidget(QLabel(display_hour(br_t, False)))



    def load_data(self, db):
        opened_teacher = self.list.currentIndex()
        self.db = db
        self.list.clear()
        for teacher in self.db.all_teachers():
            self.list.addItem(teacher.name, teacher)
        if self.list.currentText():
            self.frame.show()
        if opened_teacher > 0:
            self.list.setCurrentIndex(opened_teacher)
            print(opened_teacher)
        else:
            self.list.setCurrentIndex(0)
            print('first')
