
import re
import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

HIST = Path("historique.json")

def dms_to_dec(d,m,s,dir_):
    v=float(d)+float(m)/60+float(s)/3600
    return -v if dir_ in ("S","W") else v

def convert():
    txt=input_box.get("1.0","end").strip()
    m=re.search(r'(\d+)°(\d+)\'([\d.]+)"?([NS])\s+(\d+)°(\d+)\'([\d.]+)"?([EW])',txt,re.I)
    if not m:
        messagebox.showerror("Erreur","Coordonnées non reconnues.")
        return
    lat=dms_to_dec(*m.groups()[:4])
    lon=dms_to_dec(*m.groups()[4:])
    lat_var.set(f"{lat:.6f}")
    lon_var.set(f"{lon:.6f}")
    tree.insert("",0,values=(f"{lat:.6f}",f"{lon:.6f}"))
    save()

def copy(text):
    root.clipboard_clear()
    root.clipboard_append(text)

def copy_lat():
    copy(lat_var.get())

def copy_lon():
    copy(lon_var.get())

def copy_both():
    copy(f"{lat_var.get()}, {lon_var.get()}")

def save():
    rows=[tree.item(i)["values"] for i in tree.get_children()]
    HIST.write_text(json.dumps(rows,indent=2))

def load():
    if HIST.exists():
        for r in json.loads(HIST.read_text()):
            tree.insert("", "end", values=r)

def delete():
    sel=tree.selection()
    for s in sel:
        tree.delete(s)
    save()

root=tk.Tk()
root.title("GPS Converter")
root.geometry("650x500")

tk.Label(root,text="Colle les coordonnées Google Earth").pack(pady=5)
input_box=tk.Text(root,height=3)
input_box.pack(fill="x",padx=10)

tk.Button(root,text="Convertir",command=convert).pack(pady=8)

frm=tk.Frame(root)
frm.pack(fill="x",padx=10)

lat_var=tk.StringVar()
lon_var=tk.StringVar()

tk.Label(frm,text="Latitude").grid(row=0,column=0,sticky="w")
tk.Entry(frm,textvariable=lat_var,width=20).grid(row=1,column=0)
tk.Button(frm,text="Copier",command=copy_lat).grid(row=1,column=1,padx=5)

tk.Label(frm,text="Longitude").grid(row=2,column=0,sticky="w",pady=(10,0))
tk.Entry(frm,textvariable=lon_var,width=20).grid(row=3,column=0)
tk.Button(frm,text="Copier",command=copy_lon).grid(row=3,column=1,padx=5)

tk.Button(root,text="Copier les deux",command=copy_both).pack(pady=8)

tree=ttk.Treeview(root,columns=("lat","lon"),show="headings",height=8)
tree.heading("lat",text="Latitude")
tree.heading("lon",text="Longitude")
tree.pack(fill="both",expand=True,padx=10,pady=5)

btn=tk.Frame(root)
btn.pack()
tk.Button(btn,text="Supprimer la sélection",command=delete).pack()

load()
root.mainloop()
