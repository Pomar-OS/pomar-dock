[🇧🇷 Português](README.md) · 🇺🇸 English

# Pomar Dock

The Pomar Dock: a plank-reloaded fork with magnification, the Mac right-click menu, recent apps, badges and the launch bounce.

Part of **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, which brings the Mac way of working to any computer running Ubuntu 24.04, especially old Macs. Development happens in `pomar-os`; this repository is a copy synced on every release, for anyone who wants to study or reuse just this program. The interface is in Brazilian Portuguese (in Pomar OS this app is called **Dock**).

![Dock](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/area-de-trabalho-escuro.webp)

## What it does

- A plank-reloaded fork (pinned version, checked by SHA-256) with the Pomar patches, built during the install; Ubuntu's plank is kept as a fallback
- A Mac-style menu: the app's windows, Options (Keep in Dock, Open at Login, Show in Files, Assign To), Show All Windows, Hide and Quit (⌥ turns it into Force Quit)
- Suggested and recent apps: up to three apps that are not in the Dock, after a separator, as on macOS
- Red badge and progress bar on the icon (Mail, Store, Files, and any app using LauncherEntry)
- The icon bounces until the app opens and when the app needs attention; a "poof" when an item is removed
- Size, magnification, position, minimize effect, minimize into the app icon, auto-hide, animation, indicators and recent apps in Settings ▸ Desktop & Dock

## Use

The easiest way is to install the whole of Pomar OS: see the [install guide](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALL.en.md).

To study or run just this program on Ubuntu 24.04 with KDE Plasma 5, the code is in `src/` (with `src/comum/`, the library shared by the apps). Dependencies for each app are listed in step `75-macos.sh` of pomar-os.

The names shown on screen come from the brand package (`src/comum/marca.py`).

## Tests

The `teste_*.py` files run headless (`QT_QPA_PLATFORM=offscreen`) with fake data and services.

## License and authors

GPL-3.0. Created by **Alan Grossi** and **Claude** (Anthropic), 2026.

