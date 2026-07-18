import os
import shutil
import time
from config import get_category_for_ext

def wait_for_file_ready(filepath, timeout=10):
    """Wait until a file is no longer being written to."""
    start_time = time.time()
    while True:
        try:
            # Attempt to rename the file to itself
            # If another process is writing to it, this will usually fail on Windows
            os.rename(filepath, filepath)
            return True
        except OSError:
            if time.time() - start_time > timeout:
                return False
            time.sleep(0.5)

def organize_file(filepath, watch_folder):
    """
    Moves a file to its appropriate category folder.
    Returns (success, message, new_filepath_if_successful)
    """
    if not os.path.exists(filepath):
        return False, f"File not found: {filepath}", None

    filename = os.path.basename(filepath)
    _, ext = os.path.splitext(filename)
    
    # Ignore files that shouldn't be organized (like desktop.ini)
    if filename.lower() == "desktop.ini":
        return False, "Ignored desktop.ini", None
        
    category = get_category_for_ext(ext)
    
    # Don't organize if it's already in the correct folder (prevent recursive moving)
    parent_dir = os.path.dirname(filepath)
    expected_parent_dir = os.path.join(watch_folder, category)
    if parent_dir == expected_parent_dir:
        return False, f"Already in correct category: {filename}", filepath

    # Wait for the file to finish downloading/writing
    if not wait_for_file_ready(filepath):
        return False, f"Timeout waiting for file to be ready: {filename}", None

    # Create category folder
    category_folder = os.path.join(watch_folder, category)
    os.makedirs(category_folder, exist_ok=True)

    dest = os.path.join(category_folder, filename)
    
    # Handle naming collision
    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(dest):
        dest = os.path.join(category_folder, f"{base}_{counter}{ext}")
        counter += 1

    try:
        shutil.move(filepath, dest)
        return True, f"Moved {filename} -> {category}", dest
    except Exception as e:
        return False, f"Error moving {filename}: {e}", None
