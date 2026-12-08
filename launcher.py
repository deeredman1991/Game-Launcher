import json
import os
import re
import shlex
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
import webbrowser

# 1. Initialize and hide root window first to prevent ghost popups
root = tk.Tk()
root.withdraw()


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def get_resource_path(filename):
    base_path = getattr(
        sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))
    )
    return os.path.join(base_path, filename)


APP_DIR = get_app_dir()
CONFIG_PATH = os.path.join(APP_DIR, "tools.txt")
PREFS_PATH = os.path.join(APP_DIR, "prefs.json")

# Capture %command% and any extra launch arguments passed by Steam
CLI_ARGS = sys.argv[1:]

# Track executable names flagged with [close] that have been launched
IMAGES_TO_CLOSE = set()


def load_prefs():
    if os.path.exists(PREFS_PATH):
        try:
            with open(PREFS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_prefs():
    state = {name: var.get() for name, var in check_vars.items()}
    try:
        with open(PREFS_PATH, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)
    except Exception as e:
        messagebox.showerror("Save Error", f"Could not save preferences:\n{e}")


def is_process_running(exe_name):
    try:
        output = subprocess.check_output(
            ["tasklist", "/FI", f"IMAGENAME eq {exe_name}"],
            creationflags=subprocess.CREATE_NO_WINDOW,
            text=True,
        )
        return exe_name.lower() in output.lower()
    except Exception:
        return False


def resolve_lnk_target(lnk_path):
    """Resolves a Windows .lnk shortcut to its target path if it points to an .exe."""
    if sys.platform != "win32":
        return ""
    try:
        ps_cmd = (
            f"$s = (New-Object -COM WScript.Shell).CreateShortcut('{lnk_path}'); "
            "Write-Output $s.TargetPath"
        )
        target = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            creationflags=subprocess.CREATE_NO_WINDOW,
            text=True,
        ).strip()
        if target.lower().endswith(".exe"):
            return target
    except Exception:
        pass
    return ""


def run_target(name, target, extra_args=None, detach=True, close_on_exit=False):
    if not target:
        messagebox.showwarning("Missing Path", f"No path configured for {name}.")
        return False

    # 1. Support web URLs (ignore close_on_exit so we don't kill the user's browser)
    if isinstance(target, str) and target.lower().startswith(
        ("http://", "https://")
    ):
        webbrowser.open(target)
        return True

    # 2. Handle Windows shortcuts (.lnk / .url) directly
    if isinstance(target, str):
        clean_target = target.strip('"')
        if clean_target.lower().endswith((".lnk", ".url")) and os.path.exists(
            clean_target
        ):
            try:
                if close_on_exit and clean_target.lower().endswith(".lnk"):
                    resolved_exe = resolve_lnk_target(clean_target)
                    if resolved_exe:
                        IMAGES_TO_CLOSE.add(os.path.basename(resolved_exe))
                os.startfile(clean_target)
                return True
            except Exception as e:
                messagebox.showerror("Launch Error", f"Failed to launch {name}:\n{e}")
                return False

        # Parse executable + optional arguments from config string
        if os.path.exists(clean_target):
            cmd = [clean_target]
        else:
            cmd = [part.strip('"') for part in shlex.split(target, posix=False)]
    else:
        # Target is already a list (e.g. from Steam's %command%)
        cmd = list(target)

    if extra_args:
        cmd.extend(extra_args)

    exe_path = cmd[0]
    if os.path.exists(exe_path):
        exe_filename = os.path.basename(exe_path)

        if close_on_exit:
            IMAGES_TO_CLOSE.add(exe_filename)

        if exe_filename.lower() != "overwolflauncher.exe" and is_process_running(
            exe_filename
        ):
            return True

        try:
            creation_flags = 0
            if detach and sys.platform == "win32":
                # Detach 3rd-party tools from Steam's process tree so Steam doesn't wait on them
                DETACHED_PROCESS = 0x00000008
                CREATE_NEW_PROCESS_GROUP = 0x00000200
                creation_flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

            subprocess.Popen(
                cmd,
                cwd=os.path.dirname(exe_path),
                creationflags=creation_flags,
                close_fds=True,
            )
            return True
        except Exception as e:
            messagebox.showerror("Launch Error", f"Failed to launch {name}:\n{e}")
            return False
    else:
        messagebox.showwarning(
            "File Not Found", f"Could not find {name} at:\n{exe_path}"
        )
        return False
