import json
import os
import winreg
import sys

CONFIG_FILE = os.path.join(os.environ["APPDATA"], "DigitalJanitor", "settings.json")
HASH_DB_FILE = os.path.join(os.environ["APPDATA"], "DigitalJanitor", "hash_db.json")

# Ensure config directory exists
os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)

DEFAULT_CONFIG = {
    "watch_folder": "",
    "enable_deduplication": True,
    "autostart": True,
    "duplicate_action": "move_to_subfolder" # or "delete"
}

CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tiff", ".ico", ".heic"],
    "Documents": [".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".csv", ".odt", ".rtf", ".md"],
    "Archives": [".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso"],
    "Code": [".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".h", ".go", ".rs", ".sh", ".bat", ".json", ".xml", ".yaml"],
    "Music": [".mp3", ".flac", ".wav", ".aac", ".ogg", ".m4a", ".wma"],
    "Videos": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"],
    "Installers": [".exe", ".msi", ".dmg", ".pkg", ".deb"]
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    except Exception:
        return DEFAULT_CONFIG.copy()

def save_config(config):
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=4)
    update_autostart(config.get("autostart", True))

def update_autostart(enable):
    """Register or unregister app from Windows startup registry."""
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    app_name = "DigitalJanitor"
    
    # In a real deployment, we'd point to the compiled .exe
    # For dev, we point to the pythonw interpreter running main.py
    # To keep it simple, let's point to sys.argv[0] if it's an exe, or python sys.argv[0]
    executable_path = sys.executable
    script_path = os.path.abspath(sys.argv[0])
    
    if getattr(sys, 'frozen', False):
        command = f'"{sys.executable}"'
    else:
        command = f'"{executable_path}" "{script_path}"'

    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
        if enable:
            winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, app_name)
            except FileNotFoundError:
                pass # Already deleted
        winreg.CloseKey(key)
    except Exception as e:
        print(f"Failed to update autostart: {e}")

def get_category_for_ext(ext):
    ext = ext.lower()
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return "Other"
