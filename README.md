# Universal Steam Companion Launcher

A lightweight, customizable desktop GUI launcher built in Python (`tkinter`) designed to sit between Steam and your game. Originally built to manage overlays and deck trackers for **Magic: The Gathering Arena**, it is completely game-agnostic and can be configured to manage any combination of 3rd-party tools, companion apps, shortcuts, and web dashboards for **any game**.

---

## ✨ Features

* **Steam `%command%` Integration:** Automatically detects and launches the game passed by Steam—no need to hardcode game paths unless you want to.
* **Persistent Checkboxes:** Remembers which tools you want to auto-launch with your game via a local `prefs.json` file.
* **Quick-Launch Buttons:** Keep the launcher open while playing so you can fire up optional tools or dashboards on demand.
* **Chained & Hidden Dependencies:** Link background helpers or companion apps to a single checkbox or button using `[hidden]` and `[with: ...]`.
* **Duplicate Instance Protection:** Silently checks if a tool is already running before launching it to prevent multi-instance error popups.
* **Broad Target Support:** Launches `.exe` files, `.lnk` / `.url` Windows shortcuts, web URLs (`http://` / `https://`), and executables with command-line flags (such as Overwolf apps).
* **Zero Recompilation Required:** Everything is controlled via an external `tools.txt` file sitting next to the `.exe`.
* **Auto-Close Companion Tools (`[close]`):** Automatically terminates tagged `.exe` helpers, `.lnk` targets, and Overwolf apps when you close the launcher.
* **Quick Config Access (`⚙`):** Click the gear icon in the top-right corner of the launcher at any time to open `tools.txt` in your default text editor.

---

## 🚀 Quick Start (Using the Pre-Built `.exe`)

### 1. Download & Initialize
1. Download the latest `Launcher.exe` from the **[Releases](../../releases)** page.
2. Place `Launcher.exe` into its own dedicated folder (e.g., `C:\Launchers\MTGA\Launcher.exe`).
   * *Tip: Because `tools.txt` and `prefs.json` are created in the same folder as the `.exe`, you can copy `Launcher.exe` into separate folders to maintain completely independent setups for different games.*
3. Double-click `Launcher.exe` once. On its first run, it will generate a default `tools.txt` file and automatically open it in your default text editor.

### 2. Configure `tools.txt`
Edit the generated `tools.txt` with the names and paths of the 3rd-party tools you want to manage (see the Configuration Guide below), then save and close the file. You can also reopen `tools.txt` anytime by clicking the **⚙** icon in the top-right corner of the launcher.

### 3. Hook Into Steam
1. Open **Steam** and go to your **Library**.
2. Right-click your game and select **Properties...**
3. Under the **General** tab, find the **Launch Options** text box.
4. Enter the full path to your `Launcher.exe` in quotes, followed by `%command%`:
   ```text
   "C:\Launchers\MTGA\Launcher.exe" %command%
   ```
5. Close the Properties window. The next time you click **Play** in Steam, your custom launcher will open instead!

*(Note: Because the launcher stays open so you can use your quick-launch buttons mid-session, Steam will show your status as "In-Game" until you close both the game and the launcher window.)*

---

## ⚙️ Configuration Guide (`tools.txt`)

Every line in `tools.txt` follows a simple `Key = Value` format. Lines starting with `#` are ignored as comments.

### Special Settings
* **`Title = Your Game Name`** *(Optional)*: Sets the window title and main launch button text. If omitted, the launcher automatically uses the filename of the game's `.exe`.
* **`Main Program = C:\Path\To\Game.exe`**: Fallback path used if you launch `Launcher.exe` directly outside of Steam.
  * Add **`[force]`** (`Main Program [force] = ...`) to ignore Steam's `%command%` and always launch the path specified in `tools.txt` (useful for games that route through external third-party launchers).

### Tool Tags
Add tags inside brackets `[ ]` after the tool's name to control how it behaves:

| Tag | Behavior |
| :--- | :--- |
| *(no tag)* | **Checkbox only.** Launches automatically when you click the main **Launch Game** button (if checked). Remembers its checked/unchecked state across sessions. |
| **`[button]`** | **Button only.** Creates a standalone quick-launch button that opens the tool on click. |
| **`[both]`** | **Checkbox + Button.** Appears in both sections so you can auto-launch it with the game *or* open it manually later. |
| **`[hidden]`** | **Hidden dependency.** Does not appear in the UI and will not auto-launch on its own; only runs when triggered by another tool's `[with: ...]` tag. |
| **`[with: A, B]`** | **Chained launch.** Automatically launches tools `A` and `B` (defined elsewhere in `tools.txt`) right before launching this tool. Works on both checkboxes and buttons. |
| **`[close]`** | **Auto-close on exit.** Automatically terminates the `.exe` (including resolved `.lnk` targets and Overwolf apps) when you close the launcher window. Web URLs are safely ignored. |

### Supported Path Types
* **Standard Executables:** `C:\Path\To\App.exe`
* **Windows Shortcuts:** `C:\Path\To\Shortcut.lnk` (or `.url`)
* **Web Dashboards / URLs:** `https://17lands.com` or `http://localhost:3000`
* **Executables with Arguments:** `"C:\Program Files (x86)\Overwolf\OverwolfLauncher.exe" -launchapp <APP_ID> -from-startmenu`

### Example `tools.txt` (General Setup)

```text
Title = Path of Exile
Main Program = C:\Program Files (x86)\Steam\steamapps\common\Path of Exile\PathOfExileSteam.exe

# Checkbox (auto-launches with the game if checked)
Awakened PoE Trade = C:\Users\You\AppData\Local\Programs\Awakened PoE Trade\Awakened PoE Trade.exe

# Hidden background helper + Button that launches both together
Trade Macro Helper [hidden] = C:\Tools\Helper.exe
PoE Overlay [button] [close] [with: Trade Macro Helper] = C:\Tools\Overlay.lnk

# Both checkbox and quick-launch button
Path of Building [both] = C:\Program Files\Path of Building Community\Path of Building.exe

# Browser-based companion tool
PoE Ninja [button] = https://poe.ninja
```

---

## 🛠️ Building From Source

If you want to modify the Python script or compile the `.exe` yourself:

1. Clone the repository:
   ```bash
   git clone https://github.com/deeredman1991/Game-Launcher
   cd Game-Launcher
   ```
2. *(Optional)* Create and activate a virtual environment (e.g., Conda or `venv`):
   ```bash
   conda create --prefix ./env python=3.11
   conda activate ./env
   ```
3. Install `pyinstaller` (or `auto-py-to-exe`):
   ```bash
   pip install pyinstaller
   ```
4. Run the included `build.bat` script (or compile manually via PyInstaller):
   ```bash
   pyinstaller --noconfirm --onefile --windowed --icon="launcher.ico" --add-data="launcher.ico;." --name="Launcher" "launcher.py"
   ```
   Your compiled executable will appear in the `dist/` folder.

---

## ⚠️ Antivirus False Positives

Because `Launcher.exe` is compiled with PyInstaller into a single standalone binary, Windows Defender or third-party antivirus tools may occasionally flag it as a false positive. If this happens, either add an exclusion for your launcher folder in Windows Security or build the `.exe` yourself from `launcher.py` using the steps above.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