def load_config():
    all_tools = {}
    checkbox_tools = {}
    button_tools = {}
    tool_deps = {}
    close_tools = set()
    main_program = ""
    force_main = False
    custom_title = ""

    if not os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            f.write("# ==========================================\n")
            f.write("# LAUNCHER CONFIGURATION & TAG USAGE\n")
            f.write("# ==========================================\n")
            f.write("# Format:   Tool Name [tags] = Path\\To\\Program\n")
            f.write(
                '# Supports: .exe paths, .lnk shortcuts, URLs, and "C:\\App.exe"'
                " -args\n"
            )
            f.write("#\n")
            f.write("# Available Tags:\n")
            f.write(
                "#   (no tag)        - Creates a checkbox that launches with the Main"
                " Program\n"
            )
            f.write("#   [button]        - Creates a standalone quick-launch button\n")
            f.write("#   [both]          - Creates both a checkbox and a button\n")
            f.write(
                "#   [hidden]        - Hides from UI and won't auto-launch; only runs"
                " via [with: ...]\n"
            )
            f.write(
                "#   [with: A, B]    - Also launches tools A and B when this tool is"
                " triggered\n"
            )
            f.write(
                "#   [close]         - Automatically closes this .exe when the"
                " launcher closes\n"
            )
            f.write(
                "#   [force]         - Used on 'Main Program' to ignore Steam's"
                " %command% path\n"
            )
            f.write("# ==========================================\n\n")
            f.write("Title = MTG Arena\n")
            f.write(
                "Main Program = C:\\Program Files"
                " (x86)\\Steam\\steamapps\\common\\MTGA\\MTGA.exe\n\n"
            )
            f.write("MTGA Draft Tool [both] [close] = C:\\Path\\To\\Tool.exe\n")
            f.write("Tapps Tracker = C:\\Path\\To\\Tool.exe\n")
            f.write("MTGA Assistant [button] = C:\\Path\\To\\Tool.lnk\n")
            f.write(
                "Tapps Tracker Dashboard [button] [with: Tapps Tracker] ="
                " C:\\Path\\To\\Tool.exe\n"
            )

        messagebox.showinfo(
            "Created tools.txt",
            f"Created a new configuration file at:\n{CONFIG_PATH}\n\nIt will now"
            " open in your default text editor so you can add your paths.",
        )
        try:
            os.startfile(CONFIG_PATH)
        except Exception:
            pass
        root.destroy()
        sys.exit()

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, path = line.split("=", 1)
            name, path = name.strip(), path.strip()
            lower_name = name.lower()

            if lower_name == "title":
                custom_title = path.strip('"')
                continue

            if lower_name.startswith("main program"):
                if "[force]" in lower_name:
                    force_main = True
                main_program = path
                continue

            # Extract [with: Tool A, Tool B] dependencies if present
            deps = []
            with_match = re.search(r"\[with:\s*(.*?)\]", name, flags=re.IGNORECASE)
            if with_match:
                deps = [d.strip() for d in with_match.group(1).split(",") if d.strip()]
                name = re.sub(
                    r"\[with:\s*.*?\]", "", name, flags=re.IGNORECASE
                ).strip()

            lower_name = name.lower()
            is_hidden = "[hidden]" in lower_name
            is_both = "[both]" in lower_name
            is_button = "[button]" in lower_name or "[btn]" in lower_name
            is_close = "[close]" in lower_name

            clean_name = re.sub(
                r"\[(hidden|both|button|btn|close)\]", "", name, flags=re.IGNORECASE
            ).strip()

            all_tools[clean_name] = path
            if deps:
                tool_deps[clean_name] = deps
            if is_close:
                close_tools.add(clean_name)

            # Only add to UI sections if not marked [hidden]
            if not is_hidden:
                if is_both:
                    checkbox_tools[clean_name] = path
                    button_tools[clean_name] = path
                elif is_button:
                    button_tools[clean_name] = path
                else:
                    checkbox_tools[clean_name] = path

    return (
        custom_title,
        main_program,
        force_main,
        all_tools,
        checkbox_tools,
        button_tools,
        tool_deps,
        close_tools,
    )


# 2. Load settings and resolve main launch target
(
    CUSTOM_TITLE,
    MAIN_PROGRAM,
    FORCE_MAIN,
    ALL_TOOLS,
    CHECKBOX_TOOLS,
    BUTTON_TOOLS,
    TOOL_DEPS,
    CLOSE_TOOLS,
) = load_config()
saved_prefs = load_prefs()

if CLI_ARGS and not FORCE_MAIN:
    ACTIVE_TARGET = CLI_ARGS
    detected_name = os.path.splitext(os.path.basename(CLI_ARGS[0]))[0]
else:
    ACTIVE_TARGET = MAIN_PROGRAM
    detected_name = (
        os.path.splitext(os.path.basename(MAIN_PROGRAM.strip('"')))[0]
        if MAIN_PROGRAM
        else "Game"
    )

DISPLAY_NAME = CUSTOM_TITLE if CUSTOM_TITLE else detected_name


