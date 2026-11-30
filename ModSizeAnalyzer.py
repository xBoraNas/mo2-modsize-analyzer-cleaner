import os
import csv
import shutil
import configparser
import subprocess
import mobase

try:
    from PyQt6.QtCore import Qt, QUrl
    from PyQt6.QtGui import QIcon, QDesktopServices, QColor, QAction
    from PyQt6.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
        QMessageBox, QGroupBox, QRadioButton, QButtonGroup,
        QComboBox, QDoubleSpinBox, QApplication, QMenu, QFileDialog,
        QCheckBox
    )
except ImportError:
    from PyQt5.QtCore import Qt, QUrl
    from PyQt5.QtGui import QIcon, QDesktopServices, QColor
    from PyQt5.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
        QMessageBox, QGroupBox, QRadioButton, QButtonGroup,
        QComboBox, QDoubleSpinBox, QApplication, QMenu, QFileDialog,
        QCheckBox, QAction
    )


class NumericTableWidgetItem(QTableWidgetItem):
    """Sayısal sütunların alfabetik değil sayısal olarak doğru sıralanmasını sağlar."""
    def __init__(self, text: str, numeric_value: float):
        super().__init__(text)
        self._numeric_value = numeric_value

    def __lt__(self, other):
        if isinstance(other, NumericTableWidgetItem):
            return self._numeric_value < other._numeric_value
        return super().__lt__(other)


