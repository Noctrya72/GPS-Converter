import json
import re
import sys
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox


APP_NAME = "GPS Converter"
APP_DIR = Path.home() / "AppData" / "Roaming" / "GPS Converter"
HISTORY_FILE = APP_DIR / "history.json"

BG = "#101827"
PANEL = "#182438"
PANEL_2 = "#202f46"
TEXT = "#edf4ff"
MUTED = "#9fb0c8"
ACCENT = "#2788f5"
ACCENT_HOVER = "#1674df"
GREEN = "#24b47e"
RED = "#ef6262"


def history_path():
    return HISTORY_FILE


def dms_to_decimal(degrees, minutes, seconds, direction):
    degrees = float(degrees)
    minutes = float(minutes)
    seconds = float(seconds)
    direction = direction.upper()

    if minutes >= 60 or seconds >= 60:
        raise ValueError("Les minutes et secondes doivent être inférieures à 60.")

    value = degrees + minutes / 60 + seconds / 3600
    if direction in ("S", "W", "O"):
        value = -value
    return value


def parse_coordinates(text):
    """Accept Google Earth DMS and common decimal lat/lon formats."""
    text = text.strip().replace("′", "'").replace("’", "'").replace("″", '"')
    text = text.replace("º", "°").replace(",", ".", 0) if False else text

    # DMS: 45°06'35.97"N 5°52'32.80"E (also accepts O for Est in French)
    dms_pattern = re.compile(
        r'(\d{1,3})\s*°\s*(\d{1,2})\s*\'\s*([\d.]+)\s*"?\s*([NS])'
        r'[\s,;]+'
        r'(\d{1,3})\s*°\s*(\d{1,2})\s*\'\s*([\d.]+)\s*"?\s*([EWO])',
        re.IGNORECASE
    )
    match = dms_pattern.search(text)
    if match:
        values = match.groups()
        lat = dms_to_decimal(*values[:4])
        lon = dms_to_decimal(*values[4:])
        return validate_coordinates(lat, lon)

    # Decimal coordinates, with optional labels: lat: 45.1 lon: 5.8
    labeled = re.search(
        r'(?:lat(?:itude)?\s*[:=]\s*)?(-?\d{1,2}(?:\.\d+)?)'
        r'\s*[,;\s]+\s*(?:lon(?:gitude)?\s*[:=]\s*)?(-?\d{1,3}(?:\.\d+)?)',
        text,
        re.IGNORECASE
    )
    if labeled:
        return validate_coordinates(float(labeled.group(1)), float(labeled.group(2)))

    raise ValueError(
        "Coordonnées non reconnues.\n\n"
        "Exemple accepté :\n45°06'35.97\"N 5°52'32.80\"E"
    )


def validate_coordinates(lat, lon):
    if not -90 <= lat <= 90:
        raise ValueError("La latitude doit être comprise entre -90 et 90.")
    if not -180 <= lon <= 180:
        raise ValueError("La longitude doit être comprise entre -180 et 180.")
    return lat, lon


