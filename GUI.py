from __future__ import annotations
import os
import re
import sys
import customtkinter as ctk
from password_manager import PasswordManager,VaultCorruptedError

ctk.set_appearance_mode("dark")

class UIConfig:
    ACCENT = "#C9A0DC"
    ACCENT_HOVER = "#d9b2eb"
    ACCENT_PRESSED = "#debeed"
    ACCENT_TEXT = "#1a1d21"
    CAN_HOVER = "#83499e"

    DANGER = "#FF4D6D"
    DANGER_HOVER = "#fc5d7a"
    DANGER_TEXT = "Black"

    SUCCESS = "#2fa572"
    NEW_STORAGE = "#7598d1"

    OVERLAY_BG = "gray12"
    TEXT_MAIN = "gray92"
    TEXT_MUTED = "gray60"
    BORDER = "gray25"
    BTN_SECONDARY_HOVER = "gray20"


class ModalWindow(ctk.CTkFrame):
    """A modal window to avoid duplicating the code for the overlay and buttons."""

    def __init__(self, master, title, on_confirm=None, confirm_text="Safe", danger=False, custom_buttons=False):
        super().__init__(master, fg_color=UIConfig.OVERLAY_BG)
        self.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.card = ctk.CTkFrame(self, corner_radius=16)
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            self.card, text=title, font=ctk.CTkFont(size=22, weight="bold")
        ).pack(pady=(24, 16))

        self.body = ctk.CTkFrame(self.card, fg_color="transparent")
        self.body.pack(padx=32, pady=6, fill="both", expand=True)
        if not custom_buttons:
            btns = ctk.CTkFrame(self.card, fg_color="transparent")
            btns.pack(pady=(14, 24))

            ctk.CTkButton(
                btns, text="Cancel", width=160, height=42,
                font=ctk.CTkFont(size=15), fg_color="transparent", border_width=1,
                text_color=UIConfig.TEXT_MAIN, hover_color=UIConfig.BTN_SECONDARY_HOVER,
                command=self.destroy
            ).pack(side="left", padx=8)

            if on_confirm:
                accent = UIConfig.DANGER if danger else UIConfig.ACCENT
                hover = UIConfig.DANGER_HOVER if danger else UIConfig.ACCENT_HOVER
                text_color = UIConfig.DANGER_TEXT if danger else UIConfig.ACCENT_TEXT

                ctk.CTkButton(
                    btns, text=confirm_text, width=160, height=42,
                    font=ctk.CTkFont(size=15),
                    fg_color=accent, hover_color=hover, text_color=text_color,
                    command=on_confirm
                ).pack(side="left", padx=8)


