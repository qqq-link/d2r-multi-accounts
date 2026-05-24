import configparser
import os
import re
import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk


# Defaults
def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = app_dir()
CONFIG_PATH = APP_DIR / "config.ini"
APP_VERSION = "1.10-cn"
APP_AUTHOR = "silverwind"
DONATE_URL = "https://buymeacoffee.com/silverwind"

DEFAULT_GLOBAL = {
    "D2RGamePath": r"D:\Diablo II Resurrected\D2R.exe",
    "HandleExePath": r"Handle\handle64.exe",
    "TempFilePath": r"Handle\handles_temp.txt",
    "DefaultServer": "cn",
    "WindowInitDelay": "3",
    "MenuReturnDelay": "5",
    "LogRetentionDays": "30",
    "LogEnabled": "false",
}

SERVER_CODE_TO_DISPLAY = {
    "us": "US",
    "eu": "EU",
    "kr": "Asia",
    "cn": "China",
}
SERVER_DISPLAY_TO_CODE = {display: code for code, display in SERVER_CODE_TO_DISPLAY.items()}
SERVER_OPTIONS = list(SERVER_CODE_TO_DISPLAY.values())
WINDOW_MODE_OPTIONS = ["Fullscreen", "Windowed"]
ACCOUNT_COLUMNS = [
    ("DisplayName", 18),
    ("Username", 28),
    ("Password", 18),
    ("Server", 9),
    ("WindowMode", 12),
    ("ModValue", 20),
    ("modeTxt", 18),
    ("Launch", 9),
    ("Delete", 9),
]
GROUP_COLUMNS = [
    ("DisplayName", 24),
    ("Accounts", 52),
    ("Select Accounts", 16),
    ("Launch", 9),
    ("Delete", 9),
]


class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.window = None
        self.widget.bind("<Enter>", self.show)
        self.widget.bind("<Leave>", self.hide)

    def show(self, _event=None):
        if self.window or not self.text:
            return
        x = self.widget.winfo_rootx() + 12
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        self.window = tk.Toplevel(self.widget)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x}+{y}")
        label = ttk.Label(
            self.window,
            text=self.text,
            background="#ffffe0",
            relief="solid",
            borderwidth=1,
            padding=(6, 3),
        )
        label.pack()

    def hide(self, _event=None):
        if self.window:
            self.window.destroy()
            self.window = None


