import os, sys, json, logging, keyboard, subprocess, winreg
from pathlib import Path
from typing import Dict, Any

from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QListWidget, 
                             QGroupBox, QFileDialog, QLineEdit, QSystemTrayIcon, 
                             QMenu, QStyle, QCheckBox, QListWidgetItem)
from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QIcon, QAction, QKeySequence, QMouseEvent, QKeyEvent

# =========================================================
# CONSTANTS & CONFIGURATION
# =========================================================
APP_NAME = "HotkeyManager"
ICON_NAME = "icon.png"
CHECK_ICON_NAME = "check.png"

# =========================================================
# CORE SERVICES
# =========================================================
class PathService:
    """Handles OS-agnostic path resolutions and resource locating."""
    
    @staticmethod
    def get_appdata_dir() -> Path:
        """Returns the safe AppData directory for the application."""
        appdata_path = Path(os.getenv('APPDATA', Path.home()))
        app_dir = appdata_path / APP_NAME
        app_dir.mkdir(parents=True, exist_ok=True)
        return app_dir

    @staticmethod
    def resource_path(relative_path: str) -> Path:
        """Resolves absolute paths for bundled PyInstaller resources."""
        try:
            base_path = Path(sys._MEIPASS)
        except AttributeError:
            base_path = Path.cwd()
        return base_path / relative_path

# Initialize Logging
log_file_path = PathService.get_appdata_dir() / "hotkey_manager.log"
logging.basicConfig(
    filename=str(log_file_path), 
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

class ConfigManager:
    """Handles loading and saving of the application state (JSON)."""
    
    def __init__(self):
        self.config_file = PathService.get_appdata_dir() / "macros_config.json"

    def load(self) -> Dict[str, Any]:
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    # Legacy structure migration
                    if "macros" not in data:
                        migrated_macros = {k: {"path": v, "args": ""} for k, v in data.items() if isinstance(v, str)}
                        return {"autostart": False, "macros": migrated_macros}
                    return data
            except json.JSONDecodeError as e:
                logging.error(f"Corrupted config file. Starting fresh. Error: {e}")
                
        return {"autostart": False, "macros": {}}

    def save(self, data: Dict[str, Any]) -> None:
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logging.error(f"Failed to save configuration: {e}")

class WindowsIntegrator:
    """Manages OS-level integrations such as Registry modifications."""
    
    @staticmethod
    def set_autostart(enable: bool) -> None:
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_ALL_ACCESS)
            if enable:
                exec_path = sys.executable if getattr(sys, 'frozen', False) else Path(sys.argv[0]).resolve()
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exec_path}" --autostart')
                logging.info("Autostart enabled in Windows Registry.")
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                    logging.info("Autostart removed from Windows Registry.")
                except FileNotFoundError:
                    pass
            winreg.CloseKey(key)
        except Exception as e:
            logging.error(f"Failed to modify Windows Registry: {e}")

# =========================================================
# STYLESHEET
# =========================================================
def get_stylesheet() -> str:
    """Returns the main CSS styling, injecting dynamic resource paths."""
    check_img_path = str(PathService.resource_path(CHECK_ICON_NAME)).replace('\\', '/')
    return f"""
        QWidget#MainContainer {{ background-color: #121421; border: 1px solid #348DC5; border-radius: 10px; }}
        QWidget#TitleBar {{ background-color: #1b1e2e; border-top-left-radius: 10px; border-top-right-radius: 10px; min-height: 45px; }}
        QLabel#TitleLabel {{ color: #F5F5F5; font-weight: bold; font-size: 12px; margin-left: 15px; }}
        
        QPushButton#MinBtn, QPushButton#CloseBtn {{ 
            font-family: 'Segoe MDL2 Assets'; font-size: 10px; border-radius: 4px; border: none; color: #F5F5F5; 
        }}
        QPushButton#MinBtn {{ background-color: transparent; }}
        QPushButton#MinBtn:hover {{ background-color: #2c313c; }}
        QPushButton#CloseBtn {{ background-color: #348DC5; }}
        QPushButton#CloseBtn:hover {{ background-color: #FF6347; }}
        
        QLabel {{ color: #F5F5F5; font-family: 'Segoe UI'; }}
        
        QCheckBox {{ color: #F5F5F5; font-family: 'Segoe UI'; spacing: 8px; }}
        QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 4px; border: 1px solid #348DC5; background-color: transparent; }}
        QCheckBox::indicator:checked {{ border: 1px solid #348DC5; background-color: #348DC5; image: url({check_img_path}); }}
        
        QPushButton {{ 
            background-color: #348DC5; color: #F5F5F5; border-radius: 6px; padding: 8px; font-weight: 600; border: none; 
        }}
        QPushButton:hover {{ background-color: #6A5ACD; }}
        QPushButton#DangerBtn {{ background-color: #FF6347; }}
        QPushButton#DangerBtn:hover {{ background-color: #D22B2B; }}

        QLineEdit {{ background-color: #1b1e2e; color: #F5F5F5; border: 1px solid #348DC5; border-radius: 5px; padding: 8px; font-family: 'Consolas'; }}
        
        QListWidget {{ background-color: #1b1e2e; border: 1px solid #348DC5; border-radius: 10px; padding: 5px; color: #F5F5F5; font-family: 'Consolas'; font-size: 13px;}}
        QListWidget::item {{ padding: 5px; border-bottom: 1px solid #2c313c; }}
        QListWidget::item:selected {{ background-color: #348DC5; border-radius: 4px;}}

        QGroupBox {{ border: 1px solid #348DC5; border-radius: 8px; margin-top: 12px; color: #348DC5; font-weight: bold; padding-top: 15px; }}
        QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 10px; top: 0px; padding: 0 5px; background-color: #121421; }}
    """

