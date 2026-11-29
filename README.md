# MO2 Mod Size Analyzer & Cleaner

A lightweight, fast Python plugin for **Mod Organizer 2 (MO2)** that analyzes disk space usage for every installed mod—showing exact unpacked size (MB/GB), total setup share (%), content type, and download archive status, complete with multi-layer filtering, Nexus Mods links, CSV export, and safe backup/cleanup tools.

![Banner](images/banner.png)

## Why This Plugin?
Mod Organizer 2 shows mod priorities and file conflicts, but it does not display how much disk space individual installed mods actually occupy on your drive. In large modlists (500–1,000+ mods), disabled mods or uncompressed 4K texture packs can quietly consume tens or hundreds of gigabytes of SSD space.

**MO2 Mod Size Analyzer & Cleaner** scans your MO2 `mods` directory and gives you a sortable, filterable breakdown so you can safely reclaim disk space without guessing.

---

## Features

* **Exact Disk Usage Breakdown:** Displays unpacked **Size (MB)**, **Size (GB)**, **Share (%)** of your total setup, and **File Count** for every installed mod using fast `os.scandir` traversal.
* **Active vs. Disabled Tracking:** Clearly separates **Active** and **Disabled** mods so you can quickly find heavy, unused mods taking up space.
* **Original Archive Verification (`Archive Size`):** Reads each mod's `meta.ini` and checks your MO2 `downloads` folder to display the original archive size—or flags it as **`No Archive`** so you don't accidentally delete a mod you no longer have backed up.
* **Automatic Content Type Detection:** Categorizes mods based on their dominant file extensions:
  * `Textures (.dds)`
  * `Meshes (.nif)`
  * `BSA/BA2 Archive`
  * `Audio / Voice`
  * `Scripts / SKSE`
  * `Mixed / Other`
* **Multi-Layer Filtering:** Filter in real time by mod name, Active/Disabled status, Archive availability, Content Type, or a **Min MB** threshold (e.g., show only disabled mods over `500` MB).
* **Automatic Separator Hiding:** Includes a **Hide Separators** toggle (enabled by default) that hides MO2 `_separator` folders so your mod counts and bulk selections remain accurate.
* **Right-Click Context Menu & Navigation:**
  * **Double-click** any row to open the mod folder in Windows Explorer.
  * **Right-click** to open the mod folder, highlight the archive in your `downloads` folder, open the mod's **Nexus Mods page** in your browser, or copy the mod name.
* **Safe Backup & Cleanup:** Moves selected mod folders to a safe backup directory (`MO2\ModSizeAnalyzer_Backup`) by default, or permanently deletes them—complete with confirmation warnings if any selected mods are active or missing their download archives.
* **CSV Report Export:** Export your full or filtered mod list to a `.csv` spreadsheet.

---

## Installation

1. Download `ModSizeAnalyzer.py` from the [Releases](../../releases) page (or clone this repository).
2. Place `ModSizeAnalyzer.py` directly inside your `Mod Organizer 2\plugins\` folder.
3. Restart **Mod Organizer 2**.
4. Open the tool from the top toolbar via **Tools (Puzzle Icon) → MO2 Mod Size Analyzer & Cleaner**.
5. Click **Scan Mods** to analyze your installation.

---

## Compatibility

* **Games:** Works with **any game** managed by Mod Organizer 2 (Skyrim SE/AE, Fallout 4, Fallout New Vegas, Starfield, Oblivion, Cyberpunk 2077, etc.).
* **MO2 Versions:** Compatible with both **MO2 2.5+ (PyQt6)** and **MO2 2.4.x (PyQt5)**.
* **Dependencies:** None (uses built-in Python standard libraries and MO2's bundled Qt/mobase APIs).

---

## FAQ

**Why does a 20 MB `.7z` makeup/overlay mod show up as 1.3+ GB in the analyzer?**  
Many 4K texture and overlay mods use uncompressed `.dds` files (often 20–85 MB per file). Because transparent/empty pixels compress extremely well inside `.7z` archives, a 20 MB download can unpack to over 1 GB on disk. This plugin measures the **actual unpacked space** used on your drive.

**Is it safe to clean mods with this tool?**  
Yes. By default, **Move to Backup Folder** is selected, which safely moves selected mod folders to `MO2\ModSizeAnalyzer_Backup` instead of deleting them. You can restore them anytime if needed.

---

## License

This project is licensed under the [MIT License](LICENSE).
