import hashlib
import json
import os
import shutil
import time
from config import HASH_DB_FILE

class Deduplicator:
    def __init__(self):
        self.db = {}
        self.load_db()
        self._last_save = 0

    def load_db(self):
        if os.path.exists(HASH_DB_FILE):
            try:
                with open(HASH_DB_FILE, "r") as f:
                    self.db = json.load(f)
            except Exception:
                self.db = {}

    def save_db(self):
        # Throttle saves slightly if many files are being processed
        now = time.time()
        if now - self._last_save > 1:
            try:
                with open(HASH_DB_FILE, "w") as f:
                    json.dump(self.db, f)
                self._last_save = now
            except Exception as e:
                print(f"Error saving hash DB: {e}")

    def compute_hash(self, filepath):
        hasher = hashlib.sha256()
        try:
            with open(filepath, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            print(f"Error hashing {filepath}: {e}")
            return None

    def check_duplicate(self, filepath, watch_folder):
        """
        Returns (is_duplicate, action_taken_msg)
        """
        file_hash = self.compute_hash(filepath)
        if not file_hash:
            return False, None

        try:
            mtime = os.path.getmtime(filepath)
        except OSError:
            return False, None

        if file_hash in self.db:
            existing_file, existing_mtime = self.db[file_hash]
            
            # Check if existing file still exists
            if os.path.exists(existing_file):
                # We have a duplicate!
                # Compare mtimes. Keep newer.
                if mtime > existing_mtime:
                    # New file is newer. Move old file to duplicates, keep new file.
                    file_to_move = existing_file
                    file_to_keep = filepath
                    self.db[file_hash] = [filepath, mtime] # Update DB to point to new file
                else:
                    # Old file is newer or same. Move new file to duplicates.
                    file_to_move = filepath
                    file_to_keep = existing_file
                
                self.save_db()
                return True, file_to_move
            else:
                # Existing file was deleted, update DB with new file
                self.db[file_hash] = [filepath, mtime]
                self.save_db()
                return False, None
        else:
            self.db[file_hash] = [filepath, mtime]
            self.save_db()
            return False, None

    def handle_duplicate(self, filepath, watch_folder, action):
        """Move or delete the duplicate file."""
        if action == "delete":
            try:
                os.remove(filepath)
                return f"Deleted duplicate: {os.path.basename(filepath)}"
            except Exception as e:
                return f"Failed to delete {filepath}: {e}"
        else:
            # move_to_subfolder
            duplicates_folder = os.path.join(watch_folder, "Duplicates")
            os.makedirs(duplicates_folder, exist_ok=True)
            filename = os.path.basename(filepath)
            dest = os.path.join(duplicates_folder, filename)
            
            # Handle filename collisions in duplicates folder
            base, ext = os.path.splitext(filename)
            counter = 1
            while os.path.exists(dest):
                dest = os.path.join(duplicates_folder, f"{base}_{counter}{ext}")
                counter += 1
                
            try:
                shutil.move(filepath, dest)
                return f"Moved duplicate to Duplicates: {os.path.basename(dest)}"
            except Exception as e:
                return f"Failed to move {filepath}: {e}"
