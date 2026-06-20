"""
Windows Profile Switcher — Work/Personal Mode toggle via system tray.

Work Mode:  Pins Outlook & Teams to taskbar, launches them, sets professional wallpaper.
Personal Mode: Unpins Outlook & Teams from taskbar, closes them, sets fun wallpaper.
"""

import ctypes
import json
import os
import subprocess
import sys
import threading
import time

from PIL import Image, ImageDraw, ImageFont
import pystray
import win32com.client
import win32con
import win32gui

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
WALLPAPERS_DIR = os.path.join(SCRIPT_DIR, "wallpapers")
SETTINGS_FILE = os.path.join(SCRIPT_DIR, "settings.json")

# Wallpaper catalogs — scanned from subfolders
WORK_WALLPAPERS_DIR = os.path.join(WALLPAPERS_DIR, "work")
PERSONAL_WALLPAPERS_DIR = os.path.join(WALLPAPERS_DIR, "personal")


def _scan_wallpapers(directory: str) -> list[dict]:
    """Scan a directory for .jpg/.png wallpapers and return list of {name, path}."""
    wallpapers = []
    if not os.path.isdir(directory):
        return wallpapers
    for f in sorted(os.listdir(directory)):
        if f.lower().endswith((".jpg", ".jpeg", ".png")):
            label = os.path.splitext(f)[0].lstrip("0123456789_").replace("_", " ").title()
            wallpapers.append({"name": f, "label": label, "path": os.path.join(directory, f)})
    return wallpapers

TASKBAR_PIN_DIR = os.path.join(
    os.environ["APPDATA"],
    "Microsoft", "Internet Explorer", "Quick Launch", "User Pinned", "TaskBar",
)

# All known apps — keyed by id for settings reference
ALL_APPS = {
    "outlook_classic": {
        "label": "Outlook Classic",
        "lnk": "Outlook (classic).lnk",
        "exe": r"C:\Program Files\Microsoft Office\root\Office16\OUTLOOK.EXE",
        "keyword": "outlook",
    },
    "outlook_new": {
        "label": "Outlook (New App)",
        "lnk": "Outlook.lnk",
        "exe": os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "WindowsApps", "olk.exe"),
        "keyword": "outlook",
    },
    "teams": {
        "label": "Microsoft Teams",
        "lnk": "Microsoft Teams.lnk",
        "exe": os.path.join(os.environ["LOCALAPPDATA"], "Microsoft", "WindowsApps", "ms-teams.exe"),
        "keyword": "teams",
    },
}

SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02

DEFAULT_SETTINGS = {
    "outlook_version": "outlook_new",
    "work_wallpaper": None,      # filename in wallpapers/work/; None = first available
    "personal_wallpaper": None,  # filename in wallpapers/personal/; None = first available
}


def _create_shortcut(lnk_path: str, target_exe: str):
    """Create a .lnk shortcut file using Windows Script Host."""
    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortCut(lnk_path)
    shortcut.TargetPath = target_exe
    shortcut.WorkingDirectory = os.path.dirname(target_exe)
    shortcut.save()


def _refresh_taskbar():
    """Notify the shell that the taskbar pin folder changed."""
    SHCNE_ASSOCCHANGED = 0x08000000
    SHCNF_IDLIST = 0x0000
    ctypes.windll.shell32.SHChangeNotify(SHCNE_ASSOCCHANGED, SHCNF_IDLIST, None, None)


