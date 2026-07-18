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

## Installation

1. Clone the repository:
```bash
   git clone https://github.com/sadovnyk/Password-Manager.git
   cd <Password-Manager>
```

2. (Optional but recommended) Create a virtual environment:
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

## Tech Stack

- **Python 3**
- **[CustomTkinter](https://github.com/TomSchimansky/CustomTkinter)** — modern UI toolkit
- **[cryptography](https://cryptography.io/)** — Fernet encryption & PBKDF2 key derivation

## Security Notes

- Vault data is stored as encrypted JSON; only the master password can decrypt it
- Master passwords are never stored – only used to derive the encryption key
- Clipboard is automatically cleared after copying a password
- ⚠️⚠️⚠️ This project is a personal/educational tool. It has not undergone a professional security audit – use at your own discretion for sensitive credentials⚠️⚠️⚠️
