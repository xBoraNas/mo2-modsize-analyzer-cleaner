import os
import re
import csv
import shutil
import configparser
import subprocess
import urllib.request
import mobase

PLUGIN_VERSION = (1, 2, 0)
PLUGIN_VERSION_STR = "1.2.0"

NEXUS_MOD_URL = "https://www.nexusmods.com/skyrimspecialedition/mods/201082"

try:
    from PyQt6.QtCore import Qt, QUrl, QLocale, QThread, pyqtSignal
    from PyQt6.QtGui import QIcon, QDesktopServices, QColor, QAction
    from PyQt6.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
        QMessageBox, QGroupBox, QRadioButton, QButtonGroup,
        QComboBox, QDoubleSpinBox, QApplication, QMenu, QFileDialog,
        QCheckBox, QTabWidget, QWidget
    )
except ImportError:
    from PyQt5.QtCore import Qt, QUrl, QLocale, QThread, pyqtSignal
    from PyQt5.QtGui import QIcon, QDesktopServices, QColor
    from PyQt5.QtWidgets import (
        QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
        QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
        QMessageBox, QGroupBox, QRadioButton, QButtonGroup,
        QComboBox, QDoubleSpinBox, QApplication, QMenu, QFileDialog,
        QCheckBox, QAction, QTabWidget, QWidget
    )


