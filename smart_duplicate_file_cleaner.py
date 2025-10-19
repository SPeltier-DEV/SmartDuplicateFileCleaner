"""
===============================================================================
Smart Duplicate File Cleaner — Final Production (2025-10-18)
===============================================================================
Purpose
-------
Safely find and remove ONLY true duplicate files. Each duplicate group contains
files that are:
  • Byte-for-byte identical (SHA-256)
  • The same file extension
  • (Optional) The same normalized *name stem* (prevents mixing shared utilities)

Safety/Features
---------------
✓ Exact SHA-256 grouping (hash + extension)
✓ Verify group integrity (byte-by-byte) — ON by default
✓ Require same name stem (toggle)
✓ Min size filter (skips tiny placeholders/templates)
✓ Recursive scan; Include hidden (toggle)
✓ Auto-select: Keep Newest / Oldest / Shortest Path
✓ Delete to Recycle Bin (default) or Permanent delete
✓ OneDrive/long-path safe deletion (normalize paths + skip if already moved)
✓ “Verification Anomalies” bucket (never auto-selected/deleted)
✓ Progress bar + live counter; log file: smart_deletion_report.txt

Install (Python 3.12 recommended)
---------------------------------
py -3.12 -m pip install --upgrade pip
py -3.12 -m pip install send2trash

(Optional) requirements.txt
---------------------------
send2trash

Usage
-----
py -3.12 smart_duplicate_file_cleaner.py
• Browse → choose folder
• Keep “Verify group integrity” checked (recommended)
• Optionally keep “Require same name stem” and set “Min size (bytes)”
• Scan → review groups → auto-select → Delete Selected
• See smart_deletion_report.txt for a timestamped log

Notes
-----
• Skipped folders: __pycache__, .git, .venv, node_modules, temp, tmp
• Skipped extensions: .lock, .tmp, .bak, .lnk, .temp
• Long paths / OneDrive changes are handled: paths normalized, missing files skipped
===============================================================================
"""

import os
import re
import hashlib
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from send2trash import send2trash
from datetime import datetime

# --------------------------- Skips / Settings -------------------------------
SKIP_EXTENSIONS = {'.lock', '.tmp', '.bak', '.lnk', '.temp'}
SKIP_FOLDERS = {'__pycache__', '.git', '.venv', 'node_modules', 'temp', 'tmp'}

# ----------------------------- Hashing --------------------------------------
def sha256_file(path: str, chunk_size: int = 1 << 16) -> str | None:
    """Return full SHA-256 content hash, or None if unreadable."""
    h = hashlib.sha256()
    try:
        with open(path, 'rb') as f:
            while chunk := f.read(chunk_size):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None

def files_equal_bytewise(a: str, b: str, chunk_size: int = 1 << 16) -> bool:
    """Strict byte-by-byte comparison with fast size check."""
    try:
        if os.path.getsize(a) != os.path.getsize(b):
            return False
        with open(a, 'rb') as fa, open(b, 'rb') as fb:
            while True:
                ca = fa.read(chunk_size)
                cb = fb.read(chunk_size)
                if not ca and not cb:
                    return True
                if ca != cb:
                    return False
    except Exception:
        return False

# --------------------------- Name-stem normalization ------------------------
_STEM_SEP_RE = re.compile(r"[ \t\-\_\.\(\)\[\]\{\},]+")
_DIGITS_RE = re.compile(r"\d+")

def normalized_stem(path: str) -> str:
    """Lowercase basename (no extension), remove separators and digits."""
    base = os.path.splitext(os.path.basename(path))[0].lower()
    base = _STEM_SEP_RE.sub("", base)
    base = _DIGITS_RE.sub("", base)
    return base  # e.g., 'chaptercounts', 'prompt', 'jacob'