class GPSConverter:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("900x760")
        self.root.minsize(760, 650)
        self.root.configure(bg=BG)

        self.lat_value = ""
        self.lon_value = ""
        self.history = []

        self.setup_style()
        self.build_ui()
        self.load_history()
        self.bind_shortcuts()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background=PANEL,
            foreground=TEXT,
            fieldbackground=PANEL,
            rowheight=30,
            borderwidth=0,
            font=("Segoe UI", 10)
        )
        style.configure(
            "Treeview.Heading",
            background=PANEL_2,
            foreground=TEXT,
            relief="flat",
            font=("Segoe UI Semibold", 10)
        )
        style.map(
            "Treeview",
            background=[("selected", "#28558b")],
            foreground=[("selected", "#ffffff")]
        )

    def label(self, parent, text, color=TEXT, size=10, bold=False):
        return tk.Label(
            parent, text=text, bg=parent.cget("bg"), fg=color,
            font=("Segoe UI", size, "bold" if bold else "normal")
        )

    def button(self, parent, text, command, color=ACCENT, width=None):
        options = {
            "text": text, "command": command,
            "bg": color, "fg": "white",
            "activebackground": ACCENT_HOVER if color == ACCENT else color,
            "activeforeground": "white",
            "relief": "flat", "bd": 0,
            "font": ("Segoe UI Semibold", 10),
            "cursor": "hand2", "padx": 15, "pady": 9
        }
        if width:
            options["width"] = width
        return tk.Button(parent, **options)

    def build_ui(self):
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=28, pady=(24, 16))

        tk.Label(
            header, text="◎", bg=BG, fg=ACCENT,
            font=("Segoe UI", 30, "bold")
        ).pack(side="left", padx=(0, 12))
        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        self.label(title_box, "GPS Converter", size=22, bold=True).pack(anchor="w")
        self.label(title_box, "Convertisseur de coordonnées GPS", color=MUTED, size=10).pack(anchor="w")

        self.status = tk.StringVar(value="Prêt")
        self.label(header, "●", color=GREEN, size=11).pack(side="right", padx=(0, 6))
        tk.Label(header, textvariable=self.status, bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="right")

        # Input card
        input_card = tk.Frame(self.root, bg=PANEL, padx=20, pady=18)
        input_card.pack(fill="x", padx=28, pady=8)
        self.label(input_card, "1. Coordonnées à convertir", size=12, bold=True).pack(anchor="w")
        self.label(
            input_card,
            "Colle les coordonnées copiées depuis Google Earth ou saisis des degrés décimaux.",
            color=MUTED, size=9
        ).pack(anchor="w", pady=(3, 10))

        self.input_text = tk.Text(
            input_card, height=3, wrap="word",
            bg="#0d1726", fg=TEXT, insertbackground=TEXT,
            selectbackground="#28558b", relief="flat",
            font=("Consolas", 11), padx=12, pady=10
        )
        self.input_text.pack(fill="x")
        self.input_text.insert("1.0", '45°06\'35.97"N 5°52\'32.80"E')

        name_row = tk.Frame(input_card, bg=PANEL)
        name_row.pack(fill="x", pady=(12, 0))
        self.label(name_row, "Nom (facultatif)", color=MUTED, size=9).pack(side="left", padx=(0, 12))
        self.name_entry = tk.Entry(
            name_row, bg="#0d1726", fg=TEXT, insertbackground=TEXT,
            relief="flat", font=("Segoe UI", 10)
        )
        self.name_entry.pack(side="left", fill="x", expand=True, ipady=7)
        self.name_entry.insert(0, "Ex. Chamrousse")
        self.name_entry.bind("<FocusIn>", self.clear_name_placeholder)

        action_row = tk.Frame(input_card, bg=PANEL)
        action_row.pack(fill="x", pady=(14, 0))
        self.button(action_row, "Convertir  ↵", self.convert).pack(side="left")
        self.button(action_row, "Effacer", self.clear_input, color=PANEL_2).pack(side="left", padx=8)

        # Results
        result_card = tk.Frame(self.root, bg=PANEL, padx=20, pady=18)
        result_card.pack(fill="x", padx=28, pady=8)
        self.label(result_card, "2. Résultats", size=12, bold=True).pack(anchor="w")

        self.lat_var = tk.StringVar(value="—")
        self.lon_var = tk.StringVar(value="—")
        self.result_row(result_card, "LATITUDE", self.lat_var, self.copy_lat)
        self.result_row(result_card, "LONGITUDE", self.lon_var, self.copy_lon)

        bottom_actions = tk.Frame(result_card, bg=PANEL)
        bottom_actions.pack(fill="x", pady=(12, 0))
        self.button(bottom_actions, "Copier les deux", self.copy_both, color=GREEN).pack(side="left")
        self.button(bottom_actions, "Ouvrir dans Google Maps", self.open_maps, color=PANEL_2).pack(side="left", padx=8)

        # History
        history_card = tk.Frame(self.root, bg=PANEL, padx=20, pady=18)
        history_card.pack(fill="both", expand=True, padx=28, pady=(8, 24))
        top = tk.Frame(history_card, bg=PANEL)
        top.pack(fill="x")
        self.label(top, "3. Historique", size=12, bold=True).pack(side="left")
        self.history_count = tk.StringVar(value="0 entrée")
        tk.Label(top, textvariable=self.history_count, bg=PANEL, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left", padx=10)
        self.button(top, "Vider", self.clear_history, color=PANEL_2).pack(side="right")

        columns = ("name", "lat", "lon")
        self.tree = ttk.Treeview(history_card, columns=columns, show="headings", height=7)
        self.tree.heading("name", text="Nom")
        self.tree.heading("lat", text="Latitude")
        self.tree.heading("lon", text="Longitude")
        self.tree.column("name", width=200, anchor="w")
        self.tree.column("lat", width=180, anchor="center")
        self.tree.column("lon", width=180, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(12, 8))
        self.tree.bind("<Double-1>", self.restore_history_item)
        self.tree.bind("<Button-3>", self.show_context_menu)

        self.label(
            history_card,
            "Astuce : double-clique sur une ligne pour recharger ses coordonnées.",
            color=MUTED, size=9
        ).pack(anchor="w")

    def result_row(self, parent, title, variable, command):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=(12, 0))
        label_col = tk.Frame(row, bg=PANEL)
        label_col.pack(side="left", fill="x", expand=True)
        self.label(label_col, title, color=MUTED, size=8, bold=True).pack(anchor="w")
        tk.Label(
            label_col, textvariable=variable, bg=PANEL, fg=TEXT,
            font=("Consolas", 16, "bold")
        ).pack(anchor="w", pady=(2, 0))
        self.button(row, "Copier", command, color=PANEL_2, width=10).pack(side="right")

    def clear_name_placeholder(self, _event=None):
        if self.name_entry.get() == "Ex. Chamrousse":
            self.name_entry.delete(0, "end")

    def bind_shortcuts(self):
        self.root.bind("<Control-v>", self.paste)
        self.root.bind("<Control-V>", self.paste)
        self.root.bind("<Return>", lambda _e: self.convert())
        self.root.bind("<Control-Return>", lambda _e: self.convert())

    def paste(self, _event=None):
        try:
            text = self.root.clipboard_get()
            self.input_text.delete("1.0", "end")
            self.input_text.insert("1.0", text)
            self.convert()
        except tk.TclError:
            pass
        return "break"

    def convert(self):
        text = self.input_text.get("1.0", "end").strip()
        try:
            lat, lon = parse_coordinates(text)
        except ValueError as exc:
            messagebox.showerror("Conversion impossible", str(exc), parent=self.root)
            self.status.set("Coordonnées invalides")
            return

        self.lat_value = f"{lat:.6f}"
        self.lon_value = f"{lon:.6f}"
        self.lat_var.set(self.lat_value)
        self.lon_var.set(self.lon_value)

        name = self.name_entry.get().strip()
        if not name or name == "Ex. Chamrousse":
            name = "Sans nom"

        item = {
            "name": name,
            "lat": self.lat_value,
            "lon": self.lon_value,
            "created": datetime.now().isoformat(timespec="seconds")
        }
        self.history.insert(0, item)
        self.refresh_history()
        self.save_history()
        self.status.set("Conversion réussie")

    def copy_text(self, value, label):
        if not value:
            self.status.set("Aucune coordonnée à copier")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(value)
        self.root.update()
        self.status.set(f"{label} copiée")

    def copy_lat(self):
        self.copy_text(self.lat_value, "Latitude")

    def copy_lon(self):
        self.copy_text(self.lon_value, "Longitude")

    def copy_both(self):
        if self.lat_value and self.lon_value:
            self.copy_text(f"{self.lat_value}, {self.lon_value}", "Coordonnées")

    def open_maps(self):
        if not self.lat_value or not self.lon_value:
            self.status.set("Convertis d'abord des coordonnées")
            return
        import webbrowser
        webbrowser.open(f"https://www.google.com/maps?q={self.lat_value},{self.lon_value}")

    def clear_input(self):
        self.input_text.delete("1.0", "end")
        self.name_entry.delete(0, "end")
        self.lat_value = self.lon_value = ""
        self.lat_var.set("—")
        self.lon_var.set("—")
        self.status.set("Champs effacés")

    def refresh_history(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for item in self.history:
            self.tree.insert("", "end", values=(item.get("name", "Sans nom"), item["lat"], item["lon"]))
        count = len(self.history)
        self.history_count.set(f"{count} entrée" if count == 1 else f"{count} entrées")

    def save_history(self):
        try:
            APP_DIR.mkdir(parents=True, exist_ok=True)
            history_path().write_text(
                json.dumps(self.history[:500], ensure_ascii=False, indent=2),
                encoding="utf-8"
            )
        except OSError as exc:
            messagebox.showwarning("Historique", f"Impossible d'enregistrer l'historique :\n{exc}")

    def load_history(self):
        try:
            if history_path().exists():
                data = json.loads(history_path().read_text(encoding="utf-8"))
                if isinstance(data, list):
                    self.history = [
                        item for item in data
                        if isinstance(item, dict) and "lat" in item and "lon" in item
                    ]
        except (OSError, json.JSONDecodeError):
            self.history = []
        self.refresh_history()

    def selected_history_item(self):
        selection = self.tree.selection()
        if not selection:
            return None
        index = self.tree.index(selection[0])
        if 0 <= index < len(self.history):
            return self.history[index]
        return None

    def restore_history_item(self, _event=None):
        item = self.selected_history_item()
        if not item:
            return
        self.lat_value = item["lat"]
        self.lon_value = item["lon"]
        self.lat_var.set(self.lat_value)
        self.lon_var.set(self.lon_value)
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, item.get("name", ""))
        self.input_text.delete("1.0", "end")
        self.input_text.insert("1.0", f'{self.lat_value}, {self.lon_value}')
        self.status.set("Entrée rechargée depuis l'historique")

    def show_context_menu(self, event):
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
        item = self.selected_history_item()
        if not item:
            return
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Copier la latitude", command=lambda: self.copy_text(item["lat"], "Latitude"))
        menu.add_command(label="Copier la longitude", command=lambda: self.copy_text(item["lon"], "Longitude"))
        menu.add_command(label="Copier les deux", command=lambda: self.copy_text(f'{item["lat"]}, {item["lon"]}', "Coordonnées"))
        menu.add_separator()
        menu.add_command(label="Supprimer cette entrée", command=self.delete_selected)
        menu.tk_popup(event.x_root, event.y_root)

    def delete_selected(self):
        item = self.selected_history_item()
        if not item:
            return
        index = self.tree.index(self.tree.selection()[0])
        del self.history[index]
        self.refresh_history()
        self.save_history()
        self.status.set("Entrée supprimée")

    def clear_history(self):
        if not self.history:
            return
        if messagebox.askyesno("Vider l'historique", "Supprimer toutes les conversions enregistrées ?", parent=self.root):
            self.history.clear()
            self.refresh_history()
            self.save_history()
            self.status.set("Historique vidé")


if __name__ == "__main__":
    root = tk.Tk()
    app = GPSConverter(root)
    root.mainloop()
