import os
import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from organizer import organize_file
from deduplicator import Deduplicator

class JanitorEventHandler(FileSystemEventHandler):
    def __init__(self, watch_folder, config, log_callback):
        self.watch_folder = watch_folder
        self.config = config
        self.log_callback = log_callback
        self.deduplicator = Deduplicator()
        
        # Keep track of categories and duplicates folder to ignore events inside them
        self.ignore_folders = [os.path.join(watch_folder, cat) for cat in ["Images", "Documents", "Archives", "Code", "Music", "Videos", "Installers", "Other", "Duplicates"]]

    def is_ignored(self, event_path):
        if os.path.isdir(event_path):
            return True
        for folder in self.ignore_folders:
            if event_path.startswith(folder):
                return True
        return False

    def on_created(self, event):
        if not event.is_directory:
            self.process_file(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.process_file(event.dest_path)
            
    def process_file(self, filepath):
        if self.is_ignored(filepath):
            return

        # Give the filesystem a tiny moment
        time.sleep(0.1)
        
        # 1. Organize file
        success, msg, new_filepath = organize_file(filepath, self.watch_folder)
        if success:
            self.log_callback("success", msg)
            filepath = new_filepath # update filepath for deduplication
        elif "Ignored" not in msg and "Already" not in msg:
            self.log_callback("error", msg)
            return

        # 2. Deduplicate if enabled
        if self.config.get("enable_deduplication", True) and os.path.exists(filepath):
            is_dup, duplicate_path = self.deduplicator.check_duplicate(filepath, self.watch_folder)
            if is_dup:
                action = self.config.get("duplicate_action", "move_to_subfolder")
                res_msg = self.deduplicator.handle_duplicate(duplicate_path, self.watch_folder, action)
                self.log_callback("warning", res_msg)

class Watcher:
    def __init__(self, log_callback):
        self.observer = None
        self.log_callback = log_callback
        self.is_paused = False

    def start(self, watch_folder, config):
        if self.observer:
            self.stop()
            
        if not watch_folder or not os.path.exists(watch_folder):
            self.log_callback("error", f"Invalid watch folder: {watch_folder}")
            return
            
        self.log_callback("info", f"Starting watcher on {watch_folder}")
        event_handler = JanitorEventHandler(watch_folder, config, self.log_callback)
        self.observer = Observer()
        self.observer.schedule(event_handler, watch_folder, recursive=False)
        self.observer.start()

    def stop(self):
        if self.observer:
            self.observer.stop()
            self.observer.join()
            self.observer = None
            self.log_callback("info", "Watcher stopped")

    def pause(self):
        self.is_paused = True
        # Simplest way to pause is to stop the observer, will restart on resume
        # since we want to pick up changes when we resume, maybe it's better to just ignore events in the handler.
        # But stopping is cleaner for CPU.
        pass # Actually we will handle pause at a higher level by stopping/starting

    def scan_existing(self, watch_folder, config):
        """Scans the folder for existing files and organizes/deduplicates them."""
        if not watch_folder or not os.path.exists(watch_folder):
            return
            
        self.log_callback("info", f"Scanning existing files in {watch_folder}...")
        event_handler = JanitorEventHandler(watch_folder, config, self.log_callback)
        
        for item in os.listdir(watch_folder):
            item_path = os.path.join(watch_folder, item)
            if os.path.isfile(item_path):
                event_handler.process_file(item_path)
                
        self.log_callback("info", "Scan complete.")
