import ctypes
import datetime
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path
from tkinter import messagebox
import tkinter as tk

from dr2_ui import D2RLauncherUI


# Defaults / constants
def app_dir():
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


APP_DIR = app_dir()
LOG_DIR = APP_DIR / "logs"

SERVER_ADDRESSES = {
    "us": "us.actual.battle.net",
    "eu": "eu.actual.battle.net",
    "kr": "kr.actual.battle.net",
    "cn": "cn.actual.battlenet.com.cn",
}


# Admin
def is_windows():
    return os.name == "nt"


def is_admin():
    if not is_windows():
        return False
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def elevate():
    if not is_windows() or is_admin():
        return False
    if getattr(sys, "frozen", False):
        params = " ".join([f'"{arg}"' for arg in sys.argv[1:]])
    else:
        params = " ".join([f'"{arg}"' for arg in sys.argv])
    try:
        ctypes.windll.shell32.ShellExecuteW(None, "runas", sys.executable, params, None, 1)
        return True
    except Exception:
        return False


# Logging
def mask_email(text):
    return re.sub(
        r"([A-Za-z0-9._%+-])([A-Za-z0-9._%+-]*)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})",
        lambda match: f"{match.group(1)}***@{match.group(3)}",
        str(text),
    )


class RuntimeLogger:
    def __init__(self, ui):
        self.ui = ui

    def cleanup_old_logs(self):
        try:
            days = int(self.ui.get_global_data().get("LogRetentionDays", "30"))
        except ValueError:
            days = 30
        if days <= 0:
            return

        LOG_DIR.mkdir(parents=True, exist_ok=True)
        cutoff = time.time() - days * 86400
        for path in LOG_DIR.glob("D2R_Launch_*.log"):
            try:
                if path.stat().st_mtime < cutoff:
                    path.unlink()
            except OSError:
                pass

    def write(self, message, level="INFO", ui=True):
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        masked = mask_email(message)
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{timestamp}] [{level}] {masked}"
        log_path = LOG_DIR / f"D2R_Launch_{datetime.datetime.now().strftime('%Y%m%d')}.log"
        try:
            with log_path.open("a", encoding="utf-8") as file:
                file.write(line + os.linesep)
        except OSError:
            pass

        if ui:
            self.ui.append_log(line)


# Paths / validation
def resolve_path(path_value):
    value = str(path_value or "").strip().strip('"').strip("'")
    if not value:
        return ""
    path = Path(value)
    if path.is_absolute():
        return str(path)
    return str(APP_DIR / path)


def parse_int(value, fallback):
    try:
        return int(str(value).strip())
    except ValueError:
        return fallback


# Handle management
def parse_handle_lines(lines):
    entries = []
    for line in lines:
        clean = line.strip()
        if not clean or "D2R.exe" not in clean:
            continue

        match = re.search(r"^D2R\.exe\s+pid:\s*(\d+)\s+type:\s+\w+\s+([0-9A-Fa-f]+):", clean)
        if match:
            entries.append((match.group(1), match.group(2)))
            continue

        parts = [part for part in clean.split() if part]
        if len(parts) >= 6 and parts[0] == "D2R.exe" and parts[1] == "pid:" and parts[3] == "type:":
            pid = parts[2]
            handle_id = parts[5].rstrip(":")
            if pid.isdigit() and re.match(r"^[0-9A-Fa-f]+$", handle_id):
                entries.append((pid, handle_id))
    return entries


