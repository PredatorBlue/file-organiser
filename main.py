import os
import sys
import threading
import queue
from PIL import Image, ImageDraw
import pystray

from config import load_config
from watcher import Watcher
from settings import SettingsWindow, LogWindow, show_first_launch_picker

# Global state
config = load_config()
log_history = []  # Ring buffer of (level, message)
MAX_LOGS = 500
ui_queue = queue.Queue()
watcher = None
tray_icon = None

def log_callback(level, message):
    log_history.append((level, message))
    if len(log_history) > MAX_LOGS:
        log_history.pop(0)
    print(f"[{level.upper()}] {message}")

def create_icon():
    # Programmatically create a simple broom/janitor icon using PIL
    width = 64
    height = 64
    color1 = "#3498db"
    color2 = "#f1c40f"
    image = Image.new('RGB', (width, height), color1)
    dc = ImageDraw.Draw(image)
    # Draw a broom shape
    dc.rectangle(
        [width//2 - 2, 10, width//2 + 2, height - 20],
        fill="white"
    )
    dc.polygon(
        [
            (width//2 - 15, height - 20),
            (width//2 + 15, height - 20),
            (width//2 + 20, height - 5),
            (width//2 - 20, height - 5)
        ],
        fill=color2
    )
    # save asset
    os.makedirs("assets", exist_ok=True)
    image.save("assets/icon.png")
    return image

def on_config_change(new_config):
    global config
    config = new_config
    # Restart watcher with new config
    if watcher:
        watcher.stop()
        watcher.start(config["watch_folder"], config)
        
    update_menu()

def process_ui_queue():
    """Tkinter needs to run in a dedicated thread or main thread.
    We will run Tkinter windows in their own threads so they don't block pystray.
    """
    try:
        while True:
            action = ui_queue.get_nowait()
            if action == "settings":
                threading.Thread(target=lambda: SettingsWindow(config, on_config_change).run()).start()
            elif action == "log":
                threading.Thread(target=lambda: LogWindow(log_history).run()).start()
            elif action == "first_launch":
                show_first_launch_picker(config, on_config_change)
    except queue.Empty:
        pass

def toggle_pause(icon, item):
    if watcher.observer:
        watcher.stop()
        log_callback("warning", "Monitoring paused")
    else:
        watcher.start(config["watch_folder"], config)
        log_callback("info", "Monitoring resumed")
    update_menu()

def get_pause_text(item):
    return "▶ Resume" if watcher and not watcher.observer else "⏸ Pause"

def open_settings(icon, item):
    ui_queue.put("settings")

def open_log(icon, item):
    ui_queue.put("log")

def quit_app(icon, item):
    if watcher:
        watcher.stop()
    icon.stop()

def update_menu():
    if tray_icon:
        tray_icon.menu = pystray.Menu(
            pystray.MenuItem(get_pause_text, toggle_pause),
            pystray.MenuItem("⚙ Settings", open_settings),
            pystray.MenuItem("📋 View Activity Log", open_log),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("🚪 Quit", quit_app)
        )
        tray_icon.update_menu()

def main():
    global watcher, tray_icon, config

    # Check first launch
    if not config.get("watch_folder"):
        print("First launch detected, showing setup picker...")
        show_first_launch_picker(config, on_config_change)
        
        # Scan existing files on first setup
        if config.get("watch_folder"):
            temp_watcher = Watcher(log_callback)
            temp_watcher.scan_existing(config["watch_folder"], config)

    watcher = Watcher(log_callback)
    if config.get("watch_folder"):
        watcher.start(config["watch_folder"], config)
        
        # Scan on boot just in case we missed files while app was closed
        # Note: Depending on user preference, this might be too aggressive, but user requested "scan existing files also", 
        # so we scan them when watcher starts to catch files downloaded while app was off.
        threading.Thread(target=lambda: watcher.scan_existing(config["watch_folder"], config)).start()

    menu = pystray.Menu(
        pystray.MenuItem(get_pause_text, toggle_pause),
        pystray.MenuItem("⚙ Settings", open_settings),
        pystray.MenuItem("📋 View Activity Log", open_log),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("🚪 Quit", quit_app)
    )

    image = create_icon()
    tray_icon = pystray.Icon("DigitalJanitor", image, "Digital Janitor", menu)

    # Start a thread to poll the UI queue (so Tkinter can launch from tray clicks)
    def ui_poller():
        import time
        while True:
            process_ui_queue()
            time.sleep(0.5)
            
    threading.Thread(target=ui_poller, daemon=True).start()

    print("Running tray icon loop...")
    tray_icon.run()

if __name__ == "__main__":
    main()
