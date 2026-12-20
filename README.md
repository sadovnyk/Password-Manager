# Password Manager

A desktop password manager built with Python and CustomTkinter, featuring encrypted local storage and a clean, modern dark-themed UI.

## Features

- **Multiple vaults** – create and switch between separate password repositories, each protected by its own master password
- **Strong encryption** – data is encrypted using Fernet (AES-based) with keys derived via PBKDF2-HMAC-SHA256 (480,000 iterations)
- **Atomic vault operations** – vault creation and master password changes use atomic file writes with backup/rollback, preventing data corruption if something goes wrong mid-write
- **Password generator** – generate strong random passwords with one click
- **Secure clipboard handling** – copied passwords are automatically cleared from the clipboard after 15 seconds (or on app close)
- **Service organization** – group multiple accounts under each service (e.g., multiple logins for the same site)
- **Master password change** – re-encrypt the entire vault with a new password without losing data
- **Safe deletion** – confirmation dialogs before deleting accounts, services, or entire vaults

## Screenshots

### Registration / Login
![Registration screen](screenshots/registration.png)
![Login screen](screenshots/login.png)

### Main Dashboard
![Main dashboard](screenshots/dashboard.png)

### Adding a Password
![Add password](screenshots/add-password.png)

## Download (Windows)

The easiest way to use the app is the installer — no Python required:

1. Go to the [Releases](https://github.com/sadovnyk/Password-Manager/releases) page.
2. Download `PasswordManager_Setup.exe` from the latest release and run it.
3. Choose the install folder and whether to create a desktop shortcut.

The app is added to the Start menu and can be removed via *Settings → Apps*. Uninstalling does **not** delete your vaults.

> Windows SmartScreen may warn about an unknown publisher because the installer is not code-signed. Click *More info → Run anyway*.

## Running from source

1. Clone the repository:
```bash
   git clone https://github.com/sadovnyk/Password-Manager.git
   cd Password-Manager
```

2. (Optional but recommended) Create a virtual environment (Python 3.13 recommended):
```bash
   python -m venv .venv
   .venv\Scripts\activate      # Windows
   source .venv/bin/activate   # macOS/Linux
```

3. Install dependencies:
```bash
   pip install -r requirements.txt
```

## Usage

Run the application:

```bash
python GUI.py
```

On first launch, create a new vault with a name and master password. Your data is stored locally and encrypted — nothing is sent over the network.

## Where your data is stored

Each vault consists of two files: `<vault name>.json` (encrypted data) and `<vault name>.key` (salt).

| OS | Location |
|----|----------|
| Windows | `%APPDATA%\PasswordManager` |
| macOS / Linux | `~/.local/share/password-manager` (or `$XDG_DATA_HOME/password-manager`) |

You can override the location with the `PASSWORD_MANAGER_DATA_DIR` environment variable.

**Back up both files of a vault** — without the `.key` file the vault cannot be decrypted, even with the correct master password.

## Building the Windows installer

Requires [Inno Setup 6](https://jrsoftware.org/isinfo.php) (`winget install JRSoftware.InnoSetup`).

```bash
pip install -r requirements-build.txt

# 1. Build the app into dist\PasswordManager\
python -m PyInstaller --clean --noconfirm --onedir --noconsole --collect-all customtkinter --icon assets\icon.ico --add-data "assets\icon.ico;assets" --name PasswordManager GUI.py

# 2. Package it into Output\PasswordManager_Setup.exe
"%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" installer.iss
```

To release a new version, bump `MyAppVersion` in `installer.iss`. Do not change `AppId` — it lets a new installer upgrade an existing installation.

## Project structure

```
GUI.py                 # CustomTkinter user interface (entry point)
password_manager.py    # Vault storage, encryption and password generation
installer.iss          # Inno Setup script for the Windows installer
assets/                # App icon
screenshots/           # Images used in this README
```

## Tech Stack

- **Python 3** (tested on 3.13)
- **[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)** — modern UI toolkit
- **[cryptography](https://cryptography.io/)** — Fernet encryption & PBKDF2 key derivation

## Security Notes

- Vault data is stored as encrypted JSON; only the master password can decrypt it
- Master passwords are never stored – only used to derive the encryption key
- Clipboard is automatically cleared after copying a password
- ⚠️⚠️⚠️ This project is a personal/educational tool. It has not undergone a professional security audit – use at your own discretion for sensitive credentials⚠️⚠️⚠️

## License

This project is licensed under the [MIT License](LICENSE).
