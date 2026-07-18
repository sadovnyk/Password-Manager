from __future__ import annotations
import os
import json
import base64
from typing import Any
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.fernet import Fernet
import secrets
import string


def _get_data_dir() -> str:
    """
    Returns the directory used to store password vaults.
    By default, this is the OS's standard user directory.
    It can be overridden via PASSWORD_MANAGER_DATA_DIR.
    """
    override = os.environ.get("PASSWORD_MANAGER_DATA_DIR")
    if override:
        data_dir = override
    elif os.name == "nt":
        data_dir = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "PasswordManager")
    else:
        data_dir = os.path.join(
            os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")),
            "password-manager",
        )

    os.makedirs(data_dir, exist_ok=True)
    return data_dir


BASE_DIR = _get_data_dir()


def generate_key(master_password: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )

    password_bytes = master_password.encode('utf-8')

    key = kdf.derive(password_bytes)

    return base64.urlsafe_b64encode(key)


class VaultCorruptedError(Exception):
    """Raised when a vault is in an inconsistent state (only one of salt/db files exists)."""
    pass


class PasswordManager:
    def __init__(self, master_password: str, vault_name: str = "vault"):
        self.vault_name = vault_name
        self.db_file = os.path.join(BASE_DIR, f"{vault_name}.json")
        self.salt_file = os.path.join(BASE_DIR, f"{vault_name}.key")
        self.fernet = None
        self._listeners = []
        db_exists = os.path.exists(self.db_file)
        salt_exists = os.path.exists(self.salt_file)

        if db_exists and salt_exists:
            with open(self.salt_file, "rb") as f:
                salt = f.read()
            key = generate_key(master_password, salt)
            self.fernet = Fernet(key)

        elif not db_exists and not salt_exists:
            pass

        else:
            missing = self.db_file if salt_exists else self.salt_file
            raise VaultCorruptedError(
                f"Vault '{vault_name}' is in an inconsistent state: "
                f"'{missing}' is missing while its counterpart exists. "
                f"Refusing to auto-generate a new key, as this could make "
                f"existing data permanently unrecoverable. Please restore "
                f"the missing file from backup or remove the orphaned file "
                f"manually if you're sure it's not needed."
            )

    def vault_exists(self) -> bool:
        """Checks whether the repository already exists on the disk (both files are present)."""
        return os.path.exists(self.db_file) and os.path.exists(self.salt_file)

    @staticmethod
    def list_vaults() -> list:
        """Returns a list of the names of all found repositories (without the .json extension)."""
        vaults = []
        for file in os.listdir(BASE_DIR):
            if file.endswith(".json") and os.path.exists(
                    os.path.join(BASE_DIR, file.replace(".json", ".key"))
            ):
                vaults.append(file.replace(".json", ""))
        return vaults

    def encrypt_data(self, data: dict) -> bytes:
        """
        Takes a dictionary of passwords and converts it into encrypted bytes.
        """
        json_data = json.dumps(data)

        bytes_data = json_data.encode('utf-8')

        encrypted_bytes = self.fernet.encrypt(bytes_data)
        return encrypted_bytes

    def decrypt_data(self, encrypted_data: bytes) -> Any | None:
        """
        Takes encrypted bytes and converts them back into plaintext.
        """
        try:
            decrypted_bytes = self.fernet.decrypt(encrypted_data)

            json_data = decrypted_bytes.decode('utf-8')

            return json.loads(json_data)

        except Exception:
            return None

    def subscribe(self, callback):
        """Signs the function to update the database"""
        self._listeners.append(callback)

    def _notify(self):
        """Calls all signed functions"""
        for callback in self._listeners:
            callback()

    def load_database(self) -> dict | None:
        """
        Decodes and returns the database.
        If the store does not exist (self.fernet is not ready), it explicitly raises an error,
        rather than treating it as an empty new database.
        """
        if self.fernet is None:
            raise VaultCorruptedError(
                f"Vault '{self.vault_name}' does not exist. "
                f"Use create_vault() to initialize a new one."
            )

        if not os.path.exists(self.db_file):
            return {}

        with open(self.db_file, "rb") as file:
            encrypted_data = file.read()

        return self.decrypt_data(encrypted_data)

    def create_vault(self, master_password: str) -> None:
        """
        Initializes a new vault atomically: generates a salt and a key,
        and writes BOTH files (.key and .json) at the same time.
        If something goes wrong, neither file remains.
        """
        if os.path.exists(self.db_file) or os.path.exists(self.salt_file):
            raise VaultCorruptedError(f"Vault '{self.vault_name}' already exists")

        salt = os.urandom(16)
        key = generate_key(master_password, salt)
        fernet = Fernet(key)
        encrypted_empty = fernet.encrypt(json.dumps({}).encode("utf-8"))

        tmp_salt_file = self.salt_file + ".tmp"
        tmp_db_file = self.db_file + ".tmp"

        try:
            with open(tmp_salt_file, "wb") as f:
                f.write(salt)
                f.flush()
                os.fsync(f.fileno())

            with open(tmp_db_file, "wb") as f:
                f.write(encrypted_empty)
                f.flush()
                os.fsync(f.fileno())

            os.replace(tmp_db_file, self.db_file)
            os.replace(tmp_salt_file, self.salt_file)

        except Exception:
            for tmp in (tmp_salt_file, tmp_db_file):
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass

            for f in (self.db_file, self.salt_file):
                if os.path.exists(f):
                    try:
                        os.remove(f)
                    except OSError:
                        pass
            raise

        self.fernet = fernet

    def change_master_password(self, new_password: str) -> bool:
        """
        Changes the master password. Decrypts the current database using the existing
        key, generates a new salt and a new key from the new password, and overwrites everything.
        """
        data = self.load_database()
        if data is None:
            return False

        new_salt = os.urandom(16)
        new_key = generate_key(new_password, new_salt)
        new_fernet = Fernet(new_key)
        encrypted_data = new_fernet.encrypt(json.dumps(data).encode("utf-8"))

        tmp_db_file = self.db_file + ".tmp"
        tmp_salt_file = self.salt_file + ".tmp"
        backup_db_file = self.db_file + ".bak"
        backup_salt_file = self.salt_file + ".bak"

        try:
            with open(tmp_db_file, "wb") as f:
                f.write(encrypted_data)
                f.flush()
                os.fsync(f.fileno())
            with open(tmp_salt_file, "wb") as f:
                f.write(new_salt)
                f.flush()
                os.fsync(f.fileno())

            with open(tmp_db_file, "rb") as f:
                check_data = new_fernet.decrypt(f.read())
            if json.loads(check_data.decode("utf-8")) != data:
                raise ValueError("Verification failed after re-encryption")

        except Exception:
            for tmp in (tmp_db_file, tmp_salt_file):
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
            return False

        db_backed_up = False
        salt_backed_up = False
        try:
            os.replace(self.db_file, backup_db_file)
            db_backed_up = True
            os.replace(self.salt_file, backup_salt_file)
            salt_backed_up = True
        except Exception:

            if db_backed_up and os.path.exists(backup_db_file):
                os.replace(backup_db_file, self.db_file)
            if salt_backed_up and os.path.exists(backup_salt_file):
                os.replace(backup_salt_file, self.salt_file)

            for tmp in (tmp_db_file, tmp_salt_file):
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
            return False

        try:
            os.replace(tmp_db_file, self.db_file)
            os.replace(tmp_salt_file, self.salt_file)
        except Exception:
            if os.path.exists(backup_db_file):
                os.replace(backup_db_file, self.db_file)
            if os.path.exists(backup_salt_file):
                os.replace(backup_salt_file, self.salt_file)

            for tmp in (tmp_db_file, tmp_salt_file):
                if os.path.exists(tmp):
                    try:
                        os.remove(tmp)
                    except OSError:
                        pass
            return False

        for b in (backup_db_file, backup_salt_file):
            if os.path.exists(b):
                try:
                    os.remove(b)
                except OSError:
                    pass

        self.fernet = new_fernet
        return True

    def delete_vault(self) -> None:
        """
        Deletes both repository files. Attempts to delete BOTH files,
        even if one of them could not be deleted, to minimize
        the risk of leaving an orphaned file.
        """
        errors = []

        if os.path.exists(self.db_file):
            try:
                os.remove(self.db_file)
            except OSError as e:
                errors.append(f"database ('{self.db_file}'): {e}")

        if os.path.exists(self.salt_file):
            try:
                os.remove(self.salt_file)
            except OSError as e:
                errors.append(f"key ('{self.salt_file}'): {e}")

        if errors:
            raise RuntimeError(
                "Vault deletion incomplete. Some files could not be removed: "
                + "; ".join(errors)
            )

    def delete_service(self, service: str) -> bool:
        """Completely removes the service along with all its accounts."""
        data = self.load_database()
        if data is None or service not in data:
            return False

        del data[service]
        self.save_database(data)
        self._notify()
        return True

    def unsubscribe(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def save_database(self, data: dict) -> None:
        """
        It takes a dictionary of passwords, encrypts it, and writes it to a file.
        """
        encrypted_data = self.encrypt_data(data)

        tmp_file = self.db_file + ".tmp"

        try:
            with open(tmp_file, "wb") as file:
                file.write(encrypted_data)
                file.flush()
                os.fsync(file.fileno())

            os.replace(tmp_file, self.db_file)

        except Exception:

            if os.path.exists(tmp_file):
                try:
                    os.remove(tmp_file)
                except OSError:
                    pass
            raise

    def add_password(self, service: str, username: str, password: str, overwrite: bool = False) -> str:
        """
        Adds or updates an account.
        Returns: “added” — a new account was added, “updated” — an existing account was overwritten,
        “exists” — the account already exists (confirmation to overwrite is required),
        “error” — failed to read the database.
        """
        data = self.load_database()

        if data is None:
            return "error"

        if service not in data:
            data[service] = []

        existing = next((acc for acc in data[service] if acc["username"] == username), None)

        if existing is not None:
            if not overwrite:
                return "exists"
            existing["password"] = password
            self.save_database(data)
            self._notify()
            return "updated"

        data[service].append({
            "username": username,
            "password": password
        })
        self.save_database(data)
        self._notify()
        return "added"

    def get_password(self, service: str) -> list | None:
        data = self.load_database()

        if data is None:
            return None

        return data.get(service)

    def get_all_services(self) -> list:
        """Returns a sorted list of all services in the database."""
        data = self.load_database()

        if not data:
            return []

        return sorted(data.keys())

    def delete_account(self, service: str, username: str) -> bool:
        """
        Deletes the account associated with the username within the service.
        If no accounts remain in the service after deletion, the service is also deleted.
        Returns True if something was deleted.
        """
        data = self.load_database()

        if data is None or service not in data:
            return False

        new_list = [acc for acc in data[service] if acc["username"] != username]

        if len(new_list) == len(data[service]):
            return False

        if new_list:
            data[service] = new_list
        else:
            del data[service]

        self.save_database(data)
        self._notify()
        return True

    @staticmethod
    def generate_strong_password(length: int = 16) -> str:

        alphabet = string.ascii_letters + string.digits + string.punctuation

        password = ''.join(secrets.choice(alphabet) for ch in range(length))

        return password