class ModSizeDialog(QDialog):
    NEXUS_GAME_SLUGS = {
        "skyrimse": "skyrimspecialedition",
        "skyrimspecialedition": "skyrimspecialedition",
        "skyrim": "skyrim",
        "skyrimvr": "skyrimvr",
        "fallout4": "fallout4",
        "fallout4vr": "fallout4vr",
        "falloutnv": "newvegas",
        "newvegas": "newvegas",
        "fallout3": "fallout3",
        "oblivion": "oblivion",
        "starfield": "starfield",
        "cyberpunk2077": "cyberpunk2077",
        "witcher3": "witcher3",
        "baldursgate3": "baldursgate3",
    }

    def __init__(self, organizer: mobase.IOrganizer, parent=None):
        super().__init__(parent)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
            | Qt.WindowType.WindowCloseButtonHint
        )

        self._organizer = organizer
        self._mod_records = []
        self._total_mods_bytes = 0

        self.setWindowTitle("MO2 Mod Size Analyzer & Cleaner")
        self.resize(1260, 720)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)

        # Üst Bilgi ve Tarama Butonu
        top_bar = QHBoxLayout()
        self.summary_label = QLabel("Click 'Scan Mods' to calculate disk space, content types, and archive status.")
        self.summary_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        top_bar.addWidget(self.summary_label)
        top_bar.addStretch()

        self.export_btn = QPushButton("Export CSV")
        self.export_btn.setEnabled(False)
        self.export_btn.setStyleSheet("padding: 6px 12px;")
        self.export_btn.clicked.connect(self._export_csv)
        top_bar.addWidget(self.export_btn)

        self.scan_btn = QPushButton("Scan Mods")
        self.scan_btn.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold; padding: 6px 16px;")
        self.scan_btn.clicked.connect(self._scan_mods)
        top_bar.addWidget(self.scan_btn)
        layout.addLayout(top_bar)

        # Filtreleme Grubu
        filter_group = QGroupBox("Filters & Quick Selection")
        filter_layout = QHBoxLayout(filter_group)

        filter_layout.addWidget(QLabel("Search:"))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Filter by mod name...")
        self.search_input.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.search_input, 2)

        filter_layout.addWidget(QLabel("Status:"))
        self.status_combo = QComboBox()
        self.status_combo.addItems(["All Mods", "Active Only", "Disabled Only"])
        self.status_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.status_combo)

        filter_layout.addWidget(QLabel("Archive:"))
        self.archive_combo = QComboBox()
        self.archive_combo.addItems(["All", "Has Archive", "No Archive Only"])
        self.archive_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.archive_combo)

        filter_layout.addWidget(QLabel("Content:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems([
            "All Types",
            "Textures (.dds)",
            "Meshes (.nif)",
            "BSA/BA2 Archive",
            "Audio / Voice",
            "Scripts / SKSE",
            "Mixed / Other"
        ])
        self.type_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.type_combo)

        filter_layout.addWidget(QLabel("Min MB:"))
        self.min_size_spin = QDoubleSpinBox()
        self.min_size_spin.setRange(0.0, 999999.0)
        self.min_size_spin.setSingleStep(100.0)
        self.min_size_spin.setValue(0.0)
        self.min_size_spin.valueChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.min_size_spin)

        self.hide_separators_cb = QCheckBox("Hide Separators")
        self.hide_separators_cb.setChecked(True)
        self.hide_separators_cb.toggled.connect(self._on_hide_separators_toggled)
        filter_layout.addWidget(self.hide_separators_cb)

        self.select_visible_btn = QPushButton("Select Visible")
        self.select_visible_btn.setEnabled(False)
        self.select_visible_btn.clicked.connect(lambda: self._toggle_selection(True))
        filter_layout.addWidget(self.select_visible_btn)

        self.deselect_visible_btn = QPushButton("Deselect Visible")
        self.deselect_visible_btn.setEnabled(False)
        self.deselect_visible_btn.clicked.connect(lambda: self._toggle_selection(False))
        filter_layout.addWidget(self.deselect_visible_btn)

        layout.addWidget(filter_group)

        # Tablo (9 Sütun)
        self.table = QTableWidget(0, 9)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSortingEnabled(True)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._show_context_menu)
        self.table.setHorizontalHeaderLabels([
            "", "Mod Name", "Status", "Content Type", "Size (MB)", "Size (GB)", "Share (%)", "Archive Size", "Files"
        ])

        header = self.table.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header.setSortIndicatorShown(True)

        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(0, 32)

        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(2, 85)

        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(3, 130)

        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(4, 105)

        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(5, 85)

        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(6, 80)

        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(7, 110)

        header.setSectionResizeMode(8, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(8, 75)

        header.sectionClicked.connect(self._on_header_clicked)
        self.table.itemChanged.connect(self._update_selection_status)
        self.table.cellDoubleClicked.connect(self._on_row_double_clicked)
        layout.addWidget(self.table)

        hint_label = QLabel("Tip: Double-click any mod row to open its folder, or right-click for Nexus page, archive location, and more.")
        hint_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(hint_label)

        # Silme / Yedekleme Modu
        mode_group = QGroupBox("Action Mode")
        mode_layout = QHBoxLayout(mode_group)

        self.mode_btn_group = QButtonGroup(self)
        self.radio_backup = QRadioButton("Move to Backup Folder (Safe - MO2\\ModSizeAnalyzer_Backup)")
        self.radio_delete = QRadioButton("Permanently Delete Mod Folders")
        self.radio_backup.setChecked(True)

        self.mode_btn_group.addButton(self.radio_backup)
        self.mode_btn_group.addButton(self.radio_delete)

        self.radio_backup.toggled.connect(self._update_action_button_style)
        self.radio_delete.toggled.connect(self._update_action_button_style)

        mode_layout.addWidget(self.radio_backup)
        mode_layout.addWidget(self.radio_delete)
        mode_layout.addStretch()
        layout.addWidget(mode_group)

        # Alt Durum ve İşlem Çubuğu
        bottom_bar = QHBoxLayout()
        self.selection_label = QLabel("Selected: 0 mods | Space to free: 0.00 MB (0.00 GB)")
        self.selection_label.setStyleSheet("font-weight: bold;")
        bottom_bar.addWidget(self.selection_label)
        bottom_bar.addStretch()

        self.open_folder_btn = QPushButton("Open Selected Folder")
        self.open_folder_btn.setEnabled(False)
        self.open_folder_btn.clicked.connect(self._open_highlighted_folder)
        bottom_bar.addWidget(self.open_folder_btn)

        self.action_btn = QPushButton("Move Selected to Backup")
        self.action_btn.setEnabled(False)
        self.action_btn.clicked.connect(self._process_selected_mods)
        bottom_bar.addWidget(self.action_btn)

        layout.addLayout(bottom_bar)
        self._update_action_button_style()

    def _on_header_clicked(self, logical_index: int):
        if logical_index == 0:
            self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)

    def _update_action_button_style(self):
        if self.radio_backup.isChecked():
            self.action_btn.setText("Move Selected to Backup")
            self.action_btn.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold; padding: 6px 14px;")
        else:
            self.action_btn.setText("Permanently Delete Selected")
            self.action_btn.setStyleSheet("background-color: #b71c1c; color: white; font-weight: bold; padding: 6px 14px;")

    def _on_hide_separators_toggled(self):
        self._apply_filters()
        self._update_summary_label()

    def _update_summary_label(self):
        if not self._mod_records:
            return
        hide_sep = self.hide_separators_cb.isChecked()
        visible_recs = [r for r in self._mod_records if not (hide_sep and r["is_separator"])]

        total_gb = self._total_mods_bytes / (1024 * 1024 * 1024)
        active_count = sum(1 for r in visible_recs if r["is_active"])
        disabled_count = len(visible_recs) - active_count
        no_arch_count = sum(1 for r in visible_recs if r["archive_bytes"] < 0)

        self.summary_label.setText(
            f"Total Mods: {len(visible_recs)} (Active: {active_count} | Disabled: {disabled_count} | No Archive: {no_arch_count})  —  Total Size: {total_gb:.2f} GB"
        )

    def _parse_meta_ini(self, mod_path: str, downloads_dir: str):
        """meta.ini dosyasından Nexus URL ve indirilen arşiv bilgisini okur."""
        meta_path = os.path.join(mod_path, "meta.ini")
        nexus_url = ""
        archive_path = ""
        archive_bytes = -1

        if not os.path.isfile(meta_path):
            return nexus_url, archive_path, archive_bytes

        cfg = configparser.ConfigParser(interpolation=None)
        try:
            cfg.read(meta_path, encoding="utf-8")
        except Exception:
            try:
                cfg.read(meta_path, encoding="latin-1")
            except Exception:
                return nexus_url, archive_path, archive_bytes

        if cfg.has_section("General"):
            mod_id = cfg.get("General", "modid", fallback="").strip()
            game_name = cfg.get("General", "gameName", fallback="").strip().lower()
            inst_file = cfg.get("General", "installationFile", fallback="").strip()

            if mod_id and mod_id.isdigit() and int(mod_id) > 0:
                slug = self.NEXUS_GAME_SLUGS.get(game_name, game_name)
                if slug:
                    nexus_url = f"https://www.nexusmods.com/{slug}/mods/{mod_id}"

            if inst_file:
                cand = inst_file if os.path.isabs(inst_file) else os.path.join(downloads_dir, os.path.basename(inst_file))
                if os.path.isfile(cand):
                    archive_path = cand
                    try:
                        archive_bytes = os.path.getsize(cand)
                    except OSError:
                        archive_bytes = -1

        return nexus_url, archive_path, archive_bytes

    def _get_dir_stats(self, path: str):
        """Mod boyutunu, dosya sayısını ve baskın içerik türünü hesaplar."""
        total_bytes = 0
        file_count = 0
        cat_bytes = {
            "Textures (.dds)": 0,
            "Meshes (.nif)": 0,
            "BSA/BA2 Archive": 0,
            "Audio / Voice": 0,
            "Scripts / SKSE": 0,
        }

        stack = [path]
        while stack:
            current = stack.pop()
            try:
                with os.scandir(current) as it:
                    for entry in it:
                        try:
                            if entry.is_symlink():
                                continue
                            if entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                            elif entry.is_file(follow_symlinks=False):
                                fname = entry.name.lower()
                                if fname == "meta.ini":
                                    continue
                                fsize = entry.stat(follow_symlinks=False).st_size
                                total_bytes += fsize
                                file_count += 1

                                if fname.endswith(".dds"):
                                    cat_bytes["Textures (.dds)"] += fsize
                                elif fname.endswith((".nif", ".tri", ".hkx", ".osd")):
                                    cat_bytes["Meshes (.nif)"] += fsize
                                elif fname.endswith((".bsa", ".ba2")):
                                    cat_bytes["BSA/BA2 Archive"] += fsize
                                elif fname.endswith((".wav", ".fuz", ".xwm", ".mp3", ".ogg")):
                                    cat_bytes["Audio / Voice"] += fsize
                                elif fname.endswith((".pex", ".psc", ".dll")):
                                    cat_bytes["Scripts / SKSE"] += fsize
                        except OSError:
                            continue
            except OSError:
                continue

        content_type = "Mixed / Other"
        if total_bytes > 0:
            top_cat, top_val = max(cat_bytes.items(), key=lambda x: x[1])
            if top_val >= total_bytes * 0.45:
                content_type = top_cat

        return total_bytes, file_count, content_type

    def _scan_mods(self):
        self.scan_btn.setEnabled(False)
        self.scan_btn.setText("Scanning...")
        self.summary_label.setText("Scanning mods folder, please wait...")
        QApplication.processEvents()

        mods_dir = self._organizer.modsPath()
        downloads_dir = self._organizer.downloadsPath()
        mod_list = self._organizer.modList()

        self._mod_records.clear()
        self._total_mods_bytes = 0

        if mods_dir and os.path.isdir(mods_dir):
            try:
                entries = [e for e in os.scandir(mods_dir) if e.is_dir(follow_symlinks=False)]
            except OSError:
                entries = []

            for idx, entry in enumerate(entries):
                mod_name = entry.name
                mod_path = entry.path
                is_separator = mod_name.lower().endswith("_separator")

                if idx % 20 == 0:
                    self.summary_label.setText(f"Scanning mods... ({idx}/{len(entries)})")
                    QApplication.processEvents()

                is_active = False
                try:
                    state = mod_list.state(mod_name)
                    is_active = bool(state & mobase.ModState.ACTIVE)
                except Exception:
                    pass

                if is_separator:
                    size_bytes, file_count, content_type = 0, 0, "Separator"
                    nexus_url, archive_path, archive_bytes = "", "", -1
                else:
                    size_bytes, file_count, content_type = self._get_dir_stats(mod_path)
                    nexus_url, archive_path, archive_bytes = self._parse_meta_ini(mod_path, downloads_dir)

                self._total_mods_bytes += size_bytes
                self._mod_records.append({
                    "mod_name": mod_name,
                    "is_active": is_active,
                    "is_separator": is_separator,
                    "content_type": content_type,
                    "file_count": file_count,
                    "size_bytes": size_bytes,
                    "mod_path": mod_path,
                    "nexus_url": nexus_url,
                    "archive_path": archive_path,
                    "archive_bytes": archive_bytes,
                })

        self._mod_records.sort(key=lambda x: x["size_bytes"], reverse=True)

        self.table.setSortingEnabled(False)
        self.table.blockSignals(True)
        self.table.setRowCount(len(self._mod_records))

        for row, rec in enumerate(self._mod_records):
            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            chk_item.setCheckState(Qt.CheckState.Unchecked)
            chk_item.setData(Qt.ItemDataRole.UserRole, row)
            self.table.setItem(row, 0, chk_item)

            name_item = QTableWidgetItem(rec["mod_name"])
            name_item.setToolTip(rec["mod_path"])
            self.table.setItem(row, 1, name_item)

            if rec["is_separator"]:
                status_item = QTableWidgetItem("Separator")
                status_item.setForeground(QColor("#757575"))
            else:
                status_text = "Active" if rec["is_active"] else "Disabled"
                status_item = QTableWidgetItem(status_text)
                status_item.setForeground(QColor("#2e7d32") if rec["is_active"] else QColor("#d32f2f"))
            self.table.setItem(row, 2, status_item)

            self.table.setItem(row, 3, QTableWidgetItem(rec["content_type"]))

            size_mb = rec["size_bytes"] / (1024 * 1024)
            size_gb = rec["size_bytes"] / (1024 * 1024 * 1024)
            share_pct = (rec["size_bytes"] / self._total_mods_bytes * 100.0) if self._total_mods_bytes > 0 else 0.0

            self.table.setItem(row, 4, NumericTableWidgetItem(f"{size_mb:,.2f}", size_mb))
            self.table.setItem(row, 5, NumericTableWidgetItem(f"{size_gb:.2f}", size_gb))
            self.table.setItem(row, 6, NumericTableWidgetItem(f"{share_pct:.1f}%", share_pct))

            if rec["is_separator"]:
                arch_item = NumericTableWidgetItem("-", -2.0)
                arch_item.setForeground(QColor("#757575"))
            elif rec["archive_bytes"] >= 0:
                arch_mb = rec["archive_bytes"] / (1024 * 1024)
                arch_text = f"{arch_mb / 1024:.2f} GB" if arch_mb >= 1024 else f"{arch_mb:,.1f} MB"
                arch_item = NumericTableWidgetItem(arch_text, float(rec["archive_bytes"]))
                arch_item.setToolTip(rec["archive_path"])
            else:
                arch_item = NumericTableWidgetItem("No Archive", -1.0)
                arch_item.setForeground(QColor("#ef6c00"))
                arch_item.setToolTip("Original archive was not found in MO2 downloads folder.")
            self.table.setItem(row, 7, arch_item)

            self.table.setItem(row, 8, NumericTableWidgetItem(f"{rec['file_count']:,}", float(rec["file_count"])))

        self.table.blockSignals(False)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicator(4, Qt.SortOrder.DescendingOrder)

        has_records = len(self._mod_records) > 0
        self.select_visible_btn.setEnabled(has_records)
        self.deselect_visible_btn.setEnabled(has_records)
        self.open_folder_btn.setEnabled(has_records)
        self.export_btn.setEnabled(has_records)

        self.scan_btn.setText("Rescan Mods")
        self.scan_btn.setEnabled(True)

        self._update_summary_label()
        self._apply_filters()
        self._update_selection_status()

    def _apply_filters(self):
        query = self.search_input.text().strip().lower()
        status_mode = self.status_combo.currentIndex()
        archive_mode = self.archive_combo.currentIndex()
        type_filter = self.type_combo.currentText()
        min_mb = self.min_size_spin.value()
        hide_sep = self.hide_separators_cb.isChecked()

        for row in range(self.table.rowCount()):
            chk_item = self.table.item(row, 0)
            if not chk_item:
                continue
            idx = chk_item.data(Qt.ItemDataRole.UserRole)
            rec = self._mod_records[idx]

            if hide_sep and rec["is_separator"]:
                self.table.setRowHidden(row, True)
                continue

            size_mb = rec["size_bytes"] / (1024 * 1024)

            match_name = query in rec["mod_name"].lower()
            match_status = (
                status_mode == 0
                or (status_mode == 1 and rec["is_active"] and not rec["is_separator"])
                or (status_mode == 2 and not rec["is_active"] and not rec["is_separator"])
            )
            match_archive = (
                archive_mode == 0
                or (archive_mode == 1 and rec["archive_bytes"] >= 0)
                or (archive_mode == 2 and rec["archive_bytes"] < 0 and not rec["is_separator"])
            )
            match_type = (type_filter == "All Types") or (rec["content_type"] == type_filter)
            match_size = size_mb >= min_mb

            self.table.setRowHidden(row, not (match_name and match_status and match_archive and match_type and match_size))

    def _toggle_selection(self, state: bool):
        self.table.blockSignals(True)
        for row in range(self.table.rowCount()):
            if not self.table.isRowHidden(row):
                item = self.table.item(row, 0)
                if item:
                    item.setCheckState(Qt.CheckState.Checked if state else Qt.CheckState.Unchecked)
        self.table.blockSignals(False)
        self._update_selection_status()

    def _update_selection_status(self):
        selected_count = 0
        selected_bytes = 0
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                if idx is not None and 0 <= idx < len(self._mod_records):
                    selected_count += 1
                    selected_bytes += self._mod_records[idx]["size_bytes"]

        mb = selected_bytes / (1024 * 1024)
        gb = selected_bytes / (1024 * 1024 * 1024)
        self.selection_label.setText(f"Selected: {selected_count} mods | Space to free: {mb:,.2f} MB ({gb:.2f} GB)")
        self.action_btn.setEnabled(selected_count > 0)

    def _get_record_at_row(self, row: int):
        if row < 0 or row >= self.table.rowCount():
            return None
        chk_item = self.table.item(row, 0)
        if not chk_item:
            return None
        idx = chk_item.data(Qt.ItemDataRole.UserRole)
        if idx is None or not (0 <= idx < len(self._mod_records)):
            return None
        return self._mod_records[idx]

    def _on_row_double_clicked(self, row: int, _col: int):
        rec = self._get_record_at_row(row)
        if rec and os.path.isdir(rec["mod_path"]):
            QDesktopServices.openUrl(QUrl.fromLocalFile(rec["mod_path"]))

    def _open_highlighted_folder(self):
        current_row = self.table.currentRow()
        if current_row < 0:
            QMessageBox.information(self, "No Row Highlighted", "Click on a mod row first to open its folder.")
            return
        self._on_row_double_clicked(current_row, 0)

    def _show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item:
            return
        row = item.row()
        rec = self._get_record_at_row(row)
        if not rec:
            return

        menu = QMenu(self)

        open_mod_act = QAction("Open Mod Folder", self)
        open_mod_act.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(rec["mod_path"])))
        menu.addAction(open_mod_act)

        if rec["archive_path"] and os.path.isfile(rec["archive_path"]):
            open_arch_act = QAction("Locate Archive in Downloads", self)
            open_arch_act.triggered.connect(lambda: self._reveal_file_in_explorer(rec["archive_path"]))
            menu.addAction(open_arch_act)

        if rec["nexus_url"]:
            open_nexus_act = QAction("Open Nexus Mods Page", self)
            open_nexus_act.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(rec["nexus_url"])))
            menu.addAction(open_nexus_act)

        menu.addSeparator()

        copy_name_act = QAction("Copy Mod Name", self)
        copy_name_act.triggered.connect(lambda: QApplication.clipboard().setText(rec["mod_name"]))
        menu.addAction(copy_name_act)

        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _reveal_file_in_explorer(self, file_path: str):
        if os.name == "nt":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(file_path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(file_path)))

    def _export_csv(self):
        if not self._mod_records:
            return

        default_path = os.path.join(os.path.dirname(self._organizer.modsPath()), "MO2_Mod_Sizes.csv")
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Mod Size Report",
            default_path,
            "CSV Files (*.csv)"
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Mod Name", "Status", "Content Type", "Size (MB)", "Size (GB)",
                    "Share (%)", "Archive Status", "Archive Size (MB)", "File Count", "Nexus URL"
                ])
                for row in range(self.table.rowCount()):
                    if self.table.isRowHidden(row):
                        continue
                    rec = self._get_record_at_row(row)
                    if not rec:
                        continue
                    size_mb = rec["size_bytes"] / (1024 * 1024)
                    size_gb = rec["size_bytes"] / (1024 * 1024 * 1024)
                    share_pct = (rec["size_bytes"] / self._total_mods_bytes * 100.0) if self._total_mods_bytes > 0 else 0.0
                    arch_status = "Separator" if rec["is_separator"] else ("Available" if rec["archive_bytes"] >= 0 else "No Archive")
                    arch_mb = f"{rec['archive_bytes'] / (1024 * 1024):.2f}" if rec["archive_bytes"] >= 0 else "0.00"

                    writer.writerow([
                        rec["mod_name"],
                        "Separator" if rec["is_separator"] else ("Active" if rec["is_active"] else "Disabled"),
                        rec["content_type"],
                        f"{size_mb:.2f}",
                        f"{size_gb:.2f}",
                        f"{share_pct:.2f}",
                        arch_status,
                        arch_mb,
                        rec["file_count"],
                        rec["nexus_url"],
                    ])
            QMessageBox.information(self, "Export Complete", f"Report successfully saved to:\n{file_path}")
        except Exception as e:
            QMessageBox.warning(self, "Export Failed", f"Could not save CSV file:\n{str(e)}")

    def _process_selected_mods(self):
        to_process = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                rec = self._get_record_at_row(row)
                if rec:
                    to_process.append(rec)

        if not to_process:
            return

        is_backup = self.radio_backup.isChecked()
        action_word = "move to backup" if is_backup else "PERMANENTLY DELETE"
        active_selected = [m["mod_name"] for m in to_process if m["is_active"] and not m["is_separator"]]
        no_arch_selected = [m["mod_name"] for m in to_process if m["archive_bytes"] < 0 and not m["is_separator"]]

        warning_msg = f"Are you sure you want to {action_word} {len(to_process)} selected mod folder(s)?\n"
        if active_selected:
            warning_msg += f"\nWARNING: {len(active_selected)} selected mod(s) are currently ACTIVE in your load order!\n"
        if no_arch_selected and not is_backup:
            warning_msg += f"\nCAUTION: {len(no_arch_selected)} selected mod(s) have NO ARCHIVE in your downloads folder!\n"
        warning_msg += (
            "\nMods will be moved to MO2\\ModSizeAnalyzer_Backup."
            if is_backup
            else "\nThis action CANNOT be undone!"
        )

        reply = QMessageBox.question(
            self,
            "Confirm Mod Removal",
            warning_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        mods_dir = self._organizer.modsPath()
        mo2_root = os.path.dirname(mods_dir)
        backup_root = os.path.join(mo2_root, "ModSizeAnalyzer_Backup")

        processed = 0
        errors = []

        for rec in to_process:
            mod_name = rec["mod_name"]
            mod_path = rec["mod_path"]
            try:
                if is_backup:
                    dest_path = os.path.join(backup_root, mod_name)
                    os.makedirs(backup_root, exist_ok=True)
                    if os.path.exists(dest_path):
                        shutil.rmtree(dest_path)
                    shutil.move(mod_path, dest_path)
                else:
                    shutil.rmtree(mod_path)
                processed += 1
            except Exception as e:
                errors.append(f"{mod_name}: {str(e)}")

        self._organizer.refresh()
        self._scan_mods()

        if errors:
            QMessageBox.warning(self, "Completed with Errors", "\n".join(errors[:10]))
        else:
            msg = (
                f"Moved {processed} mod(s) to:\n{backup_root}"
                if is_backup
                else f"Successfully deleted {processed} mod(s)!"
            )
            QMessageBox.information(self, "Success", msg)


class ModSizeAnalyzerPlugin(mobase.IPluginTool):
    def __init__(self):
        super().__init__()
        self._organizer = None
        self._parent = None
        self._dialog = None

    def init(self, organizer: mobase.IOrganizer):
        self._organizer = organizer
        return True

    def name(self):
        return "MO2 Mod Size Analyzer & Cleaner"

    def author(self):
        return "Sonbora"

    def description(self):
        return "Analyzes disk space used by every installed mod in MO2 (MB/GB, content type, archive size, active/disabled status) and allows safe backup, deletion, or CSV export."

    def version(self):
        return mobase.VersionInfo(1, 0, 0, mobase.ReleaseType.FINAL)

    def isActive(self):
        return self._organizer.pluginSetting(self.name(), "enabled")

    def settings(self):
        return [
            mobase.PluginSetting("enabled", "Enable MO2 Mod Size Analyzer & Cleaner", True)
        ]

    def displayName(self):
        return "MO2 Mod Size Analyzer & Cleaner"

    def tooltip(self):
        return "Analyze mod disk sizes, content types, archive availability, and clean up space"

    def icon(self):
        return QIcon()

    def setParentWidget(self, widget):
        self._parent = widget

    def display(self):
        if self._dialog is None:
            self._dialog = ModSizeDialog(self._organizer, self._parent)
        self._dialog.show()
        self._dialog.raise_()
        self._dialog.activateWindow()


def createPlugin():
    return ModSizeAnalyzerPlugin()