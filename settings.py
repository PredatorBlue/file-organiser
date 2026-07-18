import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from config import save_config

class SettingsWindow:
    def __init__(self, config, on_config_change):
        self.config = config
        self.on_config_change = on_config_change
        
        self.root = tk.Tk()
        self.root.title("Digital Janitor Settings")
        self.root.geometry("500x350")
        self.root.configure(padx=20, pady=20)
        
        # Center window
        self.root.eval('tk::PlaceWindow . center')
        
        self.create_widgets()
        
    def create_widgets(self):
        # Watch Folder
        tk.Label(self.root, text="Folder to Watch:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        
        folder_frame = tk.Frame(self.root)
        folder_frame.pack(fill="x", pady=(5, 15))
        
        self.folder_var = tk.StringVar(value=self.config.get("watch_folder", ""))
        self.folder_entry = tk.Entry(folder_frame, textvariable=self.folder_var, state="readonly", width=40)
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        tk.Button(folder_frame, text="Browse...", command=self.browse_folder).pack(side="right")
        
        # Deduplication
        self.dedup_var = tk.BooleanVar(value=self.config.get("enable_deduplication", True))
        tk.Checkbutton(self.root, text="Enable Duplicate Detection (SHA-256)", variable=self.dedup_var).pack(anchor="w", pady=(10, 5))
        
        # Duplicate Action
        action_frame = tk.Frame(self.root)
        action_frame.pack(fill="x", padx=20, pady=(0, 15))
        
        self.action_var = tk.StringVar(value=self.config.get("duplicate_action", "move_to_subfolder"))
        tk.Radiobutton(action_frame, text="Move to 'Duplicates' folder (Safe)", variable=self.action_var, value="move_to_subfolder").pack(anchor="w")
        tk.Radiobutton(action_frame, text="Delete permanently", variable=self.action_var, value="delete").pack(anchor="w")
        
        # Autostart
        self.autostart_var = tk.BooleanVar(value=self.config.get("autostart", True))
        tk.Checkbutton(self.root, text="Start on Windows boot", variable=self.autostart_var).pack(anchor="w", pady=(10, 20))
        
        # Save Button
        tk.Button(self.root, text="Save & Apply", bg="#4CAF50", fg="white", font=("Segoe UI", 10, "bold"), command=self.save).pack(fill="x", pady=10)

    def browse_folder(self):
        folder = filedialog.askdirectory(title="Select Folder to Watch")
        if folder:
            self.folder_var.set(folder)
            
    def save(self):
        folder = self.folder_var.get()
        if not folder:
            messagebox.showerror("Error", "Please select a folder to watch.")
            return
            
        self.config["watch_folder"] = folder
        self.config["enable_deduplication"] = self.dedup_var.get()
        self.config["duplicate_action"] = self.action_var.get()
        self.config["autostart"] = self.autostart_var.get()
        
        save_config(self.config)
        self.on_config_change(self.config)
        self.root.destroy()
        
    def run(self):
        self.root.mainloop()

class LogWindow:
    def __init__(self, log_history):
        self.root = tk.Tk()
        self.root.title("Digital Janitor - Activity Log")
        self.root.geometry("600x400")
        
        self.text_widget = tk.Text(self.root, bg="#1e1e1e", fg="#cccccc", font=("Consolas", 10), state="disabled")
        scrollbar = tk.Scrollbar(self.root, command=self.text_widget.yview)
        self.text_widget.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.text_widget.pack(side="left", fill="both", expand=True)
        
        # Configure color tags
        self.text_widget.tag_config("info", foreground="#8be9fd")
        self.text_widget.tag_config("success", foreground="#50fa7b")
        self.text_widget.tag_config("warning", foreground="#f1fa8c")
        self.text_widget.tag_config("error", foreground="#ff5555")
        
        self.populate(log_history)
        
    def populate(self, log_history):
        self.text_widget.config(state="normal")
        for level, msg in log_history:
            self.text_widget.insert("end", msg + "\n", level)
        self.text_widget.config(state="disabled")
        self.text_widget.see("end")

    def run(self):
        self.root.mainloop()

def show_first_launch_picker(config, on_config_change):
    # Same as settings window but acts as blocker
    window = SettingsWindow(config, on_config_change)
    window.root.title("Welcome to Digital Janitor! (First Launch)")
    window.run()