# ---------------------------------------------------------------------------
# Русская локализация: встроенный словарь (активируется при русской локали)
# ---------------------------------------------------------------------------
_RU = {
    # Заголовок и базовые элементы
    "MO2 Mod Size Analyzer & Cleaner": "Анализатор размеров и очистка модов MO2",
    "Click 'Scan Mods' to calculate disk space, content types, and archive status.": "Нажмите «Сканировать моды», чтобы рассчитать занятое место, типы контента и статус архивов.",
    "Export CSV": "Экспорт CSV",
    "Scan Mods": "Сканировать моды",
    "Rescan Mods": "Пересканировать моды",
    "Installed Mods Analyzer": "Анализатор установленных модов",
    "Orphaned Downloads Cleaner": "Очистка осиротевших архивов",

    # Фильтры
    "Filters & Quick Selection": "Фильтры и быстрый выбор",
    "Search:": "Поиск:",
    "Filter by mod name...": "Фильтр по имени мода…",
    "Status:": "Статус:",
    "All Mods": "Все моды",
    "Active Only": "Только активные",
    "Disabled Only": "Только отключённые",
    "Archive:": "Архив:",
    "All": "Все",
    "Has Archive": "Есть архив",
    "No Archive Only": "Только без архива",
    "Content:": "Контент:",
    "All Types": "Все типы",
    "Min MB:": "Мин. МБ:",
    "Hide Separators": "Скрывать разделители",
    "Select Visible": "Выделить видимые",
    "Deselect Visible": "Снять выделение с видимых",

    # Типы контента и статусы
    "Textures (.dds)": "Текстуры (.dds)",
    "Meshes (.nif)": "Меши (.nif)",
    "BSA/BA2 Archive": "Архивы BSA/BA2",
    "Audio / Voice": "Аудио / Озвучка",
    "Scripts / SKSE": "Скрипты / SKSE",
    "Mixed / Other": "Смешанный / Другое",
    "Separator": "Разделитель",
    "Active": "Активен",
    "Disabled": "Отключён",
    "No Archive": "Без архива",
    "Available": "Доступен",

    # Таблица
    "Mod Name": "Имя мода",
    "Status": "Статус",
    "Content Type": "Тип контента",
    "Size (MB)": "Размер (МБ)",
    "Size (GB)": "Размер (ГБ)",
    "Share (%)": "Доля (%)",
    "Archive Size": "Размер архива",
    "Files": "Файлы",
    "Archive Status": "Статус архива",
    "Archive Size (MB)": "Размер архива (МБ)",
    "File Count": "Кол-во файлов",

    # Подсказка и режимы
    "Tip: Double-click any mod row to open its folder, or right-click for Nexus page, archive location, and more.": "Подсказка: дважды щёлкните по строке мода, чтобы открыть его папку, или правый щелчок — страница Nexus, расположение архива и другое.",
    "Action Mode": "Режим действия",
    "Move to Backup Folder (Safe - MO2\\ModSizeAnalyzer_Backup)": "Переместить в папку бэкапа (безопасно — MO2\\ModSizeAnalyzer_Backup)",
    "Permanently Delete Mod Folders": "Удалить папки модов безвозвратно",

    # Выбор и действия
    "Selected: {} mods | Space to free: {} MB ({} GB)": "Выбрано: {} мод(ов) | Освободится: {} МБ ({} ГБ)",
    "Open Selected Folder": "Открыть папку выбранного",
    "Move Selected to Backup": "Переместить выбранные в бэкап",
    "Permanently Delete Selected": "Удалить выбранные безвозвратно",
    "Delete Archives Only ({})": "Удалить только архивы ({})",
    "Backup Archives Only ({})": "Бэкап только архивов ({})",

    # Сканирование
    "Scanning...": "Сканирование…",
    "Scanning mods folder, please wait...": "Сканирую папку модов, подождите…",
    "Scanning mods... ({}/{})": "Сканирую моды… ({}/{})",

    # Контекстное меню
    "Open Mod Folder": "Открыть папку мода",
    "Locate Archive in Downloads": "Найти архив в загрузках",
    "Delete Archive Only": "Удалить только архив",
    "Open Nexus Mods Page": "Открыть страницу Nexus Mods",
    "Copy Mod Name": "Копировать имя мода",

    # Экспорт
    "Export Mod Size Report": "Экспорт отчёта о размерах модов",
    "CSV Files (*.csv)": "Файлы CSV (*.csv)",
    "Export Complete": "Экспорт завершён",
    "Report successfully saved to:\n{}": "Отчёт успешно сохранён в:\n{}",
    "Export Failed": "Ошибка экспорта",
    "Could not save CSV file:\n{}": "Не удалось сохранить CSV-файл:\n{}",

    # Диалог подтверждения
    "move to backup": "переместить в бэкап",
    "PERMANENTLY DELETE": "БЕЗВОЗВРАТНО УДАЛИТЬ",
    "Are you sure you want to {} {} selected mod folder(s)?\n": "Вы уверены, что хотите {} {} выбранных папок модов?\n",
    "\nWARNING: {} selected mod(s) are currently ACTIVE in your load order!\n": "\nВНИМАНИЕ: {} из выбранных модов сейчас АКТИВНЫ в порядке загрузки!\n",
    "\nCAUTION: {} selected mod(s) have NO ARCHIVE in your downloads folder!\n": "\nОСТОРОЖНО: у {} из выбранных модов НЕТ архива в папке загрузок!\n",
    "\nMods will be moved to MO2\\ModSizeAnalyzer_Backup.": "\nМоды будут перемещены в MO2\\ModSizeAnalyzer_Backup.",
    "\nThis action CANNOT be undone!": "\nЭто действие НЕОБРАТИМО!",
    "Confirm Mod Removal": "Подтверждение удаления модов",
    "Confirm Archive Cleanup": "Подтверждение очистки архивов",
    "Are you sure you want to {} {} archive file(s) from your downloads folder?\n\nYour installed mods in the mods folder will NOT be touched.": "Вы уверены, что хотите {} {} файл(ов) архивов из папки загрузок?\n\nУстановленные моды в папке mods НЕ будут затронуты.",
    "\nArchives will be moved to MO2\\ModSizeAnalyzer_Backup\\Archives.": "\nАрхивы будут перемещены в MO2\\ModSizeAnalyzer_Backup\\Archives.",
    "\nArchives will be moved to MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads.": "\nАрхивы будут перемещены в MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads.",
    "Moved {} archive(s) to:\n{}": "Перемещено архивов: {} шт.:\n{}",
    "Successfully deleted {} archive(s)!": "Успешно удалено архивов: {} шт.!",
    "No Archives Available": "Нет доступных архивов",
    "None of the selected mods have a matching archive file in your downloads folder.": "Ни у одного из выбранных модов нет соответствующего файла архива в папке загрузок.",
    "Completed with Errors": "Завершено с ошибками",
    "Moved {} mod(s) to:\n{}": "Перемещено модов: {} шт.:\n{}",
    "Successfully deleted {} mod(s)!": "Успешно удалено модов: {} шт.!",
    "Success": "Готово",
    "No Row Highlighted": "Строка не выделена",
    "Click on a mod row first to open its folder.": "Сначала щёлкните по строке мода, чтобы открыть его папку.",

    # Вкладка осиротевших загрузок
    "Scans your MO2 downloads folder for archive files (.zip, .7z, .rar, .fomod) that do NOT match any currently installed mod's meta.ini.": "Сканирует папку загрузок MO2 на наличие архивов (.zip, .7z, .rar, .fomod), которые НЕ привязаны ни к одному установленному моду (по meta.ini).",
    "Click 'Scan Downloads' to find leftover archives from uninstalled mods.": "Нажмите «Сканировать загрузки», чтобы найти оставшиеся архивы удалённых модов.",
    "Scan Downloads": "Сканировать загрузки",
    "Rescan Downloads": "Пересканировать загрузки",
    "Filter by archive filename...": "Фильтр по имени архива…",
    "Archive Filename": "Имя файла архива",
    "Extension": "Расширение",
    "Full Path": "Полный путь",
    "Move to Backup Folder (Safe - MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads)": "Переместить в папку бэкапа (безопасно — MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads)",
    "Permanently Delete Archives": "Удалить архивы безвозвратно",
    "Selected: {} archives | Space to free: {} MB ({} GB)": "Выбрано: {} архив(ов) | Освободится: {} МБ ({} ГБ)",
    "Total Orphaned Archives: {}  —  Total Size: {} GB": "Всего осиротевших архивов: {}  —  Общий размер: {} ГБ",
    "No orphaned archives found in your downloads folder!": "Осиротевшие архивы в папке загрузок не найдены!",
    "Scan Complete": "Сканирование завершено",
    "Every archive in your downloads folder matches an installed mod.": "Каждый архив в папке загрузок соответствует установленному моду.",
    "Downloads folder does not exist.": "Папка загрузок не существует.",
    "Invalid Folder": "Недопустимая папка",

    # Плагин (mobase) и проверка обновлений
    "Analyzes disk space used by every installed mod in MO2 (MB/GB, content type, archive size, active/disabled status) and allows safe backup, deletion, or CSV export.": "Анализирует занятое место каждого установленного в MO2 мода (МБ/ГБ, тип контента, размер архива, статус активен/отключён) и позволяет безопасный бэкап, удаление и экспорт в CSV.",
    "Analyze mod disk sizes, content types, archive availability, and clean up space": "Анализ размеров модов, типов контента, наличия архивов и очистка места",
    "Enable MO2 Mod Size Analyzer & Cleaner": "Включить Анализатор размеров и очистку модов MO2",
    "Total Mods: {} (Active: {} | Disabled: {} | No Archive: {})  —  Total Size: {} GB": "Модов всего: {} (Активных: {} | Отключённых: {} | Без архива: {})  —  Общий размер: {} ГБ",
    "Original archive was not found in MO2 downloads folder.": "Оригинальный архив не найден в папке загрузок MO2.",
    "Update Available": "Доступно обновление",
    "A newer version ({latest}) of MO2 Mod Size Analyzer & Cleaner is available on Nexus Mods!\n\nCurrent version: {current}\n\nWould you like to open the Nexus Mods page to download it?": "На Nexus Mods доступна новая версия ({latest}) MO2 Mod Size Analyzer & Cleaner!\n\nТекущая версия: {current}\n\nОткрыть страницу Nexus Mods для загрузки?",
}


ARCHIVE_EXTENSIONS = (".zip", ".7z", ".rar", ".fomod")


def _is_russian_locale() -> bool:
    try:
        lang_name = QLocale.system().name().lower()
        if lang_name.startswith("ru"):
            return True
        app = QApplication.instance()
        if app and app.property("mo2_language"):
            return str(app.property("mo2_language")).lower().startswith("ru")
    except Exception:
        pass
    return False


def _parse_version_tuple(ver_str: str):
    parts = [int(x) for x in re.findall(r"\d+", ver_str)]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts[:3])