def close_d2r_handles(handle_path, temp_file_path, logger):
    if not is_windows():
        return False, "Close Handles is only available on Windows."
    if not handle_path or not Path(handle_path).exists():
        return False, f"handle64.exe not found: {handle_path}"

    try:
        result = subprocess.run(
            [handle_path, "-accepteula", "-a", "Check For Other Instances", "-nobanner"],
            capture_output=True,
            text=True,
            check=False,
        )
        output = (result.stdout or "") + os.linesep + (result.stderr or "")
        if temp_file_path:
            temp_path = Path(temp_file_path)
            temp_path.parent.mkdir(parents=True, exist_ok=True)
            temp_path.write_text(output, encoding="utf-8")

        lines = output.splitlines()
        entries = parse_handle_lines(lines)
        logger.write(f"handle64 scan found {len(entries)} matching handle(s).")

        if not entries:
            return True, "No matching D2R handles found."

        closed = 0
        errors = []
        for pid, handle_id in entries:
            proc = subprocess.run(
                [handle_path, "-accepteula", "-p", pid, "-c", handle_id, "-y"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                closed += 1
                logger.write(f"Closed handle {handle_id} for PID {pid}.")
            else:
                error = (proc.stderr or proc.stdout or "").strip()
                errors.append(error)
                logger.write(f"Failed to close handle {handle_id} for PID {pid}: {error}", level="ERROR")

        if closed:
            return True, f"Closed {closed} handle(s)."
        return False, "Failed to close handles: " + "; ".join(errors)
    except Exception as exc:
        logger.write(f"Handle close error: {exc}", level="ERROR")
        return False, f"Handle close error: {exc}"


# Window management
def get_d2r_window_handles():
    if not is_windows():
        return []

    user32 = ctypes.windll.user32
    handles = []

    def enum_proc(hwnd, _lparam):
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                title = buffer.value
                if "Diablo" in title or title.startswith("D2R:"):
                    handles.append(hwnd)
        return True

    enum_windows_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    user32.EnumWindows(enum_windows_proc(enum_proc), 0)
    return handles


def set_window_title(hwnd, title):
    if not is_windows():
        return False
    return ctypes.windll.user32.SetWindowTextW(hwnd, title) != 0


def set_new_d2r_window_title(old_handles, title, logger, max_retries=10, retry_delay=1):
    if not is_windows():
        return False, "Window title update is only available on Windows."

    for attempt in range(1, max_retries + 1):
        current = get_d2r_window_handles()
        for hwnd in current:
            if hwnd not in old_handles:
                if set_window_title(hwnd, title):
                    logger.write(f"Window title updated to '{title}'.")
                    return True, f"Window title updated to '{title}'."
        if attempt < max_retries:
            time.sleep(retry_delay)

    logger.write("Failed to find new D2R window to rename.", level="WARNING")
    return False, "Failed to find new D2R window to rename."


# Launch logic
def build_launch_args(account, global_data):
    args = [
        "-username",
        account.get("Username", ""),
        "-password",
        account.get("Password", ""),
    ]

    server = (account.get("Server") or global_data.get("DefaultServer") or "cn").lower()
    if server in SERVER_ADDRESSES:
        args.extend(["-address", SERVER_ADDRESSES[server]])

    if account.get("WindowMode") == "Windowed":
        args.append("-w")

    mod_value = account.get("ModValue", "").strip()
    if mod_value:
        args.extend(["-mod", mod_value])

        mode_txt = account.get("ModeTxt", "").strip()
        if mode_txt:
            args.extend(shlex.split(mode_txt))

    return args


class D2RLauncherController:
    def __init__(self, root):
        self.ui = D2RLauncherUI(root)
        self.logger = RuntimeLogger(self.ui)
        self.ui.on_launch_all = self.launch_all
        self.ui.on_close_handles = self.close_handles
        self.ui.on_close_all_instances = self.close_all_instances
        self.ui.on_launch_account = self.launch_account
        self.ui.on_launch_group = self.launch_group
        self.logger.cleanup_old_logs()
        self.ui.set_status("Launcher backend connected.")
        self.logger.write("Python launcher UI initialized.")

    def global_data(self):
        return self.ui.get_global_data()

    def resolved_paths(self):
        global_data = self.global_data()
        return {
            "d2r": resolve_path(global_data.get("D2RGamePath", "")),
            "handle": resolve_path(global_data.get("HandleExePath", "")),
            "temp": resolve_path(global_data.get("TempFilePath", "")),
        }

    def ensure_windows_runtime(self):
        if not is_windows():
            message = "Launch functions are only available on Windows."
            self.ui.set_status(message, color="red")
            messagebox.showwarning("Unsupported OS", message)
            return False
        if not is_admin():
            message = "Administrator permission is required to launch or close handles."
            self.ui.set_status(message, color="red")
            messagebox.showwarning("Permission Required", message)
            return False
        return True

    def close_handles(self):
        if not self.ensure_windows_runtime():
            return False
        paths = self.resolved_paths()
        success, message = close_d2r_handles(paths["handle"], paths["temp"], self.logger)
        self.ui.set_status(message, color="green" if success else "red")
        if not success:
            messagebox.showwarning("Close Handles", message)
        return success

    def close_all_instances(self):
        if not self.ensure_windows_runtime():
            return False

        confirmed = messagebox.askyesno(
            "Close All Instances",
            "Are you sure you want to close all D2R instances?",
        )
        if not confirmed:
            return False

        try:
            result = subprocess.run(
                ["taskkill", "/IM", "D2R.exe", "/F"],
                capture_output=True,
                text=True,
                check=False,
            )
            output = ((result.stdout or "") + os.linesep + (result.stderr or "")).strip()
            self.logger.write(f"taskkill D2R.exe result code {result.returncode}: {output}")

            if result.returncode == 0:
                message = "Closed all D2R instances."
                self.ui.set_status(message)
                messagebox.showinfo("Close All Instances", message)
                return True

            if "not found" in output.lower() or "not running" in output.lower() or "no tasks" in output.lower():
                message = "No running D2R instances found."
                self.ui.set_status(message)
                messagebox.showinfo("Close All Instances", message)
                return True

            message = output or "Failed to close D2R instances."
            self.ui.set_status(message, color="red")
            messagebox.showwarning("Close All Instances", message)
            return False
        except Exception as exc:
            message = f"Failed to close D2R instances: {exc}"
            self.logger.write(message, level="ERROR")
            self.ui.set_status(message, color="red")
            messagebox.showerror("Close All Instances", message)
            return False

    def validate_launch_inputs(self, account):
        paths = self.resolved_paths()
        if not paths["d2r"] or not Path(paths["d2r"]).exists():
            return False, f"D2R.exe not found: {paths['d2r']}"
        if not paths["handle"] or not Path(paths["handle"]).exists():
            return False, f"handle64.exe not found: {paths['handle']}"
        if not account.get("Username"):
            return False, f"Account '{account.get('DisplayName') or '(unnamed)'}' is missing Username."
        if not account.get("Password"):
            return False, f"Account '{account.get('DisplayName') or account.get('Username')}' is missing Password."
        return True, ""

    def launch_account(self, row_index):
        accounts = self.ui.get_accounts_data()
        if row_index < 0 or row_index >= len(accounts):
            return
        self.launch_account_data(accounts[row_index], row_index + 1)

    def launch_all(self):
        accounts = self.ui.get_accounts_data()
        if not accounts:
            messagebox.showwarning("No Accounts", "Please add at least one account before launching.")
            return

        for index, account in enumerate(accounts, start=1):
            if not account.get("Username") or not account.get("Password"):
                message = f"Skipping account {account.get('DisplayName') or index}: missing username or password."
                self.logger.write(message, level="WARNING")
                self.ui.set_status(message, color="red")
                continue
            if not self.launch_account_data(account, index, show_success=False):
                return
        messagebox.showinfo("Launch Complete", "Launch All finished.")

    def launch_group(self, group_index):
        groups = self.ui.get_groups_data()
        if group_index < 0 or group_index >= len(groups):
            return

        group = groups[group_index]
        selected_names = [item.strip() for item in group.get("Accounts", "").split(",") if item.strip()]
        if not selected_names:
            messagebox.showwarning("Missing Accounts", "Please select accounts for this group.")
            return

        accounts = self.ui.get_accounts_data()
        account_by_name = {account.get("DisplayName"): (idx, account) for idx, account in enumerate(accounts, start=1)}

        for name in selected_names:
            if name not in account_by_name:
                message = f"Group '{group.get('DisplayName')}' references missing account '{name}'."
                self.logger.write(message, level="WARNING")
                self.ui.set_status(message, color="red")
                continue
            account_number, account = account_by_name[name]
            if not self.launch_account_data(account, account_number, show_success=False):
                return

        messagebox.showinfo("Group Launched", f"Group '{group.get('DisplayName')}' finished.")

    def launch_account_data(self, account, account_number, show_success=True):
        if not self.ensure_windows_runtime():
            return False

        valid, message = self.validate_launch_inputs(account)
        if not valid:
            self.logger.write(message, level="ERROR")
            self.ui.set_status(message, color="red")
            messagebox.showerror("Launch Failed", message)
            return False

        display_name = account.get("DisplayName") or account.get("Username") or str(account_number)
        paths = self.resolved_paths()
        global_data = self.global_data()
        delay = parse_int(global_data.get("WindowInitDelay", "3"), 3)

        self.ui.set_status(f"Launching {display_name}...")
        self.logger.write(f"Launching {display_name}.")

        close_success, close_message = close_d2r_handles(paths["handle"], paths["temp"], self.logger)
        if not close_success:
            self.logger.write(close_message, level="WARNING")

        old_handles = get_d2r_window_handles()
        args = build_launch_args(account, global_data)

        try:
            subprocess.Popen([paths["d2r"]] + args, shell=False)
        except Exception as exc:
            message = f"Failed to launch D2R: {exc}"
            self.logger.write(message, level="ERROR")
            self.ui.set_status(message, color="red")
            messagebox.showerror("Launch Failed", message)
            return False

        if delay > 0:
            time.sleep(delay)

        title = f"D2R: {account_number} - {display_name}"
        title_ok, title_message = set_new_d2r_window_title(old_handles, title, self.logger)
        if not title_ok:
            self.ui.set_status(title_message, color="red")
            messagebox.showwarning("Window Title", title_message)
            return True

        message = f"Launched {display_name}."
        self.ui.set_status(message)
        self.logger.write(message)
        if show_success:
            messagebox.showinfo("Launched", message)
        return True


def main():
    if is_windows() and not is_admin():
        if elevate():
            sys.exit(0)

    root = tk.Tk()
    D2RLauncherController(root)
    root.mainloop()


if __name__ == "__main__":
    main()