# -------------------------------- GUI App -----------------------------------
class SmartDuplicateCleaner:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Duplicate File Cleaner — Final Production")
        self.root.geometry("1120x760")

        # Options
        self.folder_path = tk.StringVar()
        self.include_hidden = tk.BooleanVar(value=False)
        self.delete_permanent = tk.BooleanVar(value=False)
        self.verify_groups = tk.BooleanVar(value=True)        # second pass
        self.require_same_stem = tk.BooleanVar(value=False)   # balanced default
        self.min_size_bytes = tk.IntVar(value=128)            # skip tiny files

        # Data
        # key = (sha256, ext, stem_or_None) -> [paths...]
        self.groups: dict[tuple[str, str, str | None], list[str]] = {}
        self.duplicates: dict[tuple[str, str, str | None], list[str]] = {}
        self.verification_anomalies: list[str] = []

        self._build_gui()

    # ----------------------------- UI Layout ---------------------------------
    def _build_gui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill='x')
        ttk.Label(top, text="Folder:").pack(side='left', padx=(0, 6))
        ttk.Entry(top, textvariable=self.folder_path, width=78).pack(side='left', fill='x', expand=True)
        ttk.Button(top, text="Browse", command=self.choose_folder).pack(side='left', padx=6)

        ctr = ttk.Frame(self.root, padding=(10, 4))
        ctr.pack(fill='x')
        ttk.Button(ctr, text="Scan for Duplicates", command=self.start_scan).pack(side='left', padx=5)
        ttk.Button(ctr, text="Delete Selected", command=self.delete_selected).pack(side='left', padx=5)

        ttk.Checkbutton(ctr, text="Include Hidden", variable=self.include_hidden).pack(side='left', padx=8)
        ttk.Checkbutton(ctr, text="Permanent Delete", variable=self.delete_permanent).pack(side='left', padx=8)
        ttk.Checkbutton(ctr, text="Verify group integrity (byte-by-byte)", variable=self.verify_groups).pack(side='left', padx=8)
        ttk.Checkbutton(ctr, text="Require same name stem", variable=self.require_same_stem).pack(side='left', padx=8)

        size_row = ttk.Frame(self.root, padding=(10, 2))
        size_row.pack(fill='x')
        ttk.Label(size_row, text="Min size (bytes):").pack(side='left')
        ttk.Entry(size_row, textvariable=self.min_size_bytes, width=10).pack(side='left', padx=(6, 14))
        ttk.Label(size_row, text="Tip: 128–1024 filters placeholders").pack(side='left')

        act = ttk.Frame(self.root, padding=(10, 2))
        act.pack(fill='x')
        ttk.Button(act, text="Keep Oldest", command=lambda: self.auto_select("oldest")).pack(side='right', padx=5)
        ttk.Button(act, text="Keep Newest", command=lambda: self.auto_select("newest")).pack(side='right', padx=5)
        ttk.Button(act, text="Keep Shortest Path", command=lambda: self.auto_select("shortest")).pack(side='right', padx=5)

        prog = ttk.Frame(self.root, padding=(10, 8))
        prog.pack(fill='x')
        self.progress = ttk.Progressbar(prog, length=260, mode='determinate')
        self.progress.pack(side='left', padx=(0, 12))
        self.counter = ttk.Label(prog, text="")
        self.counter.pack(side='left')

        self.tree = ttk.Treeview(self.root, columns=('path',), show='tree headings')
        self.tree.heading('path', text='Duplicate Files (Grouped)')
        self.tree.column('path', width=1080)
        self.tree.pack(fill='both', expand=True, padx=10, pady=10)

        self.status = ttk.Label(self.root, text="Ready", anchor='w', relief='sunken')
        self.status.pack(fill='x', side='bottom')

    # ------------------------------ Actions ----------------------------------
    def choose_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.folder_path.set(folder)

    def start_scan(self):
        folder = self.folder_path.get()
        if not folder:
            messagebox.showwarning("Select Folder", "Please choose a folder first.")
            return
        self.tree.delete(*self.tree.get_children())
        self.verification_anomalies.clear()
        self.status.config(text="Scanning files…")
        self.progress.start()
        threading.Thread(target=self.scan_duplicates, args=(folder,), daemon=True).start()

    # ------------------------------- Scan ------------------------------------
    def scan_duplicates(self, folder: str):
        files = []
        min_bytes = max(0, self.min_size_bytes.get())

        for root_dir, dirs, fs in os.walk(folder):
            if not self.include_hidden.get():
                dirs[:] = [d for d in dirs if not d.startswith('.')]
            dirs[:] = [d for d in dirs if d.lower() not in SKIP_FOLDERS]
            for f in fs:
                if not self.include_hidden.get() and f.startswith('.'):
                    continue
                ext = os.path.splitext(f)[1].lower()
                if ext in SKIP_EXTENSIONS:
                    continue
                path = os.path.join(root_dir, f)
                try:
                    if os.path.isfile(path) and os.path.getsize(path) >= min_bytes:
                        files.append(path)
                except Exception:
                    continue

        total = len(files)
        if total == 0:
            self._finish("No files found (check filters).")
            return

        self.progress['maximum'] = total
        self.groups.clear()

        # Hash and bucket by (hash, extension, stem?)
        for i, path in enumerate(files, 1):
            self.progress['value'] = i
            self.counter.config(text=f"{i}/{total}")
            self.root.update_idletasks()

            h = sha256_file(path)
            if not h:
                continue
            ext = os.path.splitext(path)[1].lower()
            stem = normalized_stem(path) if self.require_same_stem.get() else None
            key = (h, ext, stem)
            self.groups.setdefault(key, []).append(path)

        # Keep only buckets with >1 entries
        self.duplicates = {k: v for k, v in self.groups.items() if len(v) > 1}

        # Optional verification pass
        if self.verify_groups.get() and self.duplicates:
            self.status.config(text="Verifying groups (byte-by-byte)…")
            self._verify_groups_bytewise()

        self.progress.stop()
        self._populate_tree()

    def _verify_groups_bytewise(self):
        refined: dict[tuple[str, str, str | None], list[str]] = {}
        for key, paths in self.duplicates.items():
            if len(paths) < 2:
                continue
            # Stable anchor (shortest path)
            anchor = min(paths, key=len)
            keepers = [anchor]
            for p in paths:
                if p == anchor:
                    continue
                if files_equal_bytewise(anchor, p):
                    keepers.append(p)
                else:
                    self.verification_anomalies.append(p)
            if len(keepers) > 1:
                refined[key] = keepers
        self.duplicates = refined

    # ---------------------------- UI Helpers ---------------------------------
    def _populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        group_id = 0
        total_listed = 0

        # Anomalies first (never auto-selected/deleted)
        if self.verification_anomalies:
            parent = self.tree.insert(
                '', 'end',
                text=f"⚠ Verification Anomalies (not identical; review) — {len(self.verification_anomalies)} file(s)",
                open=False
            )
            for p in sorted(self.verification_anomalies):
                self.tree.insert(parent, 'end', values=(p,))
            total_listed += len(self.verification_anomalies)

        for (h, ext, stem), paths in self.duplicates.items():
            group_id += 1
            ext_disp = (ext or '').upper() or "UNKNOWN"
            label = f"Duplicate Group #{group_id} — {ext_disp} ({len(paths)} files)"
            if stem:
                label += f"  [stem: {stem}]"
            parent = self.tree.insert('', 'end', text=label, open=False)
            for p in sorted(paths):
                self.tree.insert(parent, 'end', values=(p,))
                total_listed += 1

        if group_id == 0 and not self.verification_anomalies:
            self.status.config(text="No duplicates matched your rules.")
        else:
            self.status.config(text=f"Groups: {group_id} | Files listed: {total_listed}")

    def _finish(self, msg: str):
        self.progress.stop()
        self.status.config(text=msg)

    # ------------------------------ Utilities --------------------------------
    def auto_select(self, mode: str):
        """Within each group, keep one file; select the rest for deletion."""
        for parent in self.tree.get_children():
            # Skip anomalies bucket
            if self.tree.item(parent, 'text').startswith("⚠ Verification Anomalies"):
                continue
            children = self.tree.get_children(parent)
            paths = [self.tree.item(c, 'values')[0] for c in children]
            if len(paths) < 2:
                continue
            if mode == "oldest":
                keep = min(paths, key=lambda p: os.path.getmtime(p))
            elif mode == "newest":
                keep = max(paths, key=lambda p: os.path.getmtime(p))
            else:
                keep = min(paths, key=len)
            for c in children:
                p = self.tree.item(c, 'values')[0]
                self.tree.selection_remove(c)
                if p != keep:
                    self.tree.selection_add(c)
        self.status.config(text=f"Auto-selected by rule: {mode}")

    def delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("No selection", "Select one or more files to delete.")
            return
        confirm = messagebox.askyesno("Confirm", f"Delete {len(sel)} selected file(s)?")
        if not confirm:
            return

        deleted = []
        for item in sel:
            vals = self.tree.item(item, 'values')
            if not vals:
                continue  # skip headers
            path = vals[0]

            # Long-path / OneDrive safety: normalize and skip if missing
            path = os.path.normpath(path)
            if not os.path.exists(path):
                continue

            try:
                if self.delete_permanent.get():
                    os.remove(path)
                else:
                    send2trash(path)
                deleted.append(path)
            except Exception as e:
                messagebox.showerror("Error", f"{path}\n{e}")

        self._write_report(deleted)
        messagebox.showinfo("Done", f"Deleted {len(deleted)} file(s). "
                                    f"Report: smart_deletion_report.txt")
        self.start_scan()

    def _write_report(self, deleted: list[str]):
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open("smart_deletion_report.txt", "a", encoding="utf-8") as f:
            f.write(f"\n--- Deletion Report {stamp} ---\n")
            for p in deleted:
                f.write(p + "\n")
            f.write(f"Total deleted: {len(deleted)}\n")
            if self.verification_anomalies:
                f.write(f"Verification anomalies (not deleted): {len(self.verification_anomalies)}\n")
                for p in self.verification_anomalies:
                    f.write(f"  ! {p}\n")
            f.write("\n")

# ---------------------------------- Main ------------------------------------
if __name__ == "__main__":
    root = tk.Tk()
    app = SmartDuplicateCleaner(root)
    root.mainloop()