def launch_tool_with_deps(tool_name, tool_path):
    for dep_name in TOOL_DEPS.get(tool_name, []):
        if dep_name in ALL_TOOLS:
            run_target(
                dep_name,
                ALL_TOOLS[dep_name],
                detach=True,
                close_on_exit=(dep_name in CLOSE_TOOLS),
            )
        else:
            messagebox.showwarning(
                "Linked Tool Missing",
                f"'{tool_name}' is set to launch '{dep_name}', but '{dep_name}' was"
                " not found in tools.txt.",
            )
    run_target(
        tool_name,
        tool_path,
        detach=True,
        close_on_exit=(tool_name in CLOSE_TOOLS),
    )


def launch_main_and_checked():
    for name, var in check_vars.items():
        if var.get():
            launch_tool_with_deps(name, CHECKBOX_TOOLS[name])

    # Keep main game attached (detach=False) so Steam tracks the game session normally
    run_target(DISPLAY_NAME, ACTIVE_TARGET, detach=False, close_on_exit=False)


def on_close():
    """Terminate any [close]-flagged executables and exit cleanly for Steam."""
    if sys.platform == "win32" and IMAGES_TO_CLOSE:
        targets_to_kill = set(IMAGES_TO_CLOSE)
        # OverwolfLauncher.exe is a temporary bootstrapper; actual app runs under Overwolf.exe
        if any(img.lower() == "overwolflauncher.exe" for img in targets_to_kill):
            targets_to_kill.update(["Overwolf.exe", "OverwolfBrowser.exe"])

        for exe_name in targets_to_kill:
            try:
                subprocess.run(
                    ["taskkill", "/IM", exe_name, "/T", "/F"],
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except Exception:
                pass
    try:
        root.destroy()
    except Exception:
        pass
    os._exit(0)


root.protocol("WM_DELETE_WINDOW", on_close)

def open_config_file():
    """Opens tools.txt in the user's default text editor."""
    if not os.path.exists(CONFIG_PATH):
        messagebox.showwarning(
            "File Not Found", f"Could not find tools.txt at:\n{CONFIG_PATH}"
        )
        return
    try:
        if sys.platform == "win32":
            os.startfile(CONFIG_PATH)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", CONFIG_PATH])
        else:
            subprocess.Popen(["xdg-open", CONFIG_PATH])
    except Exception as e:
        messagebox.showerror("Error", f"Could not open tools.txt:\n{e}")


# 3. Build and reveal GUI
root.title(f"{DISPLAY_NAME} Launcher")

icon_path = get_resource_path("launcher.ico")
if os.path.exists(icon_path):
    try:
        root.iconbitmap(icon_path)
    except Exception:
        pass
root.minsize(320, 180)
root.resizable(False, False)

# Larger gear icon button pinned to the top-right corner
gear_btn = tk.Button(
    root,
    text="⚙",
    font=("Segoe UI Symbol", 16),
    bd=0,
    relief="flat",
    fg="#555555",
    activeforeground="#000000",
    cursor="hand2",
    command=open_config_file,
)
gear_btn.place(relx=1.0, x=-10, y=6, anchor="ne")

check_vars = {}
if CHECKBOX_TOOLS:
    tk.Label(
        root, text=f"Launch with {DISPLAY_NAME}:", font=("Arial", 10, "bold")
    ).pack(pady=(28, 5), padx=(35, 35))
    for tool_name in CHECKBOX_TOOLS:
        initial_state = saved_prefs.get(tool_name, True)
        var = tk.BooleanVar(value=initial_state)
        chk = tk.Checkbutton(
            root, text=tool_name, variable=var, command=save_prefs
        )
        chk.pack(anchor="w", padx=45)
        check_vars[tool_name] = var

if BUTTON_TOOLS:
    # Add extra top padding if there are no checkboxes above this section
    top_pad = 12 if CHECKBOX_TOOLS else 28
    tk.Label(root, text="Quick Launch Tools:", font=("Arial", 10, "bold")).pack(
        pady=(top_pad, 5), padx=(35, 35)
    )
    for tool_name, tool_path in BUTTON_TOOLS.items():
        btn = tk.Button(
            root,
            text=f"Launch {tool_name}",
            width=28,
            command=lambda n=tool_name, p=tool_path: launch_tool_with_deps(n, p),
        )
        btn.pack(pady=3)

# Add extra top padding on the main button if neither checkboxes nor tool buttons exist
main_top_pad = 15 if (CHECKBOX_TOOLS or BUTTON_TOOLS) else 32
tk.Button(
    root,
    text=f"Launch {DISPLAY_NAME}",
    command=launch_main_and_checked,
    bg="#2e7d32",
    fg="white",
    font=("Arial", 10, "bold"),
    width=28,
    height=2,
).pack(pady=(main_top_pad, 15))

# Ensure the gear button stays on top of all other widgets
gear_btn.lift()

root.deiconify()
root.mainloop()
