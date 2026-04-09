[![Download Latest EXE](https://img.shields.io/badge/Download-Latest_Executable-blue?style=for-the-badge&logo=windows)](https://github.com/LucasAlmeida1396/hotkey-manager/releases/latest)
![License](https://img.shields.io/github/license/LucasAlmeida1396/hotkey-manager?style=for-the-badge)

# ⚡ Windows Hotkey Manager

A professional, high-performance Windows desktop application built with **Python (PySide6)** to manage global keyboard shortcuts. This tool allows users to bind custom key combinations to launch executable files, run scripts with arguments, open folders, or trigger URLs—all while running silently in the system tray.

This project serves as a portfolio piece demonstrating proficiency in **Software Architecture (SOLID)**, **Native Windows Integration**, and **C2-level technical communication**.

## 🚀 Key Features
* **Global Hooking**: Listens for keystrokes system-wide using the `keyboard` library.
* **Flexible Execution**: Supports `.exe`, `.py`, `.bat`, directory paths, and web URLs.
* **Command-Line Arguments**: Integrated support for passing parameters, such as launching an SSH session via `cmd.exe`.
* **Native Autostart**: One-click integration with the Windows Registry for startup persistence.
* **Headless Mode**: Custom `--autostart` flag logic to ensure the app initializes directly to the tray without a UI popup.
* **Persistence**: Configuration is securely stored in the user's `%APPDATA%` directory.

## 🏗️ Engineering & Architecture Highlights
To meet senior-level coding standards, the project implements:
* **SOLID Principles**: Separation of concerns between UI orchestration, configuration management, and OS integration.
* **Modern Python Tooling**: Extensive use of **Pathlib** for agnostic file system operations and **Type Hinting** for robust code maintenance.
* **Production Logging**: A persistent logging system in `AppData` for background debugging and error tracking.
* **Resource Handling**: Dynamic path resolution logic to ensure assets like `icon.png` and `check.png` are correctly located within PyInstaller's compressed environment.

## 📦 Installation & Deployment
The application is ready for production use via a professional setup wizard:

1.  Navigate to the **Releases** tab of this repository.
2.  Download the `HotkeyManager_Setup.exe`.
3.  The installer, built with **Inno Setup**, handles directory creation, Start Menu shortcuts, and uninstallation registration.

## 🛠️ Development Setup
For developers wishing to inspect or modify the source code:

1.  **Clone the repository**:
    ```bash
    git clone [https://github.com/LucasAlmeida1396/hotkey-manager.git](https://github.com/LucasAlmeida1396/hotkey-manager.git)
    ```
2.  **Install dependencies**:
    ```bash
    pip install PySide6 keyboard
    ```
3.  **Build Command**:
    To freeze the application into a standalone executable:
    ```bash
    pyinstaller --noconsole --onefile --add-data "icon.png;." --add-data "check.png;." --icon="icon.png" hotkey_manager.py
    ```

---

### **About the Developer**
**Lucas Pacheco de Almeida**
* **Location**: Brasília, DF, Brazil
* **Expertise**: Full-Stack Developer with 8+ years of experience in Python, Django, and PostgreSQL.
* **English Proficiency**: C2 (EF SET score 89/100).

---
*Developed as part of a professional software engineering portfolio.*