class App(ctk.CTk):
    """The application's a single window. All screens are frames inside `self.container`."""

    def __init__(self):
        super().__init__()
        self.title("Password Manager")

        # Window/taskbar icon. In a PyInstaller build, bundled files live in sys._MEIPASS.
        base_dir = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base_dir, "assets", "icon.ico")
        if sys.platform == "win32" and os.path.exists(icon_path):
            self.iconbitmap(icon_path)

        self.geometry("960x640")
        self.minsize(800, 540)

        self.pm: PasswordManager | None = None

        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        self._current_toast = None
        self._last_copied_text = None
        self.show_login()

        self.protocol("WM_DELETE_WINDOW", self.on_closing)


        def maximize_window():
            try:
                self.state("zoomed")
            except Exception:
                try:
                    self.attributes("-zoomed", True)
                except Exception:
                    pass

        self.after(10, maximize_window)

    def on_closing(self):
        """This is performed before the operating system shuts down."""
        if self._last_copied_text:
            self.clear_clipboard_if_match(self._last_copied_text)
        self.destroy()

    def clear_clipboard_if_match(self, copied_text):
        try:
            current_text = self.clipboard_get()
            if current_text == copied_text:
                if sys.platform == "win32":
                    import win32clipboard
                    try:
                        win32clipboard.OpenClipboard()
                        win32clipboard.EmptyClipboard()
                        win32clipboard.CloseClipboard()
                    except Exception:
                        pass
                else:
                    self.clipboard_clear()
                    self.update()
                self._last_copied_text = None
        except Exception:
            pass

    def _clear(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_login(self):
        self._clear()
        LoginView(self.container, self).pack(fill="both", expand=True)

    def show_main(self):
        self._clear()
        MainView(self.container, self).pack(fill="both", expand=True)

    def toast(self, text, kind="info"):
        colors = {"info": UIConfig.ACCENT, "error": UIConfig.DANGER, "success": UIConfig.SUCCESS}
        text_colors = {"info": UIConfig.ACCENT_TEXT, "error": "white", "success": "white"}
        lbl = ctk.CTkLabel(
            self, text=f"   {text}   ", fg_color=colors.get(kind, UIConfig.ACCENT),
            text_color=text_colors.get(kind, "white"), corner_radius=12, height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
        )
        lbl.place(relx=0.5, rely=0.94, anchor="center")

        if self._current_toast is not None and self._current_toast.winfo_exists():
            self._current_toast.destroy()

        self._current_toast = lbl
        self.after(2200, lambda w=lbl: w.destroy() if w.winfo_exists() else None)

    def confirm(self, text, on_yes, ok_text="Delete", danger=True):
        def handle_yes():
            modal.destroy()
            on_yes()

        modal = ModalWindow(
            self,
            title="Confirmation",
            on_confirm=handle_yes,
            confirm_text=ok_text,
            danger=danger
        )

        ctk.CTkLabel(
            modal.body,
            text=text,
            wraplength=340,
            justify="center",
            font=ctk.CTkFont(size=17),
        ).pack(padx=34, pady=(10, 20))


class LoginView(ctk.CTkFrame):
    def __init__(self, master, app: App):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.vaults = PasswordManager.list_vaults()

        self.is_registration = False

        container = ctk.CTkFrame(self, corner_radius=20)
        container.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(container, text="🔑", font=ctk.CTkFont(size=56)).pack(pady=(24, 10))

        self.title_label = ctk.CTkLabel(
            container, text="Select a storage location", font=ctk.CTkFont(size=23, weight="bold")
        )
        self.title_label.pack(pady=10)

        self.vault_selector = ctk.CTkOptionMenu(
            container, values=self.vaults, width=270, height=42,
            font=ctk.CTkFont(size=15),
            dropdown_font=ctk.CTkFont(size=15),
            fg_color=UIConfig.ACCENT, button_color=UIConfig.ACCENT_HOVER, button_hover_color=UIConfig.ACCENT_PRESSED,
            text_color=UIConfig.ACCENT_TEXT,
        )
        if self.vaults:
            self.vault_selector.pack(padx=40, pady=10)

        self.new_vault_name = ctk.CTkEntry(
            container, placeholder_text="Repository name (e.g., work)",
            width=270, height=42, font=ctk.CTkFont(size=15),
        )

        self.pw = ctk.CTkEntry(
            container, placeholder_text="Master Password", show="•",
            width=270, height=42, font=ctk.CTkFont(size=15),
        )
        self.pw.pack(padx=40, pady=10)

        self.pw_confirm = ctk.CTkEntry(
            container, placeholder_text="Re-enter your password", show="•",
            width=270, height=42, font=ctk.CTkFont(size=15),
        )

        self.error = ctk.CTkLabel(container, text="", text_color="#e05260", font=ctk.CTkFont(size=14))
        self.error.pack()

        self.main_btn = ctk.CTkButton(
            container, text="Log In", command=self.submit, width=270, height=44,
            font=ctk.CTkFont(size=16),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
        )
        self.main_btn.pack(pady=(10, 5))

        self.switch_btn = ctk.CTkButton(
            container, text="Create a new repository",
            fg_color=UIConfig.NEW_STORAGE, hover_color="#7ba0db", text_color=UIConfig.ACCENT_TEXT, border_width=1,
            height=40,
            font=ctk.CTkFont(size=15),
            width=270,
            command=self.toggle_mode
        )
        self.switch_btn.pack(pady=(0, 20))

        self.pw.bind("<Return>", self.submit)
        self.pw_confirm.bind("<Return>", self.submit)
        self.new_vault_name.bind("<Return>", self.submit)

        if len(self.vaults) == 0:
            self.toggle_mode()
            self.switch_btn.pack_forget()

    def toggle_mode(self):
        """Toggles between joining an existing repository and creating a new one"""
        self.error.configure(text="")

        if self.pw.get():
            self.pw.delete(0, "end")
        if self.pw_confirm.get():
            self.pw_confirm.delete(0, "end")
        if self.new_vault_name.get():
            self.new_vault_name.delete(0, "end")

        if not self.is_registration:
            self.is_registration = True
            self.title_label.configure(text="New Storage Facility")

            self.vault_selector.pack_forget()

            self.new_vault_name.pack(after=self.title_label, padx=40, pady=10)
            self.pw_confirm.pack(after=self.pw, padx=40, pady=10)

            self.main_btn.configure(text="Create")
            self.switch_btn.configure(text="Back to the entrance")

        else:
            self.is_registration = False
            self.title_label.configure(text="Select a storage location")

            self.new_vault_name.pack_forget()
            self.pw_confirm.pack_forget()

            if self.vaults:
                self.vault_selector.pack(after=self.title_label, padx=40, pady=10)

            self.main_btn.configure(text="Log In")
            self.switch_btn.configure(text="Create a new repository")


    def submit(self, event=None):
        password = self.pw.get()
        if not password:
            self.error.configure(text="Enter your password")
            return

        if self.is_registration:
            name = self.new_vault_name.get().strip()
            confirm = self.pw_confirm.get()

            if len(password) < 8:
                self.error.configure(text="The password must be at least 8 characters long")
                return
            if not name:
                self.error.configure(text="Enter the name of the repository")
                return
            if not re.match(r"^[a-zA-Z0-9_]+$", name):
                self.error.configure(text="The name may contain only Latin letters, numbers, and '_'")
                return
            if name in PasswordManager.list_vaults():
                self.error.configure(text="A repository with that name already exists")
                return
            if password != confirm:
                self.error.configure(text="The passwords do not match")
                return

            try:
                pm = PasswordManager(password, vault_name=name)
                pm.create_vault(password)
                if pm.load_database() is None:
                    self.error.configure(text="Incorrect password or corrupted file")
                    self.pw.delete(0, "end")
                    return
            except Exception as e:
                self.error.configure(text=f"File creation error: {str(e)}")
                return

            self.app.pm = pm
            self.app.show_main()

        else:
            name = self.vault_selector.get()

            if name not in PasswordManager.list_vaults():
                self.error.configure(text="This repository no longer exists. Please refresh the list.")
                self.vaults = PasswordManager.list_vaults()
                self.vault_selector.configure(values=self.vaults)
                return

            try:
                pm = PasswordManager(password, vault_name=name)
                if not pm.vault_exists():
                    self.error.configure(text="This repository no longer exists on disk.")
                    return

                db = pm.load_database()
                if db is None:
                    self.error.configure(text="Incorrect password or corrupted file")
                    return

            except VaultCorruptedError as e:
                self.error.configure(text=f"File read error, check back-up: {str(e)}")
                return

            self.app.pm = pm
            self.app.show_main()


class MainView(ctk.CTkFrame):
    """Home screen: services on the left, accounts on the right."""

    def __init__(self, master, app: App):
        super().__init__(master, fg_color="transparent")
        self.app = app
        self.pm = app.pm
        self.selected_service: str | None = None

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self.pm.subscribe(self.on_database_changed)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=20, pady=(20, 10))
        ctk.CTkLabel(
            header, text="Password Manager",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(side="left")
        ctk.CTkButton(
            header, text="⚙", height=42, width=44,
            font=ctk.CTkFont(size=18),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=self.open_settings,
        ).pack(side="right", padx=(0, 10))
        ctk.CTkButton(
            header, text="Add", height=42, width=130,
            font=ctk.CTkFont(size=16),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=self.open_add,
        ).pack(side="right", padx=(0, 14))
        ctk.CTkButton(
            header, text="Exit", height=42, width=130,
            font=ctk.CTkFont(size=16),
            fg_color=UIConfig.DANGER, hover_color=UIConfig.DANGER_HOVER, text_color=UIConfig.ACCENT_TEXT,
            border_width=1,
            command=self.logout,
        ).pack(side="right", padx=(0, 10))

        sidebar = ctk.CTkFrame(self, corner_radius=16, width=250)
        sidebar.grid(row=1, column=0, sticky="nsw", padx=(20, 10), pady=(0, 20))
        sidebar.grid_propagate(False)
        ctk.CTkLabel(
            sidebar, text="Services", font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(anchor="w", padx=16, pady=(16, 8))
        self.services_frame = ctk.CTkScrollableFrame(sidebar, fg_color="transparent")
        self.services_frame.pack(fill="both", expand=True, padx=6, pady=(0, 10))

        content = ctk.CTkFrame(self, corner_radius=16)
        content.grid(row=1, column=1, sticky="nsew", padx=(10, 20), pady=(0, 20))

        chead = ctk.CTkFrame(content, fg_color="transparent")
        chead.pack(fill="x", padx=16, pady=(16, 8))
        ctk.CTkLabel(
            chead, text="Accounts", font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(side="left")

        self.accounts_frame = ctk.CTkScrollableFrame(content, fg_color="transparent")
        self.accounts_frame.pack(fill="both", expand=True, padx=10, pady=(0, 12))

        self.refresh_services()

    def on_database_changed(self):
        """This method will be called automatically when password_manager.py updates the data"""
        self.refresh_services()

    def refresh_services(self):
        for widget in self.services_frame.winfo_children():
            widget.destroy()

        services = self.pm.get_all_services()

        if self.selected_service not in services:
            self.selected_service = None

        if self.selected_service is None and services:
            self.selected_service = services[0]

        if not services:
            ctk.CTkLabel(
                self.services_frame, text="No passwords yet", text_color=UIConfig.TEXT_MUTED,
                font=ctk.CTkFont(size=14),
            ).pack(pady=20)
        else:
            for name in services:
                self._service_button(name)

        self.render_accounts()

    def _service_button(self, name):
        selected = name == self.selected_service

        row = ctk.CTkFrame(self.services_frame, fg_color="transparent")
        row.pack(fill="x", pady=2, padx=4)

        ctk.CTkButton(
            row, text=name.capitalize(), anchor="w", height=38,
            font=ctk.CTkFont(size=15),
            fg_color=UIConfig.ACCENT if selected else "transparent",
            text_color=UIConfig.ACCENT_TEXT if selected else "gray92",
            hover=False,
            command=lambda n=name: self.select_service(n),
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            row, text="🗑", width=42, height=42,
            font=ctk.CTkFont(size=16),
            hover_color=UIConfig.CAN_HOVER,
            fg_color="transparent",
            text_color="white",
            command=lambda n=name: self.delete_entire_service(n),
        ).pack(side="right", padx=(4, 0))

    def select_service(self, name):
        self.selected_service = name
        self.refresh_services()

    def render_accounts(self):
        for widget in self.accounts_frame.winfo_children():
            widget.destroy()

        accounts = self.pm.get_password(self.selected_service) or []

        if not accounts:
            ctk.CTkLabel(
                self.accounts_frame, text="Create a new service",
                text_color=UIConfig.TEXT_MUTED, font=ctk.CTkFont(size=14),
            ).pack(pady=40)
            return

        for acc in accounts:
            self._account_card(acc)

    def delete_entire_service(self, service):
        self.app.confirm(
            f"Delete the “{service}” service along with ALL of its accounts?\nThis action cannot be undone.",
            lambda: self._do_delete_entire_service(service),
        )

    def _do_delete_entire_service(self, service):
        self.pm.delete_service(service)

        self.app.toast(f"The {service} service has been deleted", "success")

    def _account_card(self, acc):
        card = ctk.CTkFrame(self.accounts_frame, corner_radius=12)
        card.pack(fill="x", pady=6, padx=4)

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=(16, 8), pady=12)

        ctk.CTkLabel(
            info, text=acc["username"], anchor="w",
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(fill="x")
        pw_text = "•" * 12
        ctk.CTkLabel(
            info, text=pw_text, anchor="w", text_color=UIConfig.TEXT_MUTED,
            font=ctk.CTkFont(size=15),
        ).pack(fill="x")

        actions = ctk.CTkFrame(card, fg_color="transparent")
        actions.pack(side="right", padx=(8, 12))
        ctk.CTkButton(
            actions, text="Copy", width=104, height=36,
            font=ctk.CTkFont(size=14),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=lambda p=acc["password"]: self.copy(p),
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            actions, text="🗑", width=44, height=36,
            font=ctk.CTkFont(size=15),
            hover_color=UIConfig.CAN_HOVER,
            fg_color="transparent",
            text_color="white",
            command=lambda u=acc["username"]: self.delete_account(u),
        ).pack(side="left", padx=4)

    def copy(self, text):
        is_copied_sec = False
        if sys.platform == "win32":
            try:
                import win32clipboard
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()

                win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)

                cf_history = win32clipboard.RegisterClipboardFormat("CanIncludeInClipboardHistory")
                cf_cloud = win32clipboard.RegisterClipboardFormat("CanUploadToCloudClipboard")

                win32clipboard.SetClipboardData(cf_history, b'\x00\x00\x00\x00')
                win32clipboard.SetClipboardData(cf_cloud, b'\x00\x00\x00\x00')

                win32clipboard.CloseClipboard()
                is_copied_sec = True
            except Exception:
                try:
                    win32clipboard.CloseClipboard()
                except:
                    pass

        if not is_copied_sec:
            self.app.clipboard_clear()
            self.app.clipboard_append(text)
            self.app.update()

        self.app._last_copied_text = text
        self.app.toast("Password copied", "success")
        self.app.after(15000, lambda: self.app.clear_clipboard_if_match(text))

    def delete_account(self, username):
        service = self.selected_service
        self.app.confirm(
            f"Delete “{username}” for “{service}”?",
            lambda: self._do_delete(service, username),
        )

    def _do_delete(self, service, username):
        if self.pm.delete_account(service, username):
            self.app.toast("Account deleted", "success")

    def open_add(self):
        def save(event=None):
            svc_input = service.get().strip()
            user = username.get().strip()
            pwd = password.get()

            if not svc_input or not user or not pwd:
                error.configure(text="Please fill in all the fields.")
                return

            actual_svc = svc_input
            existing_services = self.pm.get_all_services()
            for existing in existing_services:
                if existing.lower() == svc_input.lower():
                    actual_svc = existing
                    break

            try:
                status = self.pm.add_password(actual_svc, user, pwd)

                if status == "exists":
                    modal.destroy()
                    self.app.confirm(
                        f"The “{user}” account for “{actual_svc}” already exists. Would you like to reset the password?",
                        lambda: self._overwrite(actual_svc, user, pwd),
                        ok_text="Overwrite", danger=False,
                    )
                    return

                if status in ("added", "updated"):
                    modal.destroy()
                    self.selected_service = actual_svc
                    self.app.toast("Password saved", "success")
                else:
                    error.configure(text="Unable to save the password.")
            except Exception as e:
                error.configure(text=f"Database write error: {str(e)}")

        modal = ModalWindow(self.app, title="Add a password", on_confirm=save)
        existing_services = self.pm.get_all_services()

        service = ctk.CTkComboBox(
            modal.body,
            values=existing_services if existing_services else [""],
            width=340, height=44, font=ctk.CTkFont(size=15),
            dropdown_font=ctk.CTkFont(size=14),
            button_color=UIConfig.ACCENT,
            button_hover_color=UIConfig.ACCENT_HOVER
        )
        if self.selected_service:
            service.set(self.selected_service)
        else:
            service.set("")

        service.pack(pady=6)

        username = ctk.CTkEntry(
            modal.body, placeholder_text="Login / email",
            width=340, height=44, font=ctk.CTkFont(size=15)
        )
        username.pack(pady=6)

        pw_row = ctk.CTkFrame(modal.body, fg_color="transparent")
        pw_row.pack(pady=6)

        password = ctk.CTkEntry(
            pw_row, placeholder_text="Password", width=258, height=44,
            show="•", font=ctk.CTkFont(size=15)
        )
        password.pack(side="left")

        def generate():
            pwd = PasswordManager.generate_strong_password()
            password.delete(0, "end")
            password.insert(0, pwd)
            password.configure(show="")

        ctk.CTkButton(
            pw_row, text="Gen.", width=72, height=44, font=ctk.CTkFont(size=14),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=generate
        ).pack(side="left", padx=(8, 0))

        error = ctk.CTkLabel(modal.body, text="", text_color=UIConfig.DANGER, font=ctk.CTkFont(size=14))
        error.pack(pady=(6, 0))

        password.bind("<Return>", save)

    def _overwrite(self, service, username, password):
        try:
            status = self.pm.add_password(service, username, password, overwrite=True)
            if status in ("added", "updated"):
                self.selected_service = service
                self.app.toast("Password updated", "success")
        except Exception as e:
            self.app.toast(f"Error: {str(e)}", "error")

    def open_settings(self):
        modal = ModalWindow(self.app, title="Settings", custom_buttons=True)

        ctk.CTkButton(
            modal.body, text="Change the master password", width=320, height=44, font=ctk.CTkFont(size=17),
            fg_color=UIConfig.ACCENT, hover_color=UIConfig.ACCENT_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=lambda: self._open_change_password(modal)
        ).pack(pady=6)

        ctk.CTkButton(
            modal.body, text="Delete database & master password", width=320, height=44, font=ctk.CTkFont(size=17),
            fg_color=UIConfig.DANGER, hover_color=UIConfig.DANGER_HOVER, text_color=UIConfig.ACCENT_TEXT,
            command=lambda: self._confirm_delete_vault(modal)
        ).pack(pady=6)

        ctk.CTkButton(
            modal.body, text="Close", width=320, height=44, font=ctk.CTkFont(size=17),
            fg_color="transparent", border_width=1, text_color=UIConfig.TEXT_MAIN,
            hover_color=UIConfig.BORDER, command=modal.destroy
        ).pack(pady=(6, 18))

    def _open_change_password(self, previous_modal):
        previous_modal.destroy()

        def submit():
            p1 = new_pw.get()
            p2 = confirm_pw.get()

            if not p1:
                error.configure(text="The password cannot be blank!")
                return
            if len(p1) < 8:
                error.configure(text="Your password must be at least 8 characters long!")
                return
            if p1 != p2:
                error.configure(text="The passwords don't match!")
                return

            try:
                if self.pm.change_master_password(p1):
                    modal.destroy()
                    self.app.toast("The master password has been changed", "success")
                else:
                    error.configure(text="The password could not be changed.")
            except Exception as e:
                error.configure(text=f"Error: {str(e)}")

        modal = ModalWindow(self.app, title="New master password", on_confirm=submit)

        new_pw = ctk.CTkEntry(modal.body, placeholder_text="New Password", show="•", width=320, height=46)
        new_pw.pack(pady=6)

        confirm_pw = ctk.CTkEntry(modal.body, placeholder_text="Re-enter your new password", show="•", width=320, height=46)
        confirm_pw.pack(pady=6)

        error = ctk.CTkLabel(modal.body, text="", text_color=UIConfig.DANGER, font=ctk.CTkFont(size=14))
        error.pack(pady=(6, 0))

    def _confirm_delete_vault(self, settings_overlay):
        settings_overlay.destroy()
        self.app.confirm(
            "Delete the ENTIRE password database and the master password?\n"
            "This action cannot be undone.",
            self._do_delete_vault,
            ok_text="Delete All",
        )

    def _do_delete_vault(self):
        try:
            self.pm.delete_vault()
            deletion_error = None
        except Exception as e:
            deletion_error = str(e)

        self.pm.unsubscribe(self.on_database_changed)
        self.app.pm = None

        if deletion_error:
            self.app.toast("File deletion error, check data folder manually", "error")
        else:
            self.app.toast("The database has been deleted", "success")

        self.app.show_login()

    def logout(self):
        if self.pm:
            self.pm.unsubscribe(self.on_database_changed)
        self.app.pm = None
        self.app.show_login()


if __name__ == "__main__":
    App().mainloop()