class UpdateCheckThread(QThread):
    update_found = pyqtSignal(str)

    def __init__(self, mod_url: str, current_ver: tuple, parent=None):
        super().__init__(parent)
        self._mod_url = mod_url
        self._current_ver = current_ver

    def run(self):
        try:
            req = urllib.request.Request(
                self._mod_url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) MO2-Plugin-UpdateCheck/1.0"}
            )
            with urllib.request.urlopen(req, timeout=4) as resp:
                html = resp.read().decode("utf-8", errors="ignore")

            match = re.search(r'"softwareVersion"\s*:\s*"([0-9]+(?:\.[0-9]+)+)"', html)
            if not match:
                match = re.search(r'class="stat-version"[^>]*>.*?([0-9]+\.[0-9]+(?:\.[0-9]+)?)', html, re.S)

            if match:
                latest_str = match.group(1).strip()
                latest_tuple = _parse_version_tuple(latest_str)
                if latest_tuple > self._current_ver:
                    self.update_found.emit(latest_str)
        except Exception:
            pass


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

    BTN_GREEN_STYLE = (
        "QPushButton { background-color: #2e7d32; color: #ffffff; font-weight: bold;"
        " padding: 6px 16px; border: 1px solid #1b5e20; border-radius: 4px; }"
        "QPushButton:disabled { background-color: #81c784; color: #f5f5f5; border-color: #66bb6a; }"
        "QPushButton:hover { background-color: #388e3c; }"
    )
    BTN_BLUE_STYLE = (
        "QPushButton { background-color: #1565c0; color: #ffffff; font-weight: bold;"
        " padding: 6px 14px; border: 1px solid #0d47a1; border-radius: 4px; }"
        "QPushButton:disabled { background-color: #64b5f6; color: #f5f5f5; border-color: #42a5f5; }"
        "QPushButton:hover { background-color: #1976d2; }"
    )
    BTN_ORANGE_STYLE = (
        "QPushButton { background-color: #e65100; color: #ffffff; font-weight: bold;"
        " padding: 6px 14px; border: 1px solid #bf360c; border-radius: 4px; }"
        "QPushButton:disabled { background-color: #ffb74d; color: #f5f5f5; border-color: #ffa726; }"
        "QPushButton:hover { background-color: #ef6c00; }"
    )
    BTN_RED_STYLE = (
        "QPushButton { background-color: #b71c1c; color: #ffffff; font-weight: bold;"
        " padding: 6px 14px; border: 1px solid #7f0000; border-radius: 4px; }"
        "QPushButton:disabled { background-color: #e57373; color: #f5f5f5; border-color: #ef9a9a; }"
        "QPushButton:hover { background-color: #c62828; }"
    )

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
        self._orphan_downloads = []
        self._total_mods_bytes = 0
        self._use_ru = _is_russian_locale()

        self.setWindowTitle(f"{self._tr('MO2 Mod Size Analyzer & Cleaner')} v{PLUGIN_VERSION_STR}")
        self.resize(1260, 740)
        self._setup_ui()
        self._start_update_check()

    def _tr(self, s: str) -> str:
        if self._use_ru:
            return _RU.get(s, s)
        return s

    def _fmt_num(self, num_str: str) -> str:
        return num_str.replace(",", " ") if self._use_ru else num_str

    def _start_update_check(self):
        self._update_thread = UpdateCheckThread(NEXUS_MOD_URL, PLUGIN_VERSION, self)
        self._update_thread.update_found.connect(self._on_update_found)
        self._update_thread.start()

    def _on_update_found(self, latest_version: str):
        msg = self._tr(
            "A newer version ({latest}) of MO2 Mod Size Analyzer & Cleaner is available on Nexus Mods!\n\n"
            "Current version: {current}\n\n"
            "Would you like to open the Nexus Mods page to download it?"
        ).format(latest=latest_version, current=PLUGIN_VERSION_STR)

        reply = QMessageBox.information(
            self,
            self._tr("Update Available"),
            msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            QDesktopServices.openUrl(QUrl(NEXUS_MOD_URL))

    def _setup_ui(self):
        root_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        root_layout.addWidget(self.tabs)

        # =====================================================================
        # SEKME 1: INSTALLED MODS ANALYZER
        # =====================================================================
        tab1 = QWidget()
        layout = QVBoxLayout(tab1)

        # Üst Bilgi ve Tarama Butonu
        top_bar = QHBoxLayout()
        self.summary_label = QLabel(self._tr("Click 'Scan Mods' to calculate disk space, content types, and archive status."))
        self.summary_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        top_bar.addWidget(self.summary_label)
        top_bar.addStretch()

        self.export_btn = QPushButton(self._tr("Export CSV"))
        self.export_btn.setEnabled(False)
        self.export_btn.setStyleSheet("padding: 6px 12px;")
        self.export_btn.clicked.connect(self._export_csv)
        top_bar.addWidget(self.export_btn)

        self.scan_btn = QPushButton(self._tr("Scan Mods"))
        self.scan_btn.setStyleSheet(self.BTN_GREEN_STYLE)
        self.scan_btn.clicked.connect(self._scan_mods)
        top_bar.addWidget(self.scan_btn)
        layout.addLayout(top_bar)

        # Filtreleme Grubu
        filter_group = QGroupBox(self._tr("Filters & Quick Selection"))
        filter_layout = QHBoxLayout(filter_group)

        filter_layout.addWidget(QLabel(self._tr("Search:")))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(self._tr("Filter by mod name..."))
        self.search_input.textChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.search_input, 2)

        filter_layout.addWidget(QLabel(self._tr("Status:")))
        self.status_combo = QComboBox()
        self.status_combo.addItems([self._tr("All Mods"), self._tr("Active Only"), self._tr("Disabled Only")])
        self.status_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.status_combo)

        filter_layout.addWidget(QLabel(self._tr("Archive:")))
        self.archive_combo = QComboBox()
        self.archive_combo.addItems([self._tr("All"), self._tr("Has Archive"), self._tr("No Archive Only")])
        self.archive_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.archive_combo)

        filter_layout.addWidget(QLabel(self._tr("Content:")))
        self.type_combo = QComboBox()
        self.type_combo.addItems([
            self._tr("All Types"),
            self._tr("Textures (.dds)"),
            self._tr("Meshes (.nif)"),
            self._tr("BSA/BA2 Archive"),
            self._tr("Audio / Voice"),
            self._tr("Scripts / SKSE"),
            self._tr("Mixed / Other")
        ])
        self.type_combo.currentIndexChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.type_combo)

        filter_layout.addWidget(QLabel(self._tr("Min MB:")))
        self.min_size_spin = QDoubleSpinBox()
        self.min_size_spin.setRange(0.0, 999999.0)
        self.min_size_spin.setSingleStep(100.0)
        self.min_size_spin.setValue(0.0)
        self.min_size_spin.valueChanged.connect(self._apply_filters)
        filter_layout.addWidget(self.min_size_spin)

        self.hide_separators_cb = QCheckBox(self._tr("Hide Separators"))
        self.hide_separators_cb.setChecked(True)
        self.hide_separators_cb.toggled.connect(self._on_hide_separators_toggled)
        filter_layout.addWidget(self.hide_separators_cb)

        self.select_visible_btn = QPushButton(self._tr("Select Visible"))
        self.select_visible_btn.setEnabled(False)
        self.select_visible_btn.clicked.connect(lambda: self._toggle_selection(True))
        filter_layout.addWidget(self.select_visible_btn)

        self.deselect_visible_btn = QPushButton(self._tr("Deselect Visible"))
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
            "", self._tr("Mod Name"), self._tr("Status"), self._tr("Content Type"),
            self._tr("Size (MB)"), self._tr("Size (GB)"), self._tr("Share (%)"),
            self._tr("Archive Size"), self._tr("Files")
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

        hint_label = QLabel(self._tr("Tip: Double-click any mod row to open its folder, or right-click for Nexus page, archive location, and more."))
        hint_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addWidget(hint_label)

        # Silme / Yedekleme Modu
        mode_group = QGroupBox(self._tr("Action Mode"))
        mode_layout = QHBoxLayout(mode_group)

        self.mode_btn_group = QButtonGroup(self)
        self.radio_backup = QRadioButton(self._tr("Move to Backup Folder (Safe - MO2\\ModSizeAnalyzer_Backup)"))
        self.radio_delete = QRadioButton(self._tr("Permanently Delete Mod Folders"))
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
        self.selection_label = QLabel(self._tr("Selected: {} mods | Space to free: {} MB ({} GB)").format(0, "0.00", "0.00"))
        self.selection_label.setStyleSheet("font-weight: bold;")
        bottom_bar.addWidget(self.selection_label)
        bottom_bar.addStretch()

        self.open_folder_btn = QPushButton(self._tr("Open Selected Folder"))
        self.open_folder_btn.setEnabled(False)
        self.open_folder_btn.clicked.connect(self._open_highlighted_folder)
        bottom_bar.addWidget(self.open_folder_btn)

        self.archives_only_btn = QPushButton(self._tr("Backup Archives Only ({})").format(0))
        self.archives_only_btn.setEnabled(False)
        self.archives_only_btn.setStyleSheet(self.BTN_ORANGE_STYLE)
        self.archives_only_btn.clicked.connect(self._process_selected_archives_only)
        bottom_bar.addWidget(self.archives_only_btn)

        self.action_btn = QPushButton(self._tr("Move Selected to Backup"))
        self.action_btn.setEnabled(False)
        self.action_btn.clicked.connect(self._process_selected_mods)
        bottom_bar.addWidget(self.action_btn)

        layout.addLayout(bottom_bar)
        self._update_action_button_style()
        self.tabs.addTab(tab1, self._tr("Installed Mods Analyzer"))

        # =====================================================================
        # SEKME 2: ORPHANED DOWNLOADS CLEANER
        # =====================================================================
        tab2 = QWidget()
        d_layout = QVBoxLayout(tab2)

        d_top_bar = QHBoxLayout()
        self.d_summary_label = QLabel(self._tr("Click 'Scan Downloads' to find leftover archives from uninstalled mods."))
        self.d_summary_label.setStyleSheet("font-size: 13px; font-weight: bold;")
        d_top_bar.addWidget(self.d_summary_label)
        d_top_bar.addStretch()

        self.d_scan_btn = QPushButton(self._tr("Scan Downloads"))
        self.d_scan_btn.setStyleSheet(self.BTN_GREEN_STYLE)
        self.d_scan_btn.clicked.connect(self._scan_orphaned_downloads)
        d_top_bar.addWidget(self.d_scan_btn)
        d_layout.addLayout(d_top_bar)

        d_info = QLabel(self._tr(
            "Scans your MO2 downloads folder for archive files (.zip, .7z, .rar, .fomod) that do NOT match any currently installed mod's meta.ini."
        ))
        d_info.setWordWrap(True)
        d_layout.addWidget(d_info)

        d_filter_layout = QHBoxLayout()
        d_filter_layout.addWidget(QLabel(self._tr("Search:")))
        self.d_search_input = QLineEdit()
        self.d_search_input.setPlaceholderText(self._tr("Filter by archive filename..."))
        self.d_search_input.textChanged.connect(self._filter_orphan_downloads)
        d_filter_layout.addWidget(self.d_search_input, 2)
        d_filter_layout.addStretch()

        self.d_select_all_btn = QPushButton(self._tr("Select Visible"))
        self.d_select_all_btn.setEnabled(False)
        self.d_select_all_btn.clicked.connect(lambda: self._toggle_orphan_selection(True))
        d_filter_layout.addWidget(self.d_select_all_btn)

        self.d_deselect_all_btn = QPushButton(self._tr("Deselect Visible"))
        self.d_deselect_all_btn.setEnabled(False)
        self.d_deselect_all_btn.clicked.connect(lambda: self._toggle_orphan_selection(False))
        d_filter_layout.addWidget(self.d_deselect_all_btn)
        d_layout.addLayout(d_filter_layout)

        self.d_table = QTableWidget(0, 5)
        self.d_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.d_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.d_table.setSortingEnabled(True)
        self.d_table.setHorizontalHeaderLabels([
            "", self._tr("Archive Filename"), self._tr("Extension"), self._tr("Size (MB)"), self._tr("Full Path")
        ])

        d_header = self.d_table.horizontalHeader()
        d_header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        d_header.setSortIndicatorShown(True)
        d_header.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        self.d_table.setColumnWidth(0, 32)
        d_header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.d_table.setColumnWidth(1, 340)
        d_header.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        self.d_table.setColumnWidth(2, 95)
        d_header.setSectionResizeMode(3, QHeaderView.ResizeMode.Fixed)
        self.d_table.setColumnWidth(3, 115)
        d_header.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)

        self.d_table.itemChanged.connect(self._update_orphan_selection_status)
        self.d_table.cellDoubleClicked.connect(self._on_orphan_row_double_clicked)
        d_layout.addWidget(self.d_table)

        d_mode_group = QGroupBox(self._tr("Action Mode"))
        d_mode_layout = QHBoxLayout(d_mode_group)
        self.d_mode_btn_group = QButtonGroup(self)
        self.d_radio_backup = QRadioButton(self._tr("Move to Backup Folder (Safe - MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads)"))
        self.d_radio_delete = QRadioButton(self._tr("Permanently Delete Archives"))
        self.d_radio_backup.setChecked(True)
        self.d_mode_btn_group.addButton(self.d_radio_backup)
        self.d_mode_btn_group.addButton(self.d_radio_delete)
        self.d_radio_backup.toggled.connect(self._update_d_action_button_style)
        self.d_radio_delete.toggled.connect(self._update_d_action_button_style)
        d_mode_layout.addWidget(self.d_radio_backup)
        d_mode_layout.addWidget(self.d_radio_delete)
        d_mode_layout.addStretch()
        d_layout.addWidget(d_mode_group)

        d_bottom_bar = QHBoxLayout()
        self.d_selection_label = QLabel(self._tr("Selected: {} archives | Space to free: {} MB ({} GB)").format(0, "0.00", "0.00"))
        self.d_selection_label.setStyleSheet("font-weight: bold;")
        d_bottom_bar.addWidget(self.d_selection_label)
        d_bottom_bar.addStretch()

        self.d_action_btn = QPushButton(self._tr("Move Selected to Backup"))
        self.d_action_btn.setEnabled(False)
        self.d_action_btn.clicked.connect(self._process_orphaned_downloads)
        d_bottom_bar.addWidget(self.d_action_btn)
        d_layout.addLayout(d_bottom_bar)
        self._update_d_action_button_style()

        self.tabs.addTab(tab2, self._tr("Orphaned Downloads Cleaner"))

    def _on_header_clicked(self, logical_index: int):
        if logical_index == 0:
            self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)

    def _update_action_button_style(self):
        if self.radio_backup.isChecked():
            self.action_btn.setText(self._tr("Move Selected to Backup"))
            self.action_btn.setStyleSheet(self.BTN_BLUE_STYLE)
        else:
            self.action_btn.setText(self._tr("Permanently Delete Selected"))
            self.action_btn.setStyleSheet(self.BTN_RED_STYLE)
        self._update_selection_status()

    def _update_d_action_button_style(self):
        if self.d_radio_backup.isChecked():
            self.d_action_btn.setText(self._tr("Move Selected to Backup"))
            self.d_action_btn.setStyleSheet(self.BTN_BLUE_STYLE)
        else:
            self.d_action_btn.setText(self._tr("Permanently Delete Selected"))
            self.d_action_btn.setStyleSheet(self.BTN_RED_STYLE)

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
            self._tr("Total Mods: {} (Active: {} | Disabled: {} | No Archive: {})  —  Total Size: {} GB").format(
                len(visible_recs), active_count, disabled_count, no_arch_count, f"{total_gb:.2f}"
            )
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
            self._tr("Textures (.dds)"): 0,
            self._tr("Meshes (.nif)"): 0,
            self._tr("BSA/BA2 Archive"): 0,
            self._tr("Audio / Voice"): 0,
            self._tr("Scripts / SKSE"): 0,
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
                                    cat_bytes[self._tr("Textures (.dds)")] += fsize
                                elif fname.endswith((".nif", ".tri", ".hkx", ".osd")):
                                    cat_bytes[self._tr("Meshes (.nif)")] += fsize
                                elif fname.endswith((".bsa", ".ba2")):
                                    cat_bytes[self._tr("BSA/BA2 Archive")] += fsize
                                elif fname.endswith((".wav", ".fuz", ".xwm", ".mp3", ".ogg")):
                                    cat_bytes[self._tr("Audio / Voice")] += fsize
                                elif fname.endswith((".pex", ".psc", ".dll")):
                                    cat_bytes[self._tr("Scripts / SKSE")] += fsize
                        except OSError:
                            continue
            except OSError:
                continue

        content_type = self._tr("Mixed / Other")
        if total_bytes > 0:
            top_cat, top_val = max(cat_bytes.items(), key=lambda x: x[1])
            if top_val >= total_bytes * 0.45:
                content_type = top_cat

        return total_bytes, file_count, content_type

    def _scan_mods(self):
        self.scan_btn.setEnabled(False)
        self.scan_btn.setText(self._tr("Scanning..."))
        self.summary_label.setText(self._tr("Scanning mods folder, please wait..."))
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
                    self.summary_label.setText(self._tr("Scanning mods... ({}/{})").format(idx, len(entries)))
                    QApplication.processEvents()

                is_active = False
                try:
                    state = mod_list.state(mod_name)
                    is_active = bool(state & mobase.ModState.ACTIVE)
                except Exception:
                    pass

                if is_separator:
                    size_bytes, file_count, content_type = 0, 0, self._tr("Separator")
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
                status_item = QTableWidgetItem(self._tr("Separator"))
                status_item.setForeground(QColor("#757575"))
            else:
                status_text = self._tr("Active") if rec["is_active"] else self._tr("Disabled")
                status_item = QTableWidgetItem(status_text)
                status_item.setForeground(QColor("#2e7d32") if rec["is_active"] else QColor("#d32f2f"))
            self.table.setItem(row, 2, status_item)

            self.table.setItem(row, 3, QTableWidgetItem(rec["content_type"]))

            size_mb = rec["size_bytes"] / (1024 * 1024)
            size_gb = rec["size_bytes"] / (1024 * 1024 * 1024)
            share_pct = (rec["size_bytes"] / self._total_mods_bytes * 100.0) if self._total_mods_bytes > 0 else 0.0

            self.table.setItem(row, 4, NumericTableWidgetItem(self._fmt_num(f"{size_mb:,.2f}"), size_mb))
            self.table.setItem(row, 5, NumericTableWidgetItem(f"{size_gb:.2f}", size_gb))
            self.table.setItem(row, 6, NumericTableWidgetItem(f"{share_pct:.1f}%", share_pct))

            if rec["is_separator"]:
                arch_item = NumericTableWidgetItem("-", -2.0)
                arch_item.setForeground(QColor("#757575"))
            elif rec["archive_bytes"] >= 0:
                arch_mb = rec["archive_bytes"] / (1024 * 1024)
                arch_raw = f"{arch_mb / 1024:.2f} GB" if arch_mb >= 1024 else f"{arch_mb:,.1f} MB"
                arch_item = NumericTableWidgetItem(self._fmt_num(arch_raw), float(rec["archive_bytes"]))
                arch_item.setToolTip(rec["archive_path"])
            else:
                arch_item = NumericTableWidgetItem(self._tr("No Archive"), -1.0)
                arch_item.setForeground(QColor("#ef6c00"))
                arch_item.setToolTip(self._tr("Original archive was not found in MO2 downloads folder."))
            self.table.setItem(row, 7, arch_item)

            self.table.setItem(row, 8, NumericTableWidgetItem(self._fmt_num(f"{rec['file_count']:,}"), float(rec["file_count"])))

        self.table.blockSignals(False)
        self.table.setSortingEnabled(True)
        self.table.horizontalHeader().setSortIndicator(4, Qt.SortOrder.DescendingOrder)

        has_records = len(self._mod_records) > 0
        self.select_visible_btn.setEnabled(has_records)
        self.deselect_visible_btn.setEnabled(has_records)
        self.open_folder_btn.setEnabled(has_records)
        self.export_btn.setEnabled(has_records)

        self.scan_btn.setText(self._tr("Rescan Mods"))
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
            match_type = (type_filter == self._tr("All Types")) or (rec["content_type"] == type_filter)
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
        selected_archives = 0
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                if idx is not None and 0 <= idx < len(self._mod_records):
                    rec = self._mod_records[idx]
                    selected_count += 1
                    selected_bytes += rec["size_bytes"]
                    if rec["archive_bytes"] >= 0 and rec["archive_path"] and os.path.isfile(rec["archive_path"]):
                        selected_archives += 1

        mb = selected_bytes / (1024 * 1024)
        gb = selected_bytes / (1024 * 1024 * 1024)
        self.selection_label.setText(self._tr("Selected: {} mods | Space to free: {} MB ({} GB)").format(
            selected_count, self._fmt_num(f"{mb:,.2f}"), f"{gb:.2f}"
        ))
        self.action_btn.setEnabled(selected_count > 0)

        label_key = "Backup Archives Only ({})" if self.radio_backup.isChecked() else "Delete Archives Only ({})"
        self.archives_only_btn.setText(self._tr(label_key).format(selected_archives))
        self.archives_only_btn.setEnabled(selected_archives > 0)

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
            QMessageBox.information(self, self._tr("No Row Highlighted"), self._tr("Click on a mod row first to open its folder."))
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

        open_mod_act = QAction(self._tr("Open Mod Folder"), self)
        open_mod_act.triggered.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(rec["mod_path"])))
        menu.addAction(open_mod_act)

        if rec["archive_path"] and os.path.isfile(rec["archive_path"]):
            open_arch_act = QAction(self._tr("Locate Archive in Downloads"), self)
            open_arch_act.triggered.connect(lambda: self._reveal_file_in_explorer(rec["archive_path"]))
            menu.addAction(open_arch_act)

            del_arch_act = QAction(self._tr("Delete Archive Only"), self)
            del_arch_act.triggered.connect(lambda: self._process_archives_list([rec], force_delete=False))
            menu.addAction(del_arch_act)

        if rec["nexus_url"]:
            open_nexus_act = QAction(self._tr("Open Nexus Mods Page"), self)
            open_nexus_act.triggered.connect(lambda: QDesktopServices.openUrl(QUrl(rec["nexus_url"])))
            menu.addAction(open_nexus_act)

        menu.addSeparator()

        copy_name_act = QAction(self._tr("Copy Mod Name"), self)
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
            self._tr("Export Mod Size Report"),
            default_path,
            self._tr("CSV Files (*.csv)")
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    self._tr("Mod Name"), self._tr("Status"), self._tr("Content Type"),
                    self._tr("Size (MB)"), self._tr("Size (GB)"), self._tr("Share (%)"),
                    self._tr("Archive Status"), self._tr("Archive Size (MB)"),
                    self._tr("File Count"), "Nexus URL"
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
                    arch_status = self._tr("Separator") if rec["is_separator"] else (self._tr("Available") if rec["archive_bytes"] >= 0 else self._tr("No Archive"))
                    arch_mb = f"{rec['archive_bytes'] / (1024 * 1024):.2f}" if rec["archive_bytes"] >= 0 else "0.00"

                    writer.writerow([
                        rec["mod_name"],
                        self._tr("Separator") if rec["is_separator"] else (self._tr("Active") if rec["is_active"] else self._tr("Disabled")),
                        rec["content_type"],
                        f"{size_mb:.2f}",
                        f"{size_gb:.2f}",
                        f"{share_pct:.2f}",
                        arch_status,
                        arch_mb,
                        rec["file_count"],
                        rec["nexus_url"],
                    ])
            QMessageBox.information(self, self._tr("Export Complete"), self._tr("Report successfully saved to:\n{}").format(file_path))
        except Exception as e:
            QMessageBox.warning(self, self._tr("Export Failed"), self._tr("Could not save CSV file:\n{}").format(str(e)))

    def _process_selected_archives_only(self):
        to_process = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                rec = self._get_record_at_row(row)
                if rec and rec["archive_path"] and os.path.isfile(rec["archive_path"]):
                    to_process.append(rec)

        if not to_process:
            QMessageBox.information(
                self,
                self._tr("No Archives Available"),
                self._tr("None of the selected mods have a matching archive file in your downloads folder.")
            )
            return

        self._process_archives_list(to_process, force_delete=False)

    def _process_archives_list(self, recs, force_delete=False):
        is_backup = (not force_delete) and self.radio_backup.isChecked()
        action_word = self._tr("move to backup") if is_backup else self._tr("PERMANENTLY DELETE")

        warning_msg = self._tr(
            "Are you sure you want to {} {} archive file(s) from your downloads folder?\n\n"
            "Your installed mods in the mods folder will NOT be touched."
        ).format(action_word, len(recs))
        warning_msg += (
            self._tr("\nArchives will be moved to MO2\\ModSizeAnalyzer_Backup\\Archives.")
            if is_backup
            else self._tr("\nThis action CANNOT be undone!")
        )

        reply = QMessageBox.question(
            self,
            self._tr("Confirm Archive Cleanup"),
            warning_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        mods_dir = self._organizer.modsPath()
        mo2_root = os.path.dirname(mods_dir)
        backup_root = os.path.join(mo2_root, "ModSizeAnalyzer_Backup", "Archives")

        processed = 0
        errors = []

        for rec in recs:
            arch_path = rec["archive_path"]
            fname = os.path.basename(arch_path)
            try:
                if is_backup:
                    os.makedirs(backup_root, exist_ok=True)
                    dest_path = os.path.join(backup_root, fname)
                    if os.path.exists(dest_path):
                        os.remove(dest_path)
                    shutil.move(arch_path, dest_path)
                else:
                    os.remove(arch_path)
                processed += 1
            except Exception as e:
                errors.append(f"{fname}: {str(e)}")

        self._scan_mods()

        if errors:
            QMessageBox.warning(self, self._tr("Completed with Errors"), "\n".join(errors[:10]))
        else:
            msg = (
                self._tr("Moved {} archive(s) to:\n{}").format(processed, backup_root)
                if is_backup
                else self._tr("Successfully deleted {} archive(s)!").format(processed)
            )
            QMessageBox.information(self, self._tr("Success"), msg)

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
        action_word = self._tr("move to backup") if is_backup else self._tr("PERMANENTLY DELETE")
        active_selected = [m["mod_name"] for m in to_process if m["is_active"] and not m["is_separator"]]
        no_arch_selected = [m["mod_name"] for m in to_process if m["archive_bytes"] < 0 and not m["is_separator"]]

        warning_msg = self._tr("Are you sure you want to {} {} selected mod folder(s)?\n").format(action_word, len(to_process))
        if active_selected:
            warning_msg += self._tr("\nWARNING: {} selected mod(s) are currently ACTIVE in your load order!\n").format(len(active_selected))
        if no_arch_selected and not is_backup:
            warning_msg += self._tr("\nCAUTION: {} selected mod(s) have NO ARCHIVE in your downloads folder!\n").format(len(no_arch_selected))
        warning_msg += (
            self._tr("\nMods will be moved to MO2\\ModSizeAnalyzer_Backup.")
            if is_backup
            else self._tr("\nThis action CANNOT be undone!")
        )

        reply = QMessageBox.question(
            self,
            self._tr("Confirm Mod Removal"),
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
            QMessageBox.warning(self, self._tr("Completed with Errors"), "\n".join(errors[:10]))
        else:
            msg = (
                self._tr("Moved {} mod(s) to:\n{}").format(processed, backup_root)
                if is_backup
                else self._tr("Successfully deleted {} mod(s)!").format(processed)
            )
            QMessageBox.information(self, self._tr("Success"), msg)

    # =========================================================================
    # SEKME 2 METODLARI (ORPHANED DOWNLOADS CLEANER)
    # =========================================================================
    def _collect_installed_archive_names(self) -> set:
        used_names = set()
        used_paths = set()
        mods_dir = self._organizer.modsPath()
        downloads_dir = self._organizer.downloadsPath()

        if not mods_dir or not os.path.isdir(mods_dir):
            return used_names, used_paths

        for mod_name in os.listdir(mods_dir):
            meta_path = os.path.join(mods_dir, mod_name, "meta.ini")
            if not os.path.isfile(meta_path):
                continue
            cfg = configparser.ConfigParser(interpolation=None)
            try:
                cfg.read(meta_path, encoding="utf-8")
            except Exception:
                try:
                    cfg.read(meta_path, encoding="latin-1")
                except Exception:
                    continue
            if cfg.has_section("General"):
                inst_file = cfg.get("General", "installationFile", fallback="").strip()
                if inst_file:
                    used_names.add(os.path.basename(inst_file).lower())
                    cand = inst_file if os.path.isabs(inst_file) else os.path.join(downloads_dir, os.path.basename(inst_file))
                    used_paths.add(os.path.normcase(os.path.abspath(cand)))

        return used_names, used_paths

    def _scan_orphaned_downloads(self):
        downloads_dir = self._organizer.downloadsPath()
        if not downloads_dir or not os.path.isdir(downloads_dir):
            QMessageBox.warning(self, self._tr("Invalid Folder"), self._tr("Downloads folder does not exist."))
            return

        self.d_scan_btn.setEnabled(False)
        self.d_scan_btn.setText(self._tr("Scanning..."))
        QApplication.processEvents()

        used_names, used_paths = self._collect_installed_archive_names()
        self._orphan_downloads.clear()

        for entry in os.scandir(downloads_dir):
            if not entry.is_file(follow_symlinks=False):
                continue
            fname = entry.name
            ext = os.path.splitext(fname)[1].lower()
            if ext not in ARCHIVE_EXTENSIONS:
                continue

            full_path = entry.path
            norm_path = os.path.normcase(os.path.abspath(full_path))
            if fname.lower() in used_names or norm_path in used_paths:
                continue

            try:
                size_bytes = entry.stat(follow_symlinks=False).st_size
            except OSError:
                size_bytes = 0

            self._orphan_downloads.append({
                "filename": fname,
                "ext": ext.upper(),
                "size_bytes": size_bytes,
                "full_path": full_path,
            })

        self._orphan_downloads.sort(key=lambda x: x["size_bytes"], reverse=True)

        self.d_table.setSortingEnabled(False)
        self.d_table.blockSignals(True)
        self.d_table.setRowCount(len(self._orphan_downloads))

        total_bytes = 0
        for row, rec in enumerate(self._orphan_downloads):
            total_bytes += rec["size_bytes"]
            chk_item = QTableWidgetItem()
            chk_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            chk_item.setCheckState(Qt.CheckState.Unchecked)
            chk_item.setData(Qt.ItemDataRole.UserRole, row)
            self.d_table.setItem(row, 0, chk_item)

            name_item = QTableWidgetItem(rec["filename"])
            name_item.setToolTip(rec["full_path"])
            self.d_table.setItem(row, 1, name_item)

            self.d_table.setItem(row, 2, QTableWidgetItem(rec["ext"]))

            size_mb = rec["size_bytes"] / (1024 * 1024)
            self.d_table.setItem(row, 3, NumericTableWidgetItem(self._fmt_num(f"{size_mb:,.2f}"), size_mb))

            path_item = QTableWidgetItem(rec["full_path"])
            path_item.setToolTip(rec["full_path"])
            self.d_table.setItem(row, 4, path_item)

        self.d_table.blockSignals(False)
        self.d_table.setSortingEnabled(True)
        self.d_table.horizontalHeader().setSortIndicator(3, Qt.SortOrder.DescendingOrder)

        has_items = len(self._orphan_downloads) > 0
        self.d_select_all_btn.setEnabled(has_items)
        self.d_deselect_all_btn.setEnabled(has_items)
        self.d_scan_btn.setText(self._tr("Rescan Downloads"))
        self.d_scan_btn.setEnabled(True)

        total_gb = total_bytes / (1024 * 1024 * 1024)
        self.d_summary_label.setText(
            self._tr("Total Orphaned Archives: {}  —  Total Size: {} GB").format(
                len(self._orphan_downloads), f"{total_gb:.2f}"
            )
        )
        self._filter_orphan_downloads(self.d_search_input.text())
        self._update_orphan_selection_status()

        if not has_items:
            self.d_summary_label.setText(self._tr("No orphaned archives found in your downloads folder!"))
            QMessageBox.information(
                self,
                self._tr("Scan Complete"),
                self._tr("Every archive in your downloads folder matches an installed mod.")
            )

    def _filter_orphan_downloads(self, text: str):
        query = text.strip().lower()
        for row in range(self.d_table.rowCount()):
            fname = self.d_table.item(row, 1).text().lower() if self.d_table.item(row, 1) else ""
            self.d_table.setRowHidden(row, query not in fname)

    def _toggle_orphan_selection(self, state: bool):
        self.d_table.blockSignals(True)
        for row in range(self.d_table.rowCount()):
            if not self.d_table.isRowHidden(row):
                item = self.d_table.item(row, 0)
                if item:
                    item.setCheckState(Qt.CheckState.Checked if state else Qt.CheckState.Unchecked)
        self.d_table.blockSignals(False)
        self._update_orphan_selection_status()

    def _update_orphan_selection_status(self):
        selected_count = 0
        selected_bytes = 0
        for row in range(self.d_table.rowCount()):
            item = self.d_table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                if idx is not None and 0 <= idx < len(self._orphan_downloads):
                    selected_count += 1
                    selected_bytes += self._orphan_downloads[idx]["size_bytes"]

        mb = selected_bytes / (1024 * 1024)
        gb = selected_bytes / (1024 * 1024 * 1024)
        self.d_selection_label.setText(self._tr("Selected: {} archives | Space to free: {} MB ({} GB)").format(
            selected_count, self._fmt_num(f"{mb:,.2f}"), f"{gb:.2f}"
        ))
        self.d_action_btn.setEnabled(selected_count > 0)

    def _on_orphan_row_double_clicked(self, row: int, _col: int):
        chk_item = self.d_table.item(row, 0)
        if not chk_item:
            return
        idx = chk_item.data(Qt.ItemDataRole.UserRole)
        if idx is not None and 0 <= idx < len(self._orphan_downloads):
            self._reveal_file_in_explorer(self._orphan_downloads[idx]["full_path"])

    def _process_orphaned_downloads(self):
        to_process = []
        for row in range(self.d_table.rowCount()):
            item = self.d_table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                idx = item.data(Qt.ItemDataRole.UserRole)
                if idx is not None and 0 <= idx < len(self._orphan_downloads):
                    to_process.append(self._orphan_downloads[idx])

        if not to_process:
            return

        is_backup = self.d_radio_backup.isChecked()
        action_word = self._tr("move to backup") if is_backup else self._tr("PERMANENTLY DELETE")

        warning_msg = self._tr(
            "Are you sure you want to {} {} archive file(s) from your downloads folder?\n\n"
            "Your installed mods in the mods folder will NOT be touched."
        ).format(action_word, len(to_process))
        warning_msg += (
            self._tr("\nArchives will be moved to MO2\\ModSizeAnalyzer_Backup\\Orphaned_Downloads.")
            if is_backup
            else self._tr("\nThis action CANNOT be undone!")
        )

        reply = QMessageBox.question(
            self,
            self._tr("Confirm Archive Cleanup"),
            warning_msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        mods_dir = self._organizer.modsPath()
        mo2_root = os.path.dirname(mods_dir)
        backup_root = os.path.join(mo2_root, "ModSizeAnalyzer_Backup", "Orphaned_Downloads")

        processed = 0
        errors = []

        for rec in to_process:
            arch_path = rec["full_path"]
            fname = rec["filename"]
            try:
                if is_backup:
                    os.makedirs(backup_root, exist_ok=True)
                    dest_path = os.path.join(backup_root, fname)
                    if os.path.exists(dest_path):
                        os.remove(dest_path)
                    shutil.move(arch_path, dest_path)
                else:
                    os.remove(arch_path)
                processed += 1
            except Exception as e:
                errors.append(f"{fname}: {str(e)}")

        self._scan_orphaned_downloads()

        if errors:
            QMessageBox.warning(self, self._tr("Completed with Errors"), "\n".join(errors[:10]))
        else:
            msg = (
                self._tr("Moved {} archive(s) to:\n{}").format(processed, backup_root)
                if is_backup
                else self._tr("Successfully deleted {} archive(s)!").format(processed)
            )
            QMessageBox.information(self, self._tr("Success"), msg)


class ModSizeAnalyzerPlugin(mobase.IPluginTool):
    def __init__(self):
        super().__init__()
        self._organizer = None
        self._parent = None
        self._dialog = None
        self._use_ru = _is_russian_locale()

    def init(self, organizer: mobase.IOrganizer):
        self._organizer = organizer
        return True

    def _tr(self, s: str) -> str:
        if self._use_ru:
            return _RU.get(s, s)
        return s

    def name(self):
        return "MO2 Mod Size Analyzer & Cleaner"

    def author(self):
        return "Sonbora"

    def description(self):
        return self._tr("Analyzes disk space used by every installed mod in MO2 (MB/GB, content type, archive size, active/disabled status) and allows safe backup, deletion, or CSV export.")

    def version(self):
        return mobase.VersionInfo(*PLUGIN_VERSION, mobase.ReleaseType.FINAL)

    def isActive(self):
        return self._organizer.pluginSetting(self.name(), "enabled")

    def settings(self):
        return [
            mobase.PluginSetting("enabled", self._tr("Enable MO2 Mod Size Analyzer & Cleaner"), True)
        ]

    def displayName(self):
        return self._tr("MO2 Mod Size Analyzer & Cleaner")

    def tooltip(self):
        return self._tr("Analyze mod disk sizes, content types, archive availability, and clean up space")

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