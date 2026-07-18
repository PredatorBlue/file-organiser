# Digital Janitor

A system-tray application that automatically organizes your files. 

## Features
- **Auto-Categorization**: Watches a folder (like Downloads) and moves files into categorized subfolders (`Images`, `Documents`, `Code`, etc.) based on their extension.
- **Duplicate Detection**: Uses SHA-256 hashing to find byte-for-byte duplicates. Keeps the newer copy and moves the older copy to a `Duplicates` folder.
- **System Tray Integration**: Runs quietly in the background. Right-click the icon to pause monitoring, change settings, or view activity logs.
- **Auto-Start**: Can be configured to start automatically when Windows boots.

## Installation

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Run the application:
   ```bash
   python main.py
   ```

On first launch, it will ask you to select a folder to watch (e.g., your Downloads folder).

## Building an executable

You can package this into a single `.exe` file using PyInstaller:
```bash
pip install pyinstaller
pyinstaller --noconsole --onefile --icon=assets/icon.png main.py
```