class ProfileSwitcher:
    def __init__(self):
        self.current_mode = "work"
        self.icon = None
        self.settings = self._load_settings()

    # ── Settings persistence ─────────────────────────────────────

    @staticmethod
    def _load_settings() -> dict:
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r") as f:
                    return {**DEFAULT_SETTINGS, **json.load(f)}
            except Exception:
                pass
        return dict(DEFAULT_SETTINGS)

    def _save_settings(self):
        with open(SETTINGS_FILE, "w") as f:
            json.dump(self.settings, f, indent=2)

    def _get_active_apps(self) -> list[dict]:
        """Return the list of app configs that should be managed based on settings."""
        outlook_choice = self.settings.get("outlook_version", "outlook_new")
        return [ALL_APPS[outlook_choice], ALL_APPS["teams"]]

    def _get_all_outlook_apps(self) -> list[dict]:
        """Return both Outlook variants (for cleanup when switching preference)."""
        return [ALL_APPS["outlook_classic"], ALL_APPS["outlook_new"]]

    # ── Wallpaper ────────────────────────────────────────────────

    @staticmethod
    def set_wallpaper(path: str):
        abs_path = os.path.abspath(path)
        ctypes.windll.user32.SystemParametersInfoW(
            SPI_SETDESKWALLPAPER, 0, abs_path,
            SPIF_UPDATEINIFILE | SPIF_SENDCHANGE,
        )

    def _get_wallpaper_path(self, mode: str) -> str:
        """Get the selected wallpaper path for the given mode."""
        if mode == "work":
            catalog = _scan_wallpapers(WORK_WALLPAPERS_DIR)
            chosen = self.settings.get("work_wallpaper")
        else:
            catalog = _scan_wallpapers(PERSONAL_WALLPAPERS_DIR)
            chosen = self.settings.get("personal_wallpaper")

        if catalog:
            for wp in catalog:
                if wp["name"] == chosen:
                    return wp["path"]
            return catalog[0]["path"]  # default to first
        # Fallback to legacy single-file wallpapers
        legacy = os.path.join(WALLPAPERS_DIR, f"{mode}.jpg")
        if os.path.exists(legacy):
            return legacy
        return ""

    # ── Taskbar pin / unpin ──────────────────────────────────────

    def pin_apps(self):
        """Create shortcut .lnk files in the taskbar pin folder."""
        for app in self._get_active_apps():
            lnk_path = os.path.join(TASKBAR_PIN_DIR, app["lnk"])
            if not os.path.exists(lnk_path):
                _create_shortcut(lnk_path, app["exe"])
        _refresh_taskbar()

    def unpin_apps(self):
        """Remove shortcut .lnk files from the taskbar pin folder for all Outlook variants + Teams."""
        for app_id in ALL_APPS:
            lnk_path = os.path.join(TASKBAR_PIN_DIR, ALL_APPS[app_id]["lnk"])
            if os.path.exists(lnk_path):
                os.remove(lnk_path)
        _refresh_taskbar()

    # ── Launch / close apps ──────────────────────────────────────

    def launch_apps(self):
        """Start active apps if they are not already running."""
        for app in self._get_active_apps():
            if os.path.exists(app["exe"]):
                subprocess.Popen(
                    [app["exe"]],
                    creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                )

    @staticmethod
    def close_apps():
        """Gracefully close Outlook and Teams by sending WM_CLOSE."""
        keywords = ["outlook", "teams"]

        def enum_cb(hwnd, hwnds):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title and any(kw in title.lower() for kw in keywords):
                    hwnds.append(hwnd)

        hwnds = []
        win32gui.EnumWindows(enum_cb, hwnds)
        for hwnd in hwnds:
            try:
                win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            except Exception:
                pass

    # ── Settings menu actions ────────────────────────────────────

    def _set_outlook_classic(self, icon=None, item=None):
        self.settings["outlook_version"] = "outlook_classic"
        self._save_settings()

    def _set_outlook_new(self, icon=None, item=None):
        self.settings["outlook_version"] = "outlook_new"
        self._save_settings()

    def _make_wallpaper_setter(self, mode: str, filename: str):
        """Create a callback that sets wallpaper preference and applies it immediately."""
        def setter(icon=None, item=None):
            self.settings[f"{mode}_wallpaper"] = filename
            self._save_settings()
            if self.current_mode == mode:
                self.set_wallpaper(self._get_wallpaper_path(mode))
        return setter

    def _make_wallpaper_checker(self, mode: str, filename: str):
        """Create a callback that checks if this wallpaper is currently selected."""
        def checker(item):
            return self.settings.get(f"{mode}_wallpaper") == filename
        return checker

    # ── Browser switching ────────────────────────────────────────

    def set_default_browser(self, browser: str):
        """Switch default browser using set_browser.ps1 (brave or edge)."""
        script = os.path.join(SCRIPT_DIR, "set_browser.ps1")
        subprocess.Popen(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script, browser],
            creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
        )

    # ── Mode switching ───────────────────────────────────────────

    def _show_toast(self, title: str, message: str):
        """Show a Windows toast notification."""
        if self.icon:
            self.icon.notify(message, title)

    def switch_to_work(self, icon=None, item=None):
        self.current_mode = "work"
        self.pin_apps()
        self.launch_apps()
        self.set_default_browser("edge")
        wp = self._get_wallpaper_path("work")
        if wp:
            self.set_wallpaper(wp)
        self._update_icon()
        self._show_toast("Work Mode", "Switched to Work Mode — Outlook, Teams, and Edge are ready.")

    def switch_to_personal(self, icon=None, item=None):
        self.current_mode = "personal"
        self.close_apps()
        self.unpin_apps()
        self.set_default_browser("brave")
        wp = self._get_wallpaper_path("personal")
        if wp:
            self.set_wallpaper(wp)
        self._update_icon()
        self._show_toast("Personal Mode", "Switched to Personal Mode — work apps closed, Brave is default.")

    # ── Tray icon (vivid design) ─────────────────────────────────

    @staticmethod
    def _make_icon_image(mode: str) -> Image.Image:
        """Create a vivid, distinctive icon for each mode."""
        size = 64
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        if mode == "work":
            # Blue gradient circle with a white briefcase silhouette
            for y in range(size):
                t = y / size
                r = int(30 * (1 - t) + 20 * t)
                g = int(80 * (1 - t) + 50 * t)
                b = int(200 * (1 - t) + 160 * t)
                for x in range(size):
                    dx, dy = x - size // 2, y - size // 2
                    if dx * dx + dy * dy <= (size // 2 - 2) ** 2:
                        img.putpixel((x, y), (r, g, b, 255))
            # Briefcase shape
            w_color = (255, 255, 255, 230)
            draw.rectangle([18, 26, 46, 44], fill=w_color)          # body
            draw.rectangle([26, 20, 38, 28], outline=w_color, width=2)  # handle
        else:
            # Sunset gradient circle with a sun/star
            for y in range(size):
                t = y / size
                r = int(255 * (1 - t) + 180 * t)
                g = int(140 * (1 - t) + 50 * t)
                b = int(50 * (1 - t) + 140 * t)
                for x in range(size):
                    dx, dy = x - size // 2, y - size // 2
                    if dx * dx + dy * dy <= (size // 2 - 2) ** 2:
                        img.putpixel((x, y), (r, g, b, 255))
            # Sun shape
            sun_color = (255, 240, 100, 240)
            cx, cy = 32, 28
            draw.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=sun_color)
            # Rays
            import math
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                x1 = cx + int(11 * math.cos(rad))
                y1 = cy + int(11 * math.sin(rad))
                x2 = cx + int(15 * math.cos(rad))
                y2 = cy + int(15 * math.sin(rad))
                draw.line([(x1, y1), (x2, y2)], fill=sun_color, width=2)

        return img

    def _update_icon(self):
        if self.icon is None:
            return
        self.icon.icon = self._make_icon_image(self.current_mode)
        self.icon.title = f"Profile: {self.current_mode.title()}"

    def _build_wallpaper_submenu(self, mode: str):
        """Build a submenu with radio items for wallpaper selection."""
        directory = WORK_WALLPAPERS_DIR if mode == "work" else PERSONAL_WALLPAPERS_DIR
        catalog = _scan_wallpapers(directory)
        items = []
        for wp in catalog:
            items.append(pystray.MenuItem(
                wp["label"],
                self._make_wallpaper_setter(mode, wp["name"]),
                checked=self._make_wallpaper_checker(mode, wp["name"]),
                radio=True,
            ))
        if not items:
            items.append(pystray.MenuItem("(no wallpapers found)", None, enabled=False))
        return pystray.Menu(*items)

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                "Switch to Work Mode",
                self.switch_to_work,
                enabled=lambda item: self.current_mode != "work",
            ),
            pystray.MenuItem(
                "Switch to Personal Mode",
                self.switch_to_personal,
                enabled=lambda item: self.current_mode != "personal",
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Settings",
                pystray.Menu(
                    pystray.MenuItem(
                        "Outlook version",
                        pystray.Menu(
                            pystray.MenuItem(
                                "Outlook Classic",
                                self._set_outlook_classic,
                                checked=lambda item: self.settings["outlook_version"] == "outlook_classic",
                                radio=True,
                            ),
                            pystray.MenuItem(
                                "Outlook (New App)",
                                self._set_outlook_new,
                                checked=lambda item: self.settings["outlook_version"] == "outlook_new",
                                radio=True,
                            ),
                        ),
                    ),
                    pystray.MenuItem(
                        "Work Wallpaper",
                        self._build_wallpaper_submenu("work"),
                    ),
                    pystray.MenuItem(
                        "Personal Wallpaper",
                        self._build_wallpaper_submenu("personal"),
                    ),
                ),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Quit", self._quit),
        )

    def _quit(self, icon, item):
        icon.stop()

    def run(self):
        self.icon = pystray.Icon(
            name="ProfileSwitcher",
            icon=self._make_icon_image("work"),
            title="Profile: Work",
            menu=self._build_menu(),
        )
        self.icon.run()


if __name__ == "__main__":
    switcher = ProfileSwitcher()
    switcher.run()

