# 🖥️ Windows Profile Switcher

A lightweight system tray app that instantly toggles your Windows PC between **Work Mode** and **Personal Mode** — changing your wallpaper, taskbar pins, running apps, and default browser with a single click.

![Python](https://img.shields.io/badge/python-3.10+-blue?logo=python&logoColor=white)
![Windows](https://img.shields.io/badge/platform-Windows%2010%2F11-0078D6?logo=windows&logoColor=white)
![License](https://img.shields.io/badge/license-MIT-green)

---

## ✨ What It Does

| | 💼 Work Mode | 🌅 Personal Mode |
|---|---|---|
| **Wallpaper** | Professional (10 options) | Fun & vibrant (10 options) |
| **Outlook & Teams** | Pinned to taskbar & launched | Closed & unpinned |
| **Default Browser** | Microsoft Edge | Brave |
| **Tray Icon** | Blue briefcase | Orange sun |
| **Toast Notification** | "Switched to Work Mode" | "Switched to Personal Mode" |

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run

```bash
python profile_switcher.py
```

A system tray icon appears in your taskbar notification area. **Right-click** it to switch modes or access settings.

---

## 📁 Project Structure

```
WindowsProfiles/
├── profile_switcher.py      # Main app
├── requirements.txt         # Python dependencies
├── set_browser.ps1          # Browser switching helper script
├── SFTA.ps1                 # File type association utility (MIT, DanysysTeam)
├── settings.json            # Auto-created on first settings change
├── wallpapers/
│   ├── work/                # 10 professional wallpapers (1920px)
│   │   ├── 01_mountain_peaks.jpg
│   │   ├── 02_calm_ocean.jpg
│   │   ├── 03_minimal_desk.jpg
│   │   └── ... (10 total)
│   └── personal/            # 10 fun/vibrant wallpapers (1920px)
│       ├── 01_northern_lights.jpg
│       ├── 02_tropical_beach.jpg
│       ├── 03_colorful_nebula.jpg
│       └── ... (10 total)
└── README.md
```

---

## ⚙️ Settings Menu

Right-click the tray icon → **Settings** to configure:

### Outlook Version
Choose which Outlook to use in Work Mode:
- **Outlook Classic** (Office desktop app)
- **Outlook (New App)** (Windows Store app)

Only the selected version is pinned/launched. The other stays untouched.

### Wallpaper Selection
Pick your favorite wallpaper for each mode from the built-in collection:

**Work wallpapers:** Mountain Peaks · Calm Ocean · Minimal Desk · Blue Gradient · Dark Mountains · Foggy Forest · City Skyline · Abstract Blue · Lake Reflection · Dark Geometric

**Personal wallpapers:** Northern Lights · Tropical Beach · Colorful Nebula · Sunset Palms · Autumn Forest · Cherry Blossoms · Galaxy Stars · Coral Reef · Hot Air Balloons · Lavender Fields

> 💡 **Add your own:** Drop any `.jpg` or `.png` file into `wallpapers/work/` or `wallpapers/personal/` and it will automatically appear in the settings menu.

---

## 🌐 Browser Switching

When you switch modes, the app changes your default browser:
- **Work Mode** → Microsoft Edge
- **Personal Mode** → Brave

File type associations (`.htm`, `.html`) are changed automatically. For URL protocols (`http://`, `https://`), Windows Settings opens briefly for a one-click confirmation (Windows 11 kernel protection requires this).

---

## 🔔 Toast Notifications

Each mode switch triggers a Windows toast notification so you always know which context you're in — helpful if you trigger the switch accidentally or from a distance.

---

## 🛠️ Requirements

- **OS:** Windows 10 or 11
- **Python:** 3.10+
- **Apps:** Microsoft Teams, Outlook (Classic or New), Microsoft Edge, Brave Browser

### Python packages
- `pystray` — system tray icon
- `Pillow` — icon generation & wallpaper scanning
- `pywin32` — Windows API (window management, shortcuts, shell)

---

## 📝 How It Works Under the Hood

1. **Taskbar pins** — Creates/removes `.lnk` shortcut files in the Windows taskbar pin folder (`%APPDATA%\Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\`)
2. **App launching** — Starts apps via `subprocess.Popen` with detached process flags
3. **App closing** — Sends `WM_CLOSE` messages to matching windows via `win32gui`
4. **Wallpaper** — Uses `SystemParametersInfoW` (ctypes) to set the desktop wallpaper
5. **Browser** — Uses [PS-SFTA](https://github.com/DanysysTeam/PS-SFTA) (MIT license) for file type associations
6. **Notifications** — Uses pystray's built-in `notify()` for native Windows toasts

---

## 🤝 Credits

- **[PS-SFTA](https://github.com/DanysysTeam/PS-SFTA)** by Danyfirex & Dany3j — file type association utility (MIT License)
- **[Unsplash](https://unsplash.com)** — wallpaper images (free to use)
- **[pystray](https://github.com/moses-palmer/pystray)** — system tray library

---

## 📄 License

MIT

