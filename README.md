# Smart Duplicate File Cleaner
*A verified, byte-perfect file cleaner by L.I.E. Systems*

![L.I.E. Systems Banner](media/lie_banner.png)

---

## About the Application
**Smart Duplicate File Cleaner** is a professional-grade desktop utility that scans any directory — including all subfolders — to locate and safely remove **true, binary-level duplicate files**.

Unlike typical “fuzzy” cleaners, this tool doesn’t guess. It confirms duplicates using **cryptographic SHA-256 hashes** and can optionally perform a **full byte-by-byte verification** to guarantee accuracy before deletion.

The program is designed for people who want **surgical precision** — archivists, developers, artists, and anyone haunted by redundant OneDrive folders.

---

## Key Features
- Exact Match Detection — Files are compared by content, not name, size, or extension.
- Integrity Verification Mode — Optional secondary byte-comparison inside each duplicate group (100% certainty).
- Recursive Folder Scanning — Crawls all subdirectories automatically.
- Grouped Results — Duplicates are visually grouped by file type and verified hash.
- Smart Auto-Select Modes: Keep Newest, Keep Oldest, Keep Shortest Path.
- Safe Deletion — Choose between permanent delete or send to Recycle Bin.
- Detailed Log Report — Generates `smart_deletion_report.txt` summarizing every action.
- OneDrive-Friendly — Handles synced folders and permission-locked files gracefully.
- L.I.E. Systems GUI Design — The same satirical corporate polish found across the *Laggard Incuria Enterprises* universe.

---

## Installation & Usage

### Requirements
- Windows 10 / 11 (64-bit)
- Python 3.12+ *(only if running from source)*

### To Run the EXE
1. Download the latest `.exe` from the [Releases](../../releases) page.
2. Launch the app.
3. Choose a folder to scan.
4. Review grouped duplicates.
5. Checkmark the files you wish to remove.
6. Choose **Delete Selected** → confirm deletion method.
7. Review your log report when finished.

---

## Building From Source

If you prefer to build it yourself:

```bash
py -3.12 -m pip install send2trash pillow pymupdf
pyinstaller --onefile --noconsole --icon=lie_icon.ico --version-file version_info.txt smart_duplicate_file_cleaner.py
```

The compiled EXE will appear in:
```
dist\smart_duplicate_file_cleaner.exe
```

---

## Log File Example
```
[2025-10-18 21:34] Deleted 4 duplicate files (Recycle Bin)
 - D:\Projects\Archive\report_copy.pdf
 - D:\Projects\Archive\report_copy (1).pdf
 - D:\Projects\Archive\final_version.pdf
 - D:\Projects\Archive\final_version (1).pdf
```

---

## Version Information
**Version:** 1.0.0  
**Author:** Susan Peltier  
**Company:** L.I.E. Systems  
**Copyright:** © 2025 Susan Peltier — All Rights Reserved

---

## License
This project is released under the **MIT License** — free for personal and commercial use with attribution.

---

## About L.I.E. Systems
L.I.E. Systems is the *technology subsidiary* of **Laggard Incuria Enterprises**, a workplace that proudly enforces chaos through procedural efficiency.  
Every application in the L.I.E. suite is designed with equal parts satire, functionality, and bureaucratic despair.

> *“Because even our utilities have performance reviews.”*

---

## Tags
duplicate-finder · python · gui · sha256 · file-cleaner · safe-delete · onedrive · L.I.E. Systems