class D2RLauncherUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f"D2R Multi Accounts Launcher v{APP_VERSION}")
        self.root.geometry("1280x760")
        self.root.minsize(1120, 640)

        self.d2r_path = tk.StringVar(value=DEFAULT_GLOBAL["D2RGamePath"])
        self.handle_path = tk.StringVar(value=DEFAULT_GLOBAL["HandleExePath"])
        self.temp_file_path = tk.StringVar(value=DEFAULT_GLOBAL["TempFilePath"])
        self.default_server = tk.StringVar(value=DEFAULT_GLOBAL["DefaultServer"])
        self.window_init_delay = tk.StringVar(value=DEFAULT_GLOBAL["WindowInitDelay"])
        self.menu_return_delay = tk.StringVar(value=DEFAULT_GLOBAL["MenuReturnDelay"])
        self.log_retention_days = tk.StringVar(value=DEFAULT_GLOBAL["LogRetentionDays"])
        self.log_enabled = tk.BooleanVar(value=False)
        self.status_text = tk.StringVar(value="Ready")

        self.rows_data = []
        self.group_rows = []

        self.on_launch_all = self._backend_not_connected
        self.on_close_handles = self._backend_not_connected
        self.on_close_all_instances = self._backend_not_connected
        self.on_launch_account = lambda _index: self._backend_not_connected()
        self.on_launch_group = lambda _index: self._backend_not_connected()

        self.setup_ui()
        D2RLauncherUI.load_settings(self)

    # UI setup
    def setup_ui(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        self._setup_global_section()
        self._setup_account_section()
        self._setup_group_section()
        self._setup_bottom_section()

    def _setup_global_section(self):
        frame = ttk.LabelFrame(self.root, text="Global")
        frame.pack(fill="x", padx=10, pady=8)

        ttk.Label(frame, text="D2RGamePath").grid(row=0, column=0, padx=4, pady=3, sticky="e")
        ttk.Entry(frame, textvariable=self.d2r_path, width=58).grid(row=0, column=1, padx=4, pady=3, sticky="ew")
        ttk.Button(frame, text="Set D2R.exe", command=self.browse_d2r).grid(row=0, column=2, padx=4, pady=3)

        ttk.Label(frame, text="HandleExePath").grid(row=0, column=3, padx=4, pady=3, sticky="e")
        ttk.Entry(frame, textvariable=self.handle_path, width=42).grid(row=0, column=4, padx=4, pady=3, sticky="ew")
        ttk.Button(frame, text="Set handle64.exe", command=self.browse_handle).grid(row=0, column=5, padx=4, pady=3)

        ttk.Label(frame, text="TempFilePath").grid(row=1, column=0, padx=4, pady=3, sticky="e")
        ttk.Entry(frame, textvariable=self.temp_file_path, width=58).grid(row=1, column=1, padx=4, pady=3, sticky="ew")

        ttk.Label(frame, text="DefaultServer").grid(row=1, column=3, padx=4, pady=3, sticky="e")
        ttk.Combobox(frame, textvariable=self.default_server, values=SERVER_OPTIONS, width=10, state="readonly").grid(row=1, column=4, padx=4, pady=3, sticky="w")

        numeric_frame = ttk.Frame(frame)
        numeric_frame.grid(row=2, column=0, columnspan=6, padx=4, pady=3, sticky="w")

        ttk.Label(numeric_frame, text="WindowInitDelay").pack(side="left")
        ttk.Entry(numeric_frame, textvariable=self.window_init_delay, width=6).pack(side="left", padx=(4, 16))
        ttk.Label(numeric_frame, text="MenuReturnDelay").pack(side="left")
        ttk.Entry(numeric_frame, textvariable=self.menu_return_delay, width=6).pack(side="left", padx=(4, 16))
        ttk.Label(numeric_frame, text="LogRetentionDays").pack(side="left")
        ttk.Entry(numeric_frame, textvariable=self.log_retention_days, width=6).pack(side="left", padx=(4, 16))
        ttk.Checkbutton(numeric_frame, text="Log Enabled", variable=self.log_enabled, command=self.on_log_toggle).pack(side="left", padx=(8, 0))

        frame.columnconfigure(1, weight=2)
        frame.columnconfigure(4, weight=1)

    def _setup_account_section(self):
        frame = ttk.LabelFrame(self.root, text="Accounts")
        frame.pack(fill="both", expand=True, padx=10, pady=6)

        for col, (text, width) in enumerate(ACCOUNT_COLUMNS):
            ttk.Label(frame, text=text, anchor="center", font=("Arial", 9, "bold"), relief="solid", padding=4).grid(row=0, column=col, sticky="nsew")
            frame.columnconfigure(col, weight=1, minsize=width * 8)

        self.account_canvas = tk.Canvas(frame, height=220, highlightthickness=0)
        self.account_canvas.grid(row=1, column=0, columnspan=len(ACCOUNT_COLUMNS), sticky="nsew")
        account_scroll = ttk.Scrollbar(frame, orient="vertical", command=self.account_canvas.yview)
        account_scroll.grid(row=1, column=len(ACCOUNT_COLUMNS), sticky="ns")
        self.account_canvas.configure(yscrollcommand=account_scroll.set)

        self.account_frame = ttk.Frame(self.account_canvas)
        for col, (_text, width) in enumerate(ACCOUNT_COLUMNS):
            self.account_frame.columnconfigure(col, weight=1, minsize=width * 8)
        self.account_window = self.account_canvas.create_window((0, 0), window=self.account_frame, anchor="nw")
        self.account_frame.bind("<Configure>", lambda _e: self.account_canvas.configure(scrollregion=self.account_canvas.bbox("all")))
        self.account_canvas.bind("<Configure>", lambda e: self.account_canvas.itemconfigure(self.account_window, width=e.width))

        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=4)
        ttk.Button(button_frame, text="Add Account", command=self.add_account_row).pack(side="left", padx=6)
        ttk.Button(button_frame, text="Launch All", command=lambda: self.on_launch_all()).pack(side="left", padx=6)
        ttk.Button(button_frame, text="Close Handles", command=lambda: self.on_close_handles()).pack(side="left", padx=6)
        tk.Button(
            button_frame,
            text="Close All Instances",
            bg="#c0392b",
            fg="white",
            activebackground="#922b21",
            activeforeground="white",
            relief="flat",
            command=lambda: self.on_close_all_instances(),
        ).pack(side="left", padx=6)
        ttk.Button(button_frame, text="Load Settings", command=lambda: D2RLauncherUI.load_settings(self)).pack(side="right", padx=6)
        ttk.Button(button_frame, text="Save Settings", command=lambda: D2RLauncherUI.save_settings(self)).pack(side="right", padx=6)

    def _setup_group_section(self):
        frame = ttk.LabelFrame(self.root, text="Groups")
        frame.pack(fill="both", expand=True, padx=10, pady=6)

        for col, (text, width) in enumerate(GROUP_COLUMNS):
            ttk.Label(frame, text=text, anchor="center", font=("Arial", 9, "bold"), relief="solid", padding=4).grid(row=0, column=col, sticky="nsew")
            frame.columnconfigure(col, weight=1, minsize=width * 8)

        self.group_frame = ttk.Frame(frame)
        for col, (_text, width) in enumerate(GROUP_COLUMNS):
            self.group_frame.columnconfigure(col, weight=1, minsize=width * 8)
        self.group_frame.grid(row=1, column=0, columnspan=len(GROUP_COLUMNS), sticky="nsew")

        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill="x", padx=10, pady=4)
        ttk.Button(button_frame, text="Add Group", command=self.add_group_row).pack(side="left", padx=6)

    def _setup_bottom_section(self):
        bottom = ttk.Frame(self.root)
        bottom.pack(fill="both", padx=10, pady=(4, 10))

        status_frame = ttk.Frame(bottom)
        status_frame.pack(fill="x")
        ttk.Label(status_frame, text="Status:", font=("Arial", 9, "bold")).pack(side="left")
        self.status_label = ttk.Label(status_frame, textvariable=self.status_text, foreground="green", font=("Arial", 9, "bold"))
        self.status_label.pack(side="left", padx=6)
        ttk.Label(status_frame, text=f"v{APP_VERSION} | by {APP_AUTHOR}", foreground="#666666").pack(side="right")
        donate_label = ttk.Label(status_frame, text="Donate", foreground="#1f6feb", cursor="hand2")
        donate_label.pack(side="right", padx=(0, 12))
        donate_label.bind("<Button-1>", lambda _event: webbrowser.open_new_tab(DONATE_URL))
        Tooltip(donate_label, "Buy the author a coffee if this launcher helps you.")

        self.log_text = scrolledtext.ScrolledText(bottom, height=6, state="disabled", wrap="word")
        self.log_text.pack(fill="both", expand=False, pady=(6, 0))

    # Account table
    def add_account_row(self, data=None):
        row_index = len(self.rows_data)

        ent_display = ttk.Entry(self.account_frame, width=18)
        ent_display.grid(row=row_index, column=0, sticky="nsew", padx=1, pady=1)
        ent_username = ttk.Entry(self.account_frame, width=28)
        ent_username.grid(row=row_index, column=1, sticky="nsew", padx=1, pady=1)
        ent_password = ttk.Entry(self.account_frame, width=18, show="*")
        ent_password.grid(row=row_index, column=2, sticky="nsew", padx=1, pady=1)
        cmb_server = ttk.Combobox(self.account_frame, values=SERVER_OPTIONS, state="readonly", width=9)
        cmb_server.grid(row=row_index, column=3, sticky="nsew", padx=1, pady=1)
        cmb_window = ttk.Combobox(self.account_frame, values=WINDOW_MODE_OPTIONS, state="readonly", width=12)
        cmb_window.grid(row=row_index, column=4, sticky="nsew", padx=1, pady=1)
        ent_mod = ttk.Entry(self.account_frame, width=20)
        ent_mod.grid(row=row_index, column=5, sticky="nsew", padx=1, pady=1)
        ent_mode_txt = ttk.Entry(self.account_frame, width=18)
        ent_mode_txt.grid(row=row_index, column=6, sticky="nsew", padx=1, pady=1)

        btn_launch = ttk.Button(self.account_frame, text="Launch", command=lambda index=row_index: self.launch_account_row(index))
        btn_launch.grid(row=row_index, column=7, sticky="nsew", padx=1, pady=1)
        btn_delete = ttk.Button(self.account_frame, text="Delete", command=lambda index=row_index: self.delete_account_row(index))
        btn_delete.grid(row=row_index, column=8, sticky="nsew", padx=1, pady=1)

        if data:
            ent_display.insert(0, data.get("DisplayName", ""))
            ent_username.insert(0, data.get("Username", ""))
            ent_password.insert(0, data.get("Password", ""))
            cmb_server.set(self._server_to_display(data.get("Server", DEFAULT_GLOBAL["DefaultServer"]) or DEFAULT_GLOBAL["DefaultServer"]))
            cmb_window.set(data.get("WindowMode", "Windowed") or "Windowed")
            ent_mod.insert(0, data.get("ModValue", ""))
            ent_mode_txt.insert(0, data.get("ModeTxt", ""))
        else:
            cmb_server.set(self._server_to_display(DEFAULT_GLOBAL["DefaultServer"]))
            cmb_window.set("Windowed")

        self.rows_data.append({
            "display_name": ent_display,
            "username": ent_username,
            "password": ent_password,
            "server": cmb_server,
            "window_mode": cmb_window,
            "mod_value": ent_mod,
            "mode_txt": ent_mode_txt,
            "launch_button": btn_launch,
            "delete_button": btn_delete,
        })

    def launch_account_row(self, index):
        if 0 <= index < len(self.rows_data):
            self.on_launch_account(index)

    def delete_account_row(self, index):
        if index < 0 or index >= len(self.rows_data):
            return
        account_values = self.get_accounts_data()
        account_values.pop(index)
        self.load_accounts_data(account_values)
        self.set_status("Account deleted.")

    def clear_accounts(self):
        for row in self.rows_data:
            for widget in row.values():
                widget.destroy()
        self.rows_data = []

    def load_accounts_data(self, accounts):
        self.clear_accounts()
        for account in accounts:
            self.add_account_row(account)

    def get_accounts_data(self):
        accounts = []
        for row in self.rows_data:
            accounts.append({
                "DisplayName": row["display_name"].get().strip(),
                "Username": row["username"].get().strip(),
                "Password": row["password"].get().strip(),
                "Server": self._server_to_code(row["server"].get()),
                "WindowMode": row["window_mode"].get().strip() or "Windowed",
                "ModValue": row["mod_value"].get().strip(),
                "ModeTxt": row["mode_txt"].get().strip(),
            })
        return accounts

    def get_account_display_names(self):
        return [account["DisplayName"] for account in self.get_accounts_data() if account["DisplayName"]]

    # Group table
    def add_group_row(self, data=None):
        row_index = len(self.group_rows)

        ent_display = ttk.Entry(self.group_frame, width=24)
        ent_display.grid(row=row_index, column=0, sticky="nsew", padx=1, pady=1)
        ent_accounts = ttk.Entry(self.group_frame, width=52)
        ent_accounts.grid(row=row_index, column=1, sticky="nsew", padx=1, pady=1)
        btn_select = ttk.Button(self.group_frame, text="Select...", command=lambda index=row_index: self.open_group_account_selector(index))
        btn_select.grid(row=row_index, column=2, sticky="nsew", padx=1, pady=1)
        btn_launch = ttk.Button(self.group_frame, text="Launch", command=lambda index=row_index: self.launch_group_row(index))
        btn_launch.grid(row=row_index, column=3, sticky="nsew", padx=1, pady=1)
        btn_delete = ttk.Button(self.group_frame, text="Delete", command=lambda index=row_index: self.delete_group_row(index))
        btn_delete.grid(row=row_index, column=4, sticky="nsew", padx=1, pady=1)

        if data:
            ent_display.insert(0, data.get("DisplayName", ""))
            ent_accounts.insert(0, data.get("Accounts", ""))

        self.group_rows.append({
            "display_name": ent_display,
            "accounts": ent_accounts,
            "select_button": btn_select,
            "launch_button": btn_launch,
            "delete_button": btn_delete,
        })

    def open_group_account_selector(self, index):
        if index < 0 or index >= len(self.group_rows):
            return

        names = self.get_account_display_names()
        if not names:
            messagebox.showinfo("Accounts", "No account DisplayName values are available.")
            return

        current = {
            value.strip()
            for value in self.group_rows[index]["accounts"].get().split(",")
            if value.strip()
        }

        window = tk.Toplevel(self.root)
        window.title("Select Accounts")
        window.transient(self.root)
        window.grab_set()

        vars_by_name = {}
        for row, name in enumerate(names):
            var = tk.BooleanVar(value=name in current)
            vars_by_name[name] = var
            ttk.Checkbutton(window, text=name, variable=var).grid(row=row, column=0, padx=12, pady=3, sticky="w")

        def apply_selection():
            selected = [name for name in names if vars_by_name[name].get()]
            entry = self.group_rows[index]["accounts"]
            entry.delete(0, tk.END)
            entry.insert(0, ",".join(selected))
            window.destroy()

        buttons = ttk.Frame(window)
        buttons.grid(row=len(names), column=0, padx=12, pady=10, sticky="e")
        ttk.Button(buttons, text="Cancel", command=window.destroy).pack(side="right", padx=4)
        ttk.Button(buttons, text="Apply", command=apply_selection).pack(side="right", padx=4)

    def launch_group_row(self, index):
        if 0 <= index < len(self.group_rows):
            self.on_launch_group(index)

    def delete_group_row(self, index):
        if index < 0 or index >= len(self.group_rows):
            return
        group_values = self.get_groups_data()
        group_values.pop(index)
        self.load_groups_data(group_values)
        self.set_status("Group deleted.")

    def remove_last_group(self):
        if self.group_rows:
            self.delete_group_row(len(self.group_rows) - 1)

    def clear_groups(self):
        for row in self.group_rows:
            for widget in row.values():
                if hasattr(widget, "destroy"):
                    widget.destroy()
        self.group_rows = []

    def load_groups_data(self, groups):
        self.clear_groups()
        for group in groups:
            self.add_group_row(group)

    def get_groups_data(self):
        groups = []
        for row in self.group_rows:
            groups.append({
                "DisplayName": row["display_name"].get().strip(),
                "Accounts": row["accounts"].get().strip(),
            })
        return groups

    # Config load/save
    def browse_d2r(self):
        path = filedialog.askopenfilename(title="Select D2R.exe", filetypes=[("D2R executable", "D2R.exe"), ("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.d2r_path.set(path)

    def browse_handle(self):
        path = filedialog.askopenfilename(title="Select handle64.exe", filetypes=[("Handle executable", "handle64.exe"), ("Executable", "*.exe"), ("All files", "*.*")])
        if path:
            self.handle_path.set(path)

    def load_settings(self):
        config = self._read_config()
        global_data = self._read_global(config)
        self.set_global_data(global_data)
        self.load_accounts_data(self._read_accounts(config))
        self.load_groups_data(self._read_groups(config))
        self.set_status("Settings loaded.")

    def save_settings(self):
        problems = self.validate_ui_data()
        if problems:
            messagebox.showwarning("Validation", "\n".join(problems))

        config = self._build_config()
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATH.open("w", encoding="utf-8") as file:
            config.write(file)
        self.set_status(f"Settings saved to {CONFIG_PATH}")

    def get_global_data(self):
        return {
            "D2RGamePath": self.d2r_path.get().strip(),
            "HandleExePath": self.handle_path.get().strip(),
            "TempFilePath": self.temp_file_path.get().strip(),
            "DefaultServer": self._server_to_code(self.default_server.get()) or DEFAULT_GLOBAL["DefaultServer"],
            "WindowInitDelay": self.window_init_delay.get().strip() or DEFAULT_GLOBAL["WindowInitDelay"],
            "MenuReturnDelay": self.menu_return_delay.get().strip() or DEFAULT_GLOBAL["MenuReturnDelay"],
            "LogRetentionDays": self.log_retention_days.get().strip() or DEFAULT_GLOBAL["LogRetentionDays"],
            "LogEnabled": "true" if self.log_enabled.get() else "false",
        }

    def set_global_data(self, data):
        self.d2r_path.set(data.get("D2RGamePath", DEFAULT_GLOBAL["D2RGamePath"]))
        self.handle_path.set(data.get("HandleExePath", DEFAULT_GLOBAL["HandleExePath"]))
        self.temp_file_path.set(data.get("TempFilePath", DEFAULT_GLOBAL["TempFilePath"]))
        self.default_server.set(self._server_to_display(data.get("DefaultServer", DEFAULT_GLOBAL["DefaultServer"]) or DEFAULT_GLOBAL["DefaultServer"]))
        self.window_init_delay.set(data.get("WindowInitDelay", DEFAULT_GLOBAL["WindowInitDelay"]))
        self.menu_return_delay.set(data.get("MenuReturnDelay", DEFAULT_GLOBAL["MenuReturnDelay"]))
        self.log_retention_days.set(data.get("LogRetentionDays", DEFAULT_GLOBAL["LogRetentionDays"]))
        self.log_enabled.set(self._to_bool(data.get("LogEnabled", DEFAULT_GLOBAL["LogEnabled"])))

    # INI serialization
    def _read_config(self):
        config = configparser.ConfigParser()
        config.optionxform = str
        if CONFIG_PATH.exists():
            config.read(CONFIG_PATH, encoding="utf-8")
        return config

    def _read_global(self, config):
        data = dict(DEFAULT_GLOBAL)
        if config.has_section("Global"):
            for key in DEFAULT_GLOBAL:
                data[key] = config["Global"].get(key, data[key])
        return data

    def _read_accounts(self, config):
        accounts = []
        for section in config.sections():
            if not section.startswith("Account."):
                continue
            account = config[section]
            accounts.append({
                "DisplayName": account.get("DisplayName", section.split(".", 1)[1]).strip(),
                "Username": account.get("Username", "").strip(),
                "Password": account.get("Password", "").strip(),
                "Server": account.get("Server", "").strip(),
                "WindowMode": account.get("WindowMode", "Windowed").strip() or "Windowed",
                "ModValue": account.get("ModValue", "").strip(),
                "ModeTxt": account.get("ModeTxt", "").strip(),
            })
        return accounts

    def _read_groups(self, config):
        groups = []
        for section in config.sections():
            if not section.startswith("Group."):
                continue
            group = config[section]
            groups.append({
                "DisplayName": group.get("DisplayName", section.split(".", 1)[1]).strip(),
                "Accounts": group.get("Accounts", "").strip(),
            })
        return groups

    def _build_config(self):
        config = configparser.ConfigParser()
        config.optionxform = str
        config["Global"] = self.get_global_data()

        used_sections = set()
        for index, account in enumerate(self.get_accounts_data(), start=1):
            section_name = self._unique_section_name("Account", account["DisplayName"], index, used_sections)
            used_sections.add(section_name)
            config[section_name] = {
                "DisplayName": account["DisplayName"],
                "Username": account["Username"],
                "Password": account["Password"],
                "Server": account["Server"],
                "WindowMode": account["WindowMode"],
                "ModValue": account["ModValue"],
                "ModeTxt": account["ModeTxt"],
            }

        used_group_sections = set()
        for index, group in enumerate(self.get_groups_data(), start=1):
            section_name = self._unique_section_name("Group", group["DisplayName"], index, used_group_sections)
            used_group_sections.add(section_name)
            config[section_name] = {
                "DisplayName": group["DisplayName"],
                "Accounts": group["Accounts"],
            }

        return config

    def _unique_section_name(self, prefix, display_name, index, used):
        suffix = self._section_suffix(display_name) or f"{prefix}{index}"
        base = f"{prefix}.{suffix}"
        candidate = base
        counter = 2
        while candidate in used:
            candidate = f"{base}_{counter}"
            counter += 1
        return candidate

    def _section_suffix(self, value):
        value = value.strip()
        value = re.sub(r"[\[\]\r\n]", "", value)
        return value

    def _to_bool(self, value):
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    def _server_to_display(self, value):
        value = str(value or "").strip()
        return SERVER_CODE_TO_DISPLAY.get(value.lower(), value)

    def _server_to_code(self, value):
        value = str(value or "").strip()
        return SERVER_DISPLAY_TO_CODE.get(value, value.lower())

    # Validation
    def validate_ui_data(self):
        problems = []
        display_names = []
        for index, account in enumerate(self.get_accounts_data(), start=1):
            display = account["DisplayName"]
            if not display:
                problems.append(f"Account row {index}: DisplayName is empty.")
            elif display in display_names:
                problems.append(f"Account row {index}: DisplayName '{display}' is duplicated.")
            display_names.append(display)

            if account["Server"] and account["Server"] not in SERVER_CODE_TO_DISPLAY:
                problems.append(f"Account '{display or index}': Server is invalid.")
            if account["WindowMode"] not in WINDOW_MODE_OPTIONS:
                problems.append(f"Account '{display or index}': WindowMode is invalid.")

        account_names = set(name for name in display_names if name)
        for index, group in enumerate(self.get_groups_data(), start=1):
            if not group["DisplayName"]:
                problems.append(f"Group row {index}: DisplayName is empty.")
            for account_name in [item.strip() for item in group["Accounts"].split(",") if item.strip()]:
                if account_name not in account_names:
                    problems.append(f"Group '{group['DisplayName'] or index}': Account '{account_name}' does not exist.")

        for key in ("WindowInitDelay", "MenuReturnDelay", "LogRetentionDays"):
            value = self.get_global_data()[key]
            if not value.isdigit():
                problems.append(f"Global {key} must be a non-negative integer.")

        return problems

    # UI logging
    def is_log_enabled(self):
        return self.log_enabled.get()

    def append_log(self, text):
        if not self.is_log_enabled():
            return
        masked = self._mask_email(str(text))
        self.log_text.configure(state="normal")
        self.log_text.insert(tk.END, masked + os.linesep)
        self.log_text.see(tk.END)
        self.log_text.configure(state="disabled")

    def _mask_email(self, text):
        return re.sub(
            r"([A-Za-z0-9._%+-])([A-Za-z0-9._%+-]*)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})",
            lambda match: f"{match.group(1)}***@{match.group(3)}",
            text,
        )

    def set_status(self, text, color="green"):
        self.status_text.set(text)
        if hasattr(self, "status_label"):
            self.status_label.configure(foreground=color)

    def on_log_toggle(self):
        if self.log_enabled.get():
            self.set_status("UI log enabled.")
            self.append_log("UI log enabled. Runtime messages will appear here.")
        else:
            self.set_status("UI log disabled.")

    def _backend_not_connected(self):
        message = "Launch backend is not connected. Run d2r_launcher.py, not dr2_ui.py."
        self.set_status(message, color="red")
        messagebox.showwarning("Backend Not Connected", message)


if __name__ == "__main__":
    root = tk.Tk()
    app = D2RLauncherUI(root)
    root.mainloop()
