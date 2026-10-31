#!/usr/bin/env python3
import sys
import os
import subprocess
from PyQt6.QtWidgets import (
    QApplication, QDialog, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QCheckBox, QPushButton, QTabWidget,
    QWidget, QGroupBox, QFileDialog, QMessageBox, QSpinBox
)
from PyQt6.QtCore import Qt

class WinRARArchiveDialog(QDialog):
    """Ventana de diálogo avanzada y funcional conectada exclusivamente al comando 'rar' de Linux"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("RARGUI Advanced v0.9")
        self.setFixedSize(520, 490)
        self.archive_password = ""

        # Estilo visual adaptado
        self.setStyleSheet("""
            QDialog {
                background-color: #f0f0f0;
                color: #000000;
            }
            QLabel, QCheckBox, QGroupBox {
                color: #000000;
                font-size: 11px;
            }
            QLineEdit, QComboBox {
                border: 1px solid #b0b0b0;
                border-radius: 2px;
                padding: 3px;
                background-color: #ffffff;
                color: #000000;
            }
            QPushButton {
                background-color: #e1e1e1;
                border: 1px solid #adadad;
                border-radius: 2px;
                padding: 4px 12px;
                color: #000000;
            }
            QPushButton:hover {
                background-color: #e5f1fb;
                border: 1px solid #0078d7;
            }
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background: #f0f0f0;
            }
        """)

        main_layout = QVBoxLayout(self)

        # Sistema de Pestañas
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Pestaña General
        general_tab = QWidget()
        self.init_general_tab(general_tab)
        self.tabs.addTab(general_tab, "General")

        # Pestañas secundarias simuladas
        self.tabs.addTab(self.create_placeholder_tab("Advanced settings coming soon..."), "Advanced")
        self.tabs.addTab(self.create_placeholder_tab("Options configuration coming soon..."), "Options")
        self.tabs.addTab(self.create_placeholder_tab("Files filtering coming soon..."), "Files")
        self.tabs.addTab(self.create_placeholder_tab("Backup options coming soon..."), "Backup")
        self.tabs.addTab(self.create_placeholder_tab("Time stamps configuration coming soon..."), "Time")
        self.tabs.addTab(self.create_placeholder_tab("Archive comments coming soon..."), "Comment")

        # Botones inferiores
        bottom_layout = QHBoxLayout()
        btn_accept = QPushButton("Aceptar")
        btn_cancel = QPushButton("Cancelar")
        btn_help = QPushButton("Ayuda")

        btn_accept.clicked.connect(self.on_accept_clicked)
        btn_cancel.clicked.connect(self.reject)
        
        bottom_layout.addStretch()
        bottom_layout.addWidget(btn_accept)
        bottom_layout.addWidget(btn_cancel)
        bottom_layout.addWidget(btn_help)

        main_layout.addLayout(bottom_layout)

    def create_placeholder_tab(self, message):
        """Crea una pestaña vacía con un mensaje estético de 'Próximamente'"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        label = QLabel(message)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        # Estilo sutil para el texto de aviso
        label.setStyleSheet("color: #7f7f7f; font-size: 12px; font-style: italic;")
        
        layout.addStretch()
        layout.addWidget(label)
        layout.addStretch()
        return tab

    def open_password_dialog(self):
        """Abre un diálogo para introducir y confirmar la contraseña"""
        from PyQt6.QtWidgets import QInputDialog
        
        password, ok = QInputDialog.getText(
            self, "Enter password", "Enter password:", QLineEdit.EchoMode.Password
        )
        if ok:
            if password:
                confirm, ok_conf = QInputDialog.getText(
                    self, "Reenter password", "Reenter password:", QLineEdit.EchoMode.Password
                )
                if ok_conf and password == confirm:
                    self.archive_password = password
                    QMessageBox.information(self, "Password", "Password successfully set for this archive.")
                else:
                    QMessageBox.warning(self, "Error", "Passwords do not match. Password not set.")
                    self.archive_password = ""
            else:
                self.archive_password = ""

    def init_general_tab(self, tab):
        layout = QVBoxLayout(tab)

        # 1. ORIGEN: Archivo o carpeta a comprimir
        layout.addWidget(QLabel("Source file or folder"))
        name_layout = QHBoxLayout()
        self.source_edit = QLineEdit()
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self.browse_source)
        name_layout.addWidget(self.source_edit)
        name_layout.addWidget(btn_browse)
        layout.addLayout(name_layout)

        # Fila intermedia: Profiles y Update mode
        # Fila intermedia usando QGridLayout para alinear perfecto etiquetas y controles
        mid_layout = QGridLayout()
        mid_layout.setContentsMargins(0, 0, 0, 0)

        # Fila 0: Las etiquetas ("Profiles..." y "Update mode")
        lbl_profiles = QLabel("Profiles...")
        lbl_update = QLabel("Update mode")
        
        mid_layout.addWidget(lbl_profiles, 0, 0)
        mid_layout.addWidget(lbl_update, 0, 1)

        # Fila 1: Los controles (El botón "Profiles..." y el ComboBox de update mode)
        btn_profiles = QPushButton("Profiles...")
        btn_profiles.setFixedWidth(240)  # Ancho compacto estilo WinRAR
        btn_profiles.clicked.connect(self.show_profiles_message)
        
        self.update_combo = QComboBox()
        self.update_combo.addItems([
            "Add and replace files",
            "Add and update files",
            "Freshen existing files only",
            "Ask before overwrite",
            "Skip existing files",
            "Synchronize archive contents"
        ])
        
        mid_layout.addWidget(btn_profiles, 1, 0)
        mid_layout.addWidget(self.update_combo, 1, 1)

        # Hacemos que la columna del ComboBox se expanda para ocupar el ancho restante
        mid_layout.setColumnStretch(1, 1)

        layout.addLayout(mid_layout)

        # Layout de 2 columnas inferiores
        columns_layout = QHBoxLayout()

        # Columna Izquierda (Métodos, Diccionario, Volúmenes - sin sección de formatos)
        left_col = QVBoxLayout()

        left_col.addWidget(QLabel("Compression method"))
        self.method_combo = QComboBox()
        self.method_combo.addItems(["Store", "Fastest", "Fast", "Normal", "Good", "Best"])
        self.method_combo.setCurrentIndex(3) # Normal
        left_col.addWidget(self.method_combo)

        left_col.addWidget(QLabel("Dictionary size"))
        dict_layout = QHBoxLayout()
        self.dict_combo = QComboBox()
        self.dict_combo.addItems(["64", "32", "16", "8", "4", "2", "1"])
        self.dict_combo.setCurrentIndex(1) # 32 MB por defecto
        dict_layout.addWidget(self.dict_combo)
        dict_layout.addWidget(QLabel("MB"))
        left_col.addLayout(dict_layout)

        left_col.addWidget(QLabel("Split to volumes, size"))
        vol_layout = QHBoxLayout()
        self.vol_combo = QComboBox()
        self.vol_combo.setEditable(True)  # Permite escribir manualmente
        self.vol_combo.addItems([
            "", 
            "10 MB", 
            "100 MB", 
            "1457 KB (Floppy)",
            "700 MB (CD)", 
            "4480 MB (DVD)",
            "23168 MB (BD-RE)",
            "46336 MB (BD-50)",
            "102400 MB (BDXL)"
        ])
        vol_layout.addWidget(self.vol_combo)
        left_col.addLayout(vol_layout)

        columns_layout.addLayout(left_col, 1)

        # Columna Derecha (Opciones de compresión / Checkboxes exclusivos de RAR)
        options_group = QGroupBox("Archiving options")
        options_layout = QVBoxLayout(options_group)
        
        self.chk_delete = QCheckBox("Delete files after archiving")
        self.chk_sfx = QCheckBox("Create SFX archive")
        self.chk_solid = QCheckBox("Create solid archive")
        self.chk_solid.setChecked(True) # RAR por defecto es sólido
        recovery_layout = QHBoxLayout()
        self.chk_recovery = QCheckBox("Add recovery record")
        self.spin_recovery = QSpinBox()
        self.spin_recovery.setRange(1, 99)
        self.spin_recovery.setValue(3)  # Por defecto 3
        self.spin_recovery.setSuffix("%")
        self.spin_recovery.setFixedWidth(55)
        self.spin_recovery.setVisible(False) # Oculto por defecto ya que no está marcado
        
        # Conectar el checkbox para mostrar/ocultar el spinbox
        self.chk_recovery.toggled.connect(self.spin_recovery.setVisible)
        
        recovery_layout.addWidget(self.chk_recovery)
        recovery_layout.addWidget(self.spin_recovery)
        recovery_layout.addStretch()

        self.chk_test = QCheckBox("Test archived files")
        self.chk_lock = QCheckBox("Lock archive")

        options_layout.addWidget(self.chk_delete)
        options_layout.addWidget(self.chk_sfx)
        options_layout.addWidget(self.chk_solid)
        options_layout.addLayout(recovery_layout)
        options_layout.addWidget(self.chk_test)
        options_layout.addWidget(self.chk_lock)
        # Botón Set password... ubicado en la pestaña General
        self.btn_set_password = QPushButton("Set password...")
        self.btn_set_password.clicked.connect(self.open_password_dialog)
        options_layout.addWidget(self.btn_set_password)

        options_layout.addStretch()

        columns_layout.addWidget(options_group, 1)
        layout.addLayout(columns_layout)
    def show_profiles_message(self):
        """Muestra un aviso de que los perfiles llegarán próximamente"""
        QMessageBox.information(
            self, 
            "Profiles", 
            "Profiles configuration coming soon..."
        )
    def browse_source(self):
        """Permite seleccionar un archivo o una carpeta de origen con botones en inglés"""
        msg = QMessageBox(self)
        msg.setWindowTitle("Select Source")
        msg.setText("What do you want to compress?")
        
        btn_file = msg.addButton("File", QMessageBox.ButtonRole.AcceptRole)
        btn_folder = msg.addButton("Folder", QMessageBox.ButtonRole.AcceptRole)
        btn_cancel = msg.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        
        msg.exec()
        
        clicked = msg.clickedButton()
        if clicked == btn_file:
            path, _ = QFileDialog.getOpenFileName(self, "Select source file")
            if path:
                self.source_edit.setText(path)
        elif clicked == btn_folder:
            path = QFileDialog.getExistingDirectory(self, "Select source folder")
            if path:
                self.source_edit.setText(path)

    def on_accept_clicked(self):
        source_path = self.source_edit.text().strip()
        if not source_path or not os.path.exists(source_path):
            QMessageBox.warning(self, "Error", "You must select a valid source file or folder.")
            return

        # Nombre y extensión predeterminados exclusivamente en .rar
        if os.path.isfile(source_path):
            base_name = os.path.splitext(os.path.basename(source_path))[0]
        else:
            base_name = os.path.basename(source_path)
            
        default_name = base_name + ".rar"
        rar_filter = "RAR archives (*.rar)"

        dest_path, _ = QFileDialog.getSaveFileName(
            self, "Save archive as", default_name, rar_filter, rar_filter
        )
        
        if dest_path:
            if not dest_path.lower().endswith(".rar"):
                dest_path += ".rar"
                
            self.execute_rar_command(source_path, dest_path)

    def execute_rar_command(self, source, dest):
        """Ejecuta el comando rar aplicando todas las opciones de configuración"""
        source_dir = os.path.dirname(source)
        source_name = os.path.basename(source)
        
        if not os.path.isabs(dest):
            dest = os.path.abspath(dest)

        cmd = ["rar", "a"]

        # Método de compresión
        method_idx = self.method_combo.currentIndex()
        cmd.append(f"-m{method_idx}")

        # Tamaño de diccionario
        dict_size = self.dict_combo.currentText().strip()
        if dict_size:
            cmd.append(f"-md{dict_size}m")

        # Volúmenes
        vol_text = self.vol_combo.currentText().strip()
        if vol_text:
            # Eliminar la descripción entre paréntesis si el usuario seleccionó un preset (ej: "4480 MB (DVD)" -> "4480 MB")
            if '(' in vol_text:
                vol_text = vol_text.split('(')[0].strip()
                
            clean_vol = vol_text.lower().replace(' ', '')
            if not any(unit in clean_vol for unit in ['m', 'k', 'b', 'g']):
                cmd.append(f"-v{clean_vol}m")
            else:
                cmd.append(f"-v{clean_vol}")

        # Update mode
        update_mode_idx = self.update_combo.currentIndex()
        if update_mode_idx == 1:
            cmd.append("-u")
        elif update_mode_idx == 2:
            cmd.append("-f")
        elif update_mode_idx == 3:
            cmd.append("-ow")
        elif update_mode_idx == 4:
            cmd.append("-o-")
        elif update_mode_idx == 5:
            cmd.append("-as")

        # Checkboxes / Opciones de archivado
        if self.chk_delete.isChecked():
            cmd.append("-df")
        if self.chk_solid.isChecked():
            cmd.append("-s")
        if self.chk_recovery.isChecked():
            rec_value = self.spin_recovery.value()
            cmd.append(f"-rr{rec_value}%")
        if self.chk_test.isChecked():
            cmd.append("-t")
        if self.chk_lock.isChecked():
            cmd.append("-k")
        if self.chk_sfx.isChecked():
            cmd.append("-sfx")
        # Añadir contraseña si fue configurada
        if self.archive_password:
            cmd.append(f"-p{self.archive_password}")

        cmd.append(dest)
        cmd.append(source_name)

        try:
            result = subprocess.run(cmd, cwd=source_dir, capture_output=True, text=True)
            
            if result.returncode == 0:
                QMessageBox.information(self, "Success", f"RAR archive successfully created in:\n{dest}")
                self.accept()
            else:
                QMessageBox.critical(self, "Compression Error", f"Command details:\n{result.stderr}")
        except FileNotFoundError:
            QMessageBox.critical(self, "Critical Error", "The command 'rar' is not installed on your system.\nInstall it using: sudo apt install rar")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    dialog = WinRARArchiveDialog()
    dialog.exec()
    sys.exit(0)