# =========================================================
# CUSTOM UI WIDGETS
# =========================================================
class HotkeyLineEdit(QLineEdit):
    """Custom input field that records keystrokes instead of standard text."""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setReadOnly(True)
        self.setPlaceholderText("Press keys (e.g., Alt+A)")

    def keyPressEvent(self, event: QKeyEvent) -> None:
        key = event.key()
        
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_unknown): 
            return
            
        if key in (Qt.Key_Backspace, Qt.Key_Delete):
            self.clear()
            return

        modifiers_list = []
        if event.modifiers() & Qt.ControlModifier: modifiers_list.append('ctrl')
        if event.modifiers() & Qt.AltModifier: modifiers_list.append('alt')
        if event.modifiers() & Qt.ShiftModifier: modifiers_list.append('shift')

        key_name = ""
        if Qt.Key_A <= key <= Qt.Key_Z: 
            key_name = chr(key).lower()
        elif Qt.Key_0 <= key <= Qt.Key_9: 
            key_name = chr(key)
        elif Qt.Key_F1 <= key <= Qt.Key_F12: 
            key_name = f"f{key - Qt.Key_F1 + 1}"
        else: 
            key_name = QKeySequence(key).toString().lower()

        if key_name:
            final_hotkey = f"{'+'.join(modifiers_list)}+{key_name}" if modifiers_list else key_name
            self.setText(final_hotkey)

class MacroListWidget(QListWidget):
    """Enhanced list widget supporting rapid macro management shortcuts."""
    
    def __init__(self, main_app: 'MacroManagerApp', *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.main_app = main_app

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Delete:
            self.main_app.remove_macro()
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.main_app.run_selected_macro()
        elif event.key() == Qt.Key_Escape:
            self.clearSelection()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        item = self.itemAt(event.pos())
        if not item:
            self.clearSelection()
        super().mousePressEvent(event)

# =========================================================
# MAIN APPLICATION CONTROLLER
# =========================================================
class MacroManagerApp(QMainWindow):
    """Orchestrates UI components and business logic."""
    
    def __init__(self):
        super().__init__()
        
        self.config_manager = ConfigManager()
        self.config_data = self.config_manager.load()
        self.macros: Dict[str, Dict[str, str]] = self.config_data.get("macros", {})
        self._old_pos = None

        self._setup_window_properties()
        self._build_ui()
        self._setup_tray_icon()
        
        self.register_all_hotkeys()
        self.update_list_widget()
        logging.info("Application initialized successfully.")

    def _setup_window_properties(self) -> None:
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(500, 680)
        
        icon_path = PathService.resource_path(ICON_NAME)
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

    def _build_ui(self) -> None:
        self.main_container = QWidget()
        self.main_container.setObjectName("MainContainer")
        self.setCentralWidget(self.main_container)
        
        self.base_layout = QVBoxLayout(self.main_container)
        self.base_layout.setContentsMargins(0, 0, 0, 0)
        self.base_layout.setSpacing(0)

        self._build_title_bar()
        self._build_content_area()
        self.setStyleSheet(get_stylesheet())

    def _build_title_bar(self) -> None:
        title_bar = QWidget()
        title_bar.setObjectName("TitleBar")
        layout = QHBoxLayout(title_bar)
        layout.setContentsMargins(0, 0, 10, 0)
        layout.setSpacing(8)
        
        lbl_title = QLabel("Hotkey Manager | Lucas de Almeida")
        lbl_title.setObjectName("TitleLabel")
        
        btn_min = QPushButton("\uE921")
        btn_min.setObjectName("MinBtn")
        btn_min.setFixedSize(35, 30)
        btn_min.clicked.connect(self.showMinimized)
        
        btn_close = QPushButton("\uE8BB")
        btn_close.setObjectName("CloseBtn")
        btn_close.setFixedSize(35, 30)
        btn_close.clicked.connect(self.hide) 
        
        layout.addWidget(lbl_title)
        layout.addStretch()
        layout.addWidget(btn_min)
        layout.addWidget(btn_close)
        
        self.base_layout.addWidget(title_bar)

    def _build_content_area(self) -> None:
        content = QVBoxLayout()
        content.setContentsMargins(20, 10, 20, 20)
        content.setSpacing(15)

        # Registration Group
        add_grp = QGroupBox("Register New Hotkey")
        ag_layout = QVBoxLayout(add_grp)
        ag_layout.addWidget(QLabel("Key Combination:"))
        
        hotkey_layout = QHBoxLayout()
        self.input_hotkey = HotkeyLineEdit()
        self.btn_clear_hotkey = QPushButton("Clear")
        self.btn_clear_hotkey.clicked.connect(self.input_hotkey.clear)
        hotkey_layout.addWidget(self.input_hotkey)
        hotkey_layout.addWidget(self.btn_clear_hotkey)
        ag_layout.addLayout(hotkey_layout)

        path_layout = QHBoxLayout()
        self.input_path = QLineEdit()
        self.input_path.setPlaceholderText("App, folder, script, or URL (http://...)")
        self.btn_browse = QPushButton("Browse")
        self.btn_browse.clicked.connect(self.browse_file)
        path_layout.addWidget(self.input_path)
        path_layout.addWidget(self.btn_browse)
        
        ag_layout.addWidget(QLabel("Path / URL:"))
        ag_layout.addLayout(path_layout)
        
        self.input_args = QLineEdit()
        self.input_args.setPlaceholderText("Parameters (e.g., --hidden, -port 8080) - Optional")
        ag_layout.addWidget(QLabel("Arguments:"))
        ag_layout.addWidget(self.input_args)

        # Align buttons
        max_width = max(self.btn_clear_hotkey.sizeHint().width(), self.btn_browse.sizeHint().width()) + 15 
        self.btn_clear_hotkey.setFixedWidth(max_width)
        self.btn_browse.setFixedWidth(max_width)

        action_layout = QHBoxLayout()
        self.btn_save = QPushButton("Save Hotkey")
        self.btn_save.clicked.connect(self.add_macro)
        self.btn_clear_all = QPushButton("Clear")
        self.btn_clear_all.setObjectName("DangerBtn") 
        self.btn_clear_all.clicked.connect(self.clear_all_fields)
        action_layout.addWidget(self.btn_save)
        action_layout.addWidget(self.btn_clear_all)
        ag_layout.addLayout(action_layout)
        
        content.addWidget(add_grp)

        # Active Hotkeys Group
        list_grp = QGroupBox("Active Hotkeys")
        lg_layout = QVBoxLayout(list_grp)
        
        self.list_widget = MacroListWidget(self)
        self.list_widget.itemDoubleClicked.connect(self.edit_macro)
        lg_layout.addWidget(self.list_widget)

        bot_layout = QHBoxLayout()
        self.cb_autostart = QCheckBox("Start with Windows")
        self.cb_autostart.setChecked(self.config_data.get("autostart", False))
        self.cb_autostart.toggled.connect(self.save_current_state) 
        
        self.btn_remove = QPushButton("Remove Selected")
        self.btn_remove.setObjectName("DangerBtn")
        self.btn_remove.clicked.connect(self.remove_macro)
        
        bot_layout.addWidget(self.cb_autostart)
        bot_layout.addStretch()
        bot_layout.addWidget(self.btn_remove)
        
        lg_layout.addLayout(bot_layout)
        content.addWidget(list_grp)
        self.base_layout.addLayout(content)

    def _setup_tray_icon(self) -> None:
        self.tray_icon = QSystemTrayIcon(self)
        icon_path = PathService.resource_path(ICON_NAME)
        
        icon = QIcon(str(icon_path)) if icon_path.exists() else self.style().standardIcon(QStyle.SP_ComputerIcon)
        self.tray_icon.setIcon(icon)
        
        tray_menu = QMenu()
        show_action = QAction("Open Settings", self)
        show_action.triggered.connect(self.showNormal)
        tray_menu.addAction(show_action)
        
        quit_action = QAction("Exit", self)
        quit_action.triggered.connect(QApplication.instance().quit)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
        self.tray_icon.activated.connect(self.tray_activated)

    # --- Mouse Events for Frameless Drag ---
    def mousePressEvent(self, e: QMouseEvent) -> None:
        if e.button() == Qt.LeftButton: 
            self._old_pos = e.globalPosition().toPoint()

    def mouseMoveEvent(self, e: QMouseEvent) -> None:
        if self._old_pos:
            delta = QPoint(e.globalPosition().toPoint() - self._old_pos)
            self.move(self.x() + delta.x(), self.y() + delta.y())
            self._old_pos = e.globalPosition().toPoint()

    def mouseReleaseEvent(self, e: QMouseEvent) -> None: 
        self._old_pos = None

    # --- Core Logic Methods ---
    def save_current_state(self) -> None:
        """Persists macros to JSON and updates Windows Autostart status."""
        state = {
            "autostart": self.cb_autostart.isChecked(),
            "macros": self.macros
        }
        self.config_manager.save(state)
        WindowsIntegrator.set_autostart(self.cb_autostart.isChecked())

    def register_all_hotkeys(self) -> None:
        keyboard.unhook_all() 
        for hotkey, data in self.macros.items():
            try:
                keyboard.add_hotkey(hotkey, lambda d=data: self.execute_macro(d))
            except Exception as e:
                logging.error(f"Failed to register hotkey [{hotkey}]: {e}")

    def execute_macro(self, data: Dict[str, str]) -> None:
        path = data["path"]
        args = data.get("args", "")

        try:
            logging.info(f"Executing: {path} with args [{args}]")
            if args:
                cmd = f'"{path}" {args}'
                flags = subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
                subprocess.Popen(cmd, shell=True, creationflags=flags)
            else:
                os.startfile(path)
        except FileNotFoundError:
            msg = f"Failed to open the shortcut.\nPath not found: {path}"
            logging.warning(msg)
            self.tray_icon.showMessage("Hotkey Error", msg, QSystemTrayIcon.MessageIcon.Warning, 4000)
        except Exception as e:
            logging.error(f"Execution error for {path}: {e}")
            self.tray_icon.showMessage("System Failure", f"Unexpected error: {str(e)}", QSystemTrayIcon.MessageIcon.Critical, 4000)

    # --- UI Action Handlers ---
    def tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def browse_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select Executable", "", "Executables/Scripts (*.exe *.bat *.py);;All Files (*.*)")
        if path:
            self.input_path.setText(path.replace('/', '\\'))

    def update_list_widget(self) -> None:
        self.list_widget.clear()
        for hotkey, data in self.macros.items():
            path = data.get("path", "")
            args = data.get("args", "")
            display_name = path if path.startswith("http") else Path(path).name
            args_text = f" [{args}]" if args else ""
            self.list_widget.addItem(f"[{hotkey}] ➔ {display_name}{args_text}")

    def add_macro(self) -> None:
        hotkey = self.input_hotkey.text().strip().lower()
        path = self.input_path.text().strip()
        args = self.input_args.text().strip()

        if not hotkey or not path: 
            return

        self.macros[hotkey] = {"path": path, "args": args}
        self.save_current_state()
        self.register_all_hotkeys()
        self.update_list_widget()
        self.clear_all_fields()
        logging.info(f"Registered new macro: [{hotkey}] -> {path}")

    def edit_macro(self, item: QListWidgetItem) -> None:
        item_text = item.text()
        hotkey = item_text.split("]")[0].replace("[", "")
        
        if hotkey in self.macros:
            macro_data = self.macros[hotkey]
            self.input_hotkey.setText(hotkey)
            self.input_path.setText(macro_data.get("path", ""))
            self.input_args.setText(macro_data.get("args", ""))
            
            del self.macros[hotkey]
            self.save_current_state()
            self.register_all_hotkeys()
            self.update_list_widget()

    def remove_macro(self) -> None:
        selected = self.list_widget.currentRow()
        if selected >= 0:
            item_text = self.list_widget.item(selected).text()
            hotkey = item_text.split("]")[0].replace("[", "")
            
            if hotkey in self.macros:
                del self.macros[hotkey]
                self.save_current_state()
                self.register_all_hotkeys()
                self.update_list_widget()
                logging.info(f"Removed macro: [{hotkey}]")

    def run_selected_macro(self) -> None:
        selected = self.list_widget.currentRow()
        if selected >= 0:
            item_text = self.list_widget.item(selected).text()
            hotkey = item_text.split("]")[0].replace("[", "")
            if hotkey in self.macros:
                self.execute_macro(self.macros[hotkey])

    def clear_all_fields(self) -> None:
        self.input_hotkey.clear()
        self.input_path.clear()
        self.input_args.clear()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    try:
        win = MacroManagerApp()
        if "--autostart" not in sys.argv:
            win.show()
        else:
            logging.info("Application started in background mode (autostart).")
        sys.exit(app.exec())
    except Exception as e:
        logging.critical(f"Application crashed: {e}", exc_info=True)