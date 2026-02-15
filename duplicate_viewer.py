import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv, os, subprocess, threading, shutil
from PIL import Image, ImageTk
import matplotlib.pyplot as plt

TRASH_FOLDER = ".ai_trash"

root = tk.Tk()
root.title("AI Duplicate File Cleaner")
root.geometry("1100x720")

# ================= MAIN UI =================

main = tk.Frame(root)
main.pack(fill=tk.BOTH, expand=True)

tree = ttk.Treeview(
    main,
    columns=("Group","File","Size","Action"),
    show="headings",
    selectmode="extended"
)

for c in ("Group","File","Size","Action"):
    tree.heading(c,text=c)

tree.column("Group", width=60)
tree.column("File", width=600)
tree.column("Size", width=90)
tree.column("Action", width=130)
tree.pack(side=tk.LEFT,fill=tk.BOTH,expand=True)

preview_frame = tk.Frame(main,width=300)
preview_frame.pack(side=tk.RIGHT,fill=tk.Y)

tk.Label(preview_frame,text="Preview",font=("Arial",12)).pack()
img_label=tk.Label(preview_frame)
img_label.pack(pady=10)

stats_label=tk.Label(root,font=("Arial",11,"bold"),justify="left")
stats_label.pack(pady=5)

progress=ttk.Progressbar(root,mode="indeterminate",length=1000)
progress.pack(pady=4)

# ================= UTIL =================

def format_size(kb):
    if kb < 1024: return f"{kb:.1f} KB"
    if kb < 1024*1024: return f"{kb/1024:.2f} MB"
    return f"{kb/(1024*1024):.2f} GB"

def parse_size(s):
    if "KB" in s: return float(s[:-3])
    if "MB" in s: return float(s[:-3])*1024
    if "GB" in s: return float(s[:-3])*1024*1024
    return 0

# ================= LOAD DATA =================

def load_data():
    tree.delete(*tree.get_children())

    if not os.path.exists("duplicate_report.csv"):
        return

    total_kb = 0
    groups = set()
    group_waste = {}
    folder_waste = {}

    with open("duplicate_report.csv") as f:
        reader = csv.reader(f)
        next(reader)

        for gid, path, size, action in reader:
            size = float(size)

            tree.insert("", tk.END, values=[
                gid,
                path,
                format_size(size),
                action
            ])

            groups.add(gid)

            if action == "Duplicate":
                total_kb += size
                group_waste[gid] = group_waste.get(gid, 0) + size

                folder = os.path.dirname(path)
                folder_waste[folder] = folder_waste.get(folder, 0) + size

    worst_kb = max(group_waste.values()) if group_waste else 0

    # ---------- Health Score ----------

    total_space = 0
    for item in tree.get_children():
        size_str = tree.item(item)["values"][2]
        total_space += parse_size(size_str)

    health = 100
    if total_space > 0:
        health = 100 - ((total_kb / total_space) * 100)

    # ---------- Top Waste Folders ----------

    top_folders = sorted(folder_waste.items(), key=lambda x: x[1], reverse=True)[:3]

    folder_info = ""
    for f, s in top_folders:
        name = os.path.basename(f) or f
        folder_info += f"\n{name} → {format_size(s)}"

    stats_label.config(
        text=(
            f"Health: {health:.1f}%   |   "
            f"Recoverable: {format_size(total_kb)}   |   "
            f"Worst Group: {format_size(worst_kb)}"
            f"\nTop Waste Folders:{folder_info}"
        )
    )

    # ---------- Predictive Suggestion ----------

    if total_kb > 1024 * 1024:
        messagebox.showinfo(
            "AI Suggestion",
            "High duplicate density detected.\nRecommended cleanup."
        )

# ================= PREVIEW =================

def show_preview(event):
    sel=tree.selection()
    if not sel: return
    path=tree.item(sel[0])["values"][1]
    try:
        img=Image.open(path)
        img.thumbnail((250,250))
        ph=ImageTk.PhotoImage(img)
        img_label.config(image=ph)
        img_label.image=ph
    except:
        img_label.config(image="",text="No Preview")

tree.bind("<<TreeviewSelect>>",show_preview)

# ================= SCAN =================

def run_scan():
    progress.start(10)
    subprocess.run(["python3","duplicate_report.py"])
    progress.stop()
    load_data()

def threaded_scan():
    threading.Thread(target=run_scan,daemon=True).start()

def choose_folder():
    folder=filedialog.askdirectory()
    if not folder: return
    import re
    with open("duplicate_report.py") as f: code=f.read()
    code=re.sub(r'folder = .*',f'folder = r"{folder}"',code)
    with open("duplicate_report.py","w") as f: f.write(code)
    threaded_scan()

# ================= SAFE DELETE =================

def move_to_trash(path):
    os.makedirs(TRASH_FOLDER,exist_ok=True)
    rel=os.path.relpath(path)
    dest=os.path.join(TRASH_FOLDER,rel)
    os.makedirs(os.path.dirname(dest),exist_ok=True)
    shutil.move(path,dest)

def delete_selected():
    selected = tree.selection()
    if not selected: return

    dup_items = [
        i for i in selected
        if tree.item(i)["values"][3] == "Duplicate"
    ]

    if not dup_items:
        messagebox.showinfo("Safe Mode","Only duplicates can be deleted.")
        return

    if not messagebox.askyesno(
        "Confirm",
        f"Move {len(dup_items)} file(s) to AI Recycle Bin?"
    ):
        return

    for item in dup_items:
        move_to_trash(tree.item(item)["values"][1])
        tree.delete(item)

def delete_all():
    dup_items = [
        i for i in tree.get_children()
        if tree.item(i)["values"][3] == "Duplicate"
    ]

    if not dup_items: return

    if not messagebox.askyesno(
        "Confirm",
        f"Move {len(dup_items)} duplicates to AI Recycle Bin?"
    ):
        return

    for item in dup_items:
        move_to_trash(tree.item(item)["values"][1])
        tree.delete(item)

# ================= ANALYTICS DASHBOARD =================

def open_analytics():
    folder_waste = {}
    group_waste = {}

    if not os.path.exists("duplicate_report.csv"):
        return

    with open("duplicate_report.csv") as f:
        reader = csv.reader(f)
        next(reader)

        for gid, path, size, action in reader:
            size = float(size)
            if action == "Duplicate":
                folder = os.path.basename(os.path.dirname(path)) or "root"
                folder_waste[folder] = folder_waste.get(folder, 0) + size
                group_waste[gid] = group_waste.get(gid, 0) + size

    if not folder_waste:
        messagebox.showinfo("Analytics","No duplicate data to visualize.")
        return

    plt.figure(figsize=(6,4))
    plt.bar(folder_waste.keys(), folder_waste.values())
    plt.xticks(rotation=30)
    plt.title("Duplicate Space by Folder (KB)")
    plt.tight_layout()
    plt.show()

    plt.figure(figsize=(6,4))
    plt.bar(group_waste.keys(), group_waste.values())
    plt.title("Worst Duplicate Groups (KB)")
    plt.tight_layout()
    plt.show()

# ================= RECYCLE BIN =================

def open_trash():
    win=tk.Toplevel(root)
    win.title("AI Recycle Bin")
    win.geometry("800x500")

    trash_tree=ttk.Treeview(win,columns=("File"),show="headings",selectmode="extended")
    trash_tree.heading("File",text="Deleted Files")
    trash_tree.pack(fill=tk.BOTH,expand=True)

    preview=tk.Label(win)
    preview.pack()

    if os.path.exists(TRASH_FOLDER):
        for r,d,fs in os.walk(TRASH_FOLDER):
            for f in fs:
                orig=os.path.relpath(os.path.join(r,f),TRASH_FOLDER)
                trash_tree.insert("",tk.END,values=[orig])

    def restore():
        for item in trash_tree.selection():
            path=os.path.join(TRASH_FOLDER,trash_tree.item(item)["values"][0])
            orig=os.path.relpath(path,TRASH_FOLDER)
            os.makedirs(os.path.dirname(orig),exist_ok=True)
            shutil.move(path,orig)
            trash_tree.delete(item)

    def delete_perm():
        for item in trash_tree.selection():
            path=os.path.join(TRASH_FOLDER,trash_tree.item(item)["values"][0])
            if messagebox.askyesno("Delete permanently?","This cannot be undone."):
                os.remove(path)
                trash_tree.delete(item)

    tk.Button(win,text="Restore",command=restore).pack(side=tk.LEFT,padx=10)
    tk.Button(win,text="Delete Permanently",command=delete_perm).pack(side=tk.LEFT,padx=10)

# ================= CONTROLS =================

controls=tk.Frame(root)
controls.pack(pady=5)

tk.Button(controls,text="Choose Folder",command=choose_folder).pack(side=tk.LEFT,padx=4)
tk.Button(controls,text="Scan",command=threaded_scan).pack(side=tk.LEFT,padx=4)
tk.Button(controls,text="Delete Selected",command=delete_selected).pack(side=tk.LEFT,padx=4)
tk.Button(controls,text="Delete All Suggested",command=delete_all).pack(side=tk.LEFT,padx=4)
tk.Button(controls,text="Open AI Recycle Bin",command=open_trash).pack(side=tk.LEFT,padx=4)
tk.Button(controls,text="Open Analytics",command=open_analytics).pack(side=tk.LEFT,padx=4)

load_data()
root.mainloop()