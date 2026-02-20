import logging
import os
import sys
import uuid
from datetime import datetime, timedelta
from typing import Optional, List

from apscheduler.schedulers.background import BackgroundScheduler
from zoneinfo import ZoneInfo
from PySide6 import QtCore, QtWidgets, QtGui

from compress_core import sanitize_path, create_zip_outputs

LOG = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class CompressWorker(QtCore.QThread):
    finished = QtCore.Signal(list)
    failed = QtCore.Signal(str)
    status = QtCore.Signal(str)

    def __init__(self, root_folders: List[str], output_dir: str, use_compression: bool):
        super().__init__()
        self.root_folders = root_folders
        self.output_dir = output_dir
        self.use_compression = use_compression

    def run(self):
        try:
            self.status.emit("Starting compression...")
            all_paths: List[str] = []
            total = len(self.root_folders)
            for idx, root in enumerate(self.root_folders, start=1):
                self.status.emit(f"[{idx}/{total}] Compressing: {root}")
                paths = create_zip_outputs(root, self.output_dir, self.use_compression)
                all_paths.extend(paths)
            self.finished.emit(all_paths)
        except Exception as exc:
            LOG.exception("Compression failed")
            self.failed.emit(str(exc))


class JobSignals(QtCore.QObject):
    status = QtCore.Signal(str, str, str)


class MainWindow(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("BIRAT Compression (Local)")
        self.setMinimumWidth(840)

        self.worker = None

        self.job_rows = {}
        self.job_signals = JobSignals()
        self.job_signals.status.connect(self.on_job_status)

        try:
            tz = datetime.now().astimezone().tzinfo or ZoneInfo("UTC")
        except Exception:
            tz = ZoneInfo("UTC")
        self.scheduler = BackgroundScheduler(timezone=tz)
        self.scheduler.start()

        central = QtWidgets.QWidget()
        central.setObjectName("centralWidget")
        main_layout = QtWidgets.QVBoxLayout(central)
        main_layout.setSpacing(14)
        main_layout.setContentsMargins(18, 16, 18, 18)

        main_layout.addWidget(self.build_header())

        main_layout.addWidget(self.build_native_tab(), 1)

        self.setCentralWidget(central)
        self.apply_styles()

    def apply_styles(self):
        # Mirror the web UI design language via Qt stylesheets.
        self.setStyleSheet(
            """
            #centralWidget {
                background: #f8fafc;
            }

            QTabWidget::pane {
                border: 1px solid #f3f4f6;
                border-radius: 12px;
                background: #ffffff;
                padding: 12px;
            }

            QTabBar::tab {
                background: transparent;
                color: #6b7280;
                padding: 10px 18px;
                margin-right: 6px;
                border-bottom: 3px solid transparent;
                font-weight: 600;
                font-size: 13px;
            }

            QTabBar::tab:selected {
                color: #8c1515;
                border-bottom-color: #8c1515;
            }

            QTabBar::tab:hover:!selected {
                color: #8c1515;
                background: #f1f5f9;
                border-radius: 8px;
            }

            QFrame#headerFrame {
                background: transparent;
                border-bottom: 2px solid #f3f4f6;
            }

            QLabel#brandTitle {
                color: #8c1515;
                font-size: 26px;
                font-weight: 700;
            }

            QLabel#brandSubtitle {
                color: #6b7280;
                font-size: 13px;
                font-weight: 400;
            }

            QFrame#card {
                background: #ffffff;
                border: 1px solid #f3f4f6;
                border-radius: 12px;
            }

            QLabel#cardTitle {
                color: #111827;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#cardHint {
                color: #6b7280;
                font-size: 12px;
            }

            QLabel#fieldLabel {
                color: #111827;
                font-size: 13px;
                font-weight: 600;
            }

            QLineEdit, QDateTimeEdit {
                border: 2px solid #e5e7eb;
                border-radius: 10px;
                padding: 10px 12px;
                background: #ffffff;
                selection-background-color: #8c1515;
                font-size: 13px;
            }

            QLineEdit:focus, QDateTimeEdit:focus {
                border-color: #8c1515;
            }

            QPushButton {
                border: 0;
                border-radius: 10px;
                padding: 10px 16px;
                font-weight: 600;
                font-size: 13px;
            }

            QPushButton#browseButton {
                background: #f1f5f9;
                border: 2px solid #e5e7eb;
                color: #111827;
            }

            QPushButton#browseButton:hover {
                background: #ffffff;
                border-color: #8c1515;
                color: #8c1515;
            }

            QPushButton#scheduleButton {
                background: #8c1515;
                color: #ffffff;
            }

            QPushButton#scheduleButton:hover {
                background: #b31b1b;
            }

            QPushButton#runButton {
                color: #ffffff;
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #b31b1b, stop: 1 #8c1515
                );
            }

            QPushButton#runButton:hover {
                background: qlineargradient(
                    x1: 0, y1: 0, x2: 1, y2: 1,
                    stop: 0 #8c1515, stop: 1 #6b0f0f
                );
            }

            QCheckBox {
                spacing: 8px;
                font-weight: 600;
                color: #111827;
                font-size: 13px;
            }

            QListWidget {
                border: 2px solid #e5e7eb;
                border-radius: 10px;
                padding: 6px;
                background: #ffffff;
                font-size: 13px;
            }

            QListWidget::item {
                padding: 6px 8px;
                border-radius: 8px;
            }

            QListWidget::item:selected {
                background: #fef2f2;
                color: #8c1515;
            }

            QCalendarWidget {
                background: #ffffff;
                border: 2px solid #e5e7eb;
                border-radius: 10px;
            }

            QCalendarWidget QWidget {
                background: #ffffff;
            }

            QCalendarWidget QToolButton {
                color: #111827;
                font-weight: 600;
                border: 0;
                margin: 4px;
                padding: 6px 8px;
                border-radius: 8px;
            }

            QCalendarWidget QToolButton:hover {
                background: #f1f5f9;
                color: #8c1515;
            }

            QCalendarWidget QAbstractItemView {
                selection-background-color: #8c1515;
                selection-color: #ffffff;
                outline: none;
            }

            QTableWidget {
                background: #ffffff;
                border: 1px solid #f3f4f6;
                border-radius: 12px;
                gridline-color: #f3f4f6;
                font-size: 13px;
                selection-background-color: #fef2f2;
                selection-color: #111827;
            }

            QHeaderView::section {
                background: #f1f5f9;
                color: #4b5563;
                padding: 10px;
                border: 0;
                border-bottom: 2px solid #e5e7eb;
                font-weight: 700;
                font-size: 12px;
                text-transform: uppercase;
            }

            QPlainTextEdit {
                background: #0f172a;
                color: #e5e7eb;
                border-radius: 12px;
                padding: 12px;
                font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
                font-size: 12px;
            }
            """
        )

    def build_header(self):
        frame = QtWidgets.QFrame()
        frame.setObjectName("headerFrame")
        layout = QtWidgets.QHBoxLayout(frame)
        layout.setContentsMargins(4, 0, 4, 16)
        layout.setSpacing(16)

        logo_label = QtWidgets.QLabel()
        logo_label.setObjectName("brandLogo")
        logo_label.setFixedHeight(56)
        logo_label.setMinimumWidth(56)
        logo_label.setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter)

        logo_path = os.path.join(os.path.dirname(__file__), "top_logo.png")
        if os.path.exists(logo_path):
            pixmap = QtGui.QPixmap(logo_path)
            if not pixmap.isNull():
                logo_label.setPixmap(
                    pixmap.scaledToHeight(56, QtCore.Qt.SmoothTransformation)
                )

        brand_col = QtWidgets.QVBoxLayout()
        brand_col.setSpacing(2)

        title = QtWidgets.QLabel("Stanford BIRAT — DICOM Compression")
        title.setObjectName("brandTitle")
        subtitle = QtWidgets.QLabel("Compress, archive, and manage DICOM studies efficiently")
        subtitle.setObjectName("brandSubtitle")

        brand_col.addWidget(title)
        brand_col.addWidget(subtitle)

        layout.addWidget(logo_label, 0)
        layout.addLayout(brand_col, 1)

        return frame

    def create_card(self, title: str, hint: Optional[str] = None):
        card = QtWidgets.QFrame()
        card.setObjectName("card")
        layout = QtWidgets.QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        title_label = QtWidgets.QLabel(title)
        title_label.setObjectName("cardTitle")
        layout.addWidget(title_label)

        if hint:
            hint_label = QtWidgets.QLabel(hint)
            hint_label.setObjectName("cardHint")
            hint_label.setWordWrap(True)
            layout.addWidget(hint_label)

        return card, layout

    def build_native_tab(self):
        widget = QtWidgets.QWidget()
        outer_layout = QtWidgets.QVBoxLayout(widget)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)

        inner = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(inner)
        layout.setSpacing(12)
        layout.setContentsMargins(4, 4, 4, 4)

        self.root_input = QtWidgets.QLineEdit()
        self.output_input = QtWidgets.QLineEdit()
        self.root_input.setPlaceholderText("Select the source study folder")
        self.output_input.setPlaceholderText("Select where ZIP files should be saved")

        source_card, source_layout = self.create_card(
            "Source Files / Folders",
            "Add one or more local files or folders. Each item will be zipped into the output directory.",
        )
        source_row = QtWidgets.QHBoxLayout()
        source_row.setSpacing(10)
        source_row.addWidget(self.root_input, 1)
        add_typed_button = QtWidgets.QPushButton("Add Path")
        add_typed_button.setObjectName("browseButton")
        add_typed_button.clicked.connect(self.add_typed_source)
        source_row.addWidget(add_typed_button, 0)
        source_layout.addLayout(source_row)

        self.sources_list = QtWidgets.QListWidget()
        self.sources_list.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
        self.sources_list.setMinimumHeight(110)
        source_layout.addWidget(self.sources_list)

        source_actions = QtWidgets.QHBoxLayout()
        source_actions.setSpacing(8)

        add_files_button = QtWidgets.QPushButton("Add Files")
        add_files_button.setObjectName("browseButton")
        add_files_button.clicked.connect(self.add_source_files)
        source_actions.addWidget(add_files_button)

        add_folder_button = QtWidgets.QPushButton("Add Folder")
        add_folder_button.setObjectName("browseButton")
        add_folder_button.clicked.connect(self.add_source_folder)
        source_actions.addWidget(add_folder_button)

        remove_button = QtWidgets.QPushButton("Remove Selected")
        remove_button.setObjectName("browseButton")
        remove_button.clicked.connect(self.remove_selected_sources)
        source_actions.addWidget(remove_button)

        clear_button = QtWidgets.QPushButton("Clear")
        clear_button.setObjectName("browseButton")
        clear_button.clicked.connect(self.clear_sources)
        source_actions.addWidget(clear_button)

        source_actions.addStretch(1)
        source_layout.addLayout(source_actions)
        layout.addWidget(source_card)

        output_card, output_layout = self.create_card(
            "Output Folder",
            "ZIP archives will be created here. Existing files with the same names will be replaced.",
        )
        output_row = QtWidgets.QHBoxLayout()
        output_row.setSpacing(10)
        output_row.addWidget(self.output_input, 1)
        output_browse = QtWidgets.QPushButton("Browse")
        output_browse.setObjectName("browseButton")
        output_browse.clicked.connect(lambda: self.pick_folder(self.output_input))
        output_row.addWidget(output_browse, 0)
        output_layout.addLayout(output_row)
        layout.addWidget(output_card)

        options_card, options_layout = self.create_card(
            "Compression Options",
            "Compression is enabled by default for smaller ZIPs. Disable only if you need faster output.",
        )
        self.compress_checkbox = QtWidgets.QCheckBox("Enable compression (slower, smaller files)")
        self.compress_checkbox.setChecked(True)
        options_layout.addWidget(self.compress_checkbox)
        layout.addWidget(options_card)

        schedule_card, schedule_layout = self.create_card(
            "Scheduling",
            "Turn scheduling on, pick a time, or use a quick preset. Run Now is always available.",
        )
        self.schedule_enabled = QtWidgets.QCheckBox("Enable scheduling")
        self.schedule_enabled.setChecked(True)
        self.schedule_enabled.stateChanged.connect(self.on_schedule_toggle)
        schedule_layout.addWidget(self.schedule_enabled)

        schedule_label = QtWidgets.QLabel("Scheduled run time")
        schedule_label.setObjectName("fieldLabel")
        schedule_layout.addWidget(schedule_label)

        schedule_row = QtWidgets.QHBoxLayout()
        schedule_row.setSpacing(8)
        self.schedule_time = QtWidgets.QDateTimeEdit()
        self.schedule_time.setCalendarPopup(True)
        self.schedule_time.setDateTime(QtCore.QDateTime.currentDateTime().addSecs(300))
        self.schedule_time.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        schedule_row.addWidget(self.schedule_time, 1)

        self.schedule_button = QtWidgets.QPushButton("Schedule Job")
        self.schedule_button.setObjectName("scheduleButton")
        self.schedule_button.clicked.connect(self.schedule_compression)
        schedule_row.addWidget(self.schedule_button)
        schedule_layout.addLayout(schedule_row)

        presets_row = QtWidgets.QHBoxLayout()
        presets_row.setSpacing(6)
        presets_label = QtWidgets.QLabel("Quick presets:")
        presets_label.setObjectName("cardHint")
        presets_row.addWidget(presets_label)

        preset_5m = QtWidgets.QPushButton("+5 min")
        preset_5m.setObjectName("browseButton")
        preset_5m.clicked.connect(lambda: self.set_schedule_offset(5))
        presets_row.addWidget(preset_5m)

        preset_30m = QtWidgets.QPushButton("+30 min")
        preset_30m.setObjectName("browseButton")
        preset_30m.clicked.connect(lambda: self.set_schedule_offset(30))
        presets_row.addWidget(preset_30m)

        preset_1h = QtWidgets.QPushButton("+1 hour")
        preset_1h.setObjectName("browseButton")
        preset_1h.clicked.connect(lambda: self.set_schedule_offset(60))
        presets_row.addWidget(preset_1h)

        preset_tomorrow = QtWidgets.QPushButton("Tomorrow 9:00")
        preset_tomorrow.setObjectName("browseButton")
        preset_tomorrow.clicked.connect(self.set_schedule_tomorrow_morning)
        presets_row.addWidget(preset_tomorrow)

        presets_row.addStretch(1)
        schedule_layout.addLayout(presets_row)

        tz_name = datetime.now().astimezone().tzname() or "local"
        tz_label = QtWidgets.QLabel(f"Timezone: {tz_name}")
        tz_label.setObjectName("cardHint")
        schedule_layout.addWidget(tz_label)

        self.schedule_preset_buttons = [
            preset_5m,
            preset_30m,
            preset_1h,
            preset_tomorrow,
        ]
        self.on_schedule_toggle(self.schedule_enabled.checkState())

        action_row = QtWidgets.QHBoxLayout()
        action_row.setSpacing(10)
        self.run_button = QtWidgets.QPushButton("Compress Now")
        self.run_button.setObjectName("runButton")
        self.run_button.clicked.connect(self.run_compression)
        action_row.addWidget(self.run_button)
        action_row.addStretch(1)
        schedule_layout.addLayout(action_row)
        layout.addWidget(schedule_card)

        self.jobs_table = QtWidgets.QTableWidget(0, 3)
        self.jobs_table.setHorizontalHeaderLabels(["Job ID", "Run Time", "Status"])
        self.jobs_table.horizontalHeader().setStretchLastSection(True)
        self.jobs_table.setEditTriggers(QtWidgets.QTableWidget.NoEditTriggers)
        self.jobs_table.setAlternatingRowColors(False)
        self.jobs_table.verticalHeader().setVisible(False)
        self.jobs_table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.jobs_table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        jobs_card, jobs_layout = self.create_card(
            "Scheduled Jobs",
            "Track scheduled runs here. Status colors match the web UI.",
        )
        jobs_layout.addWidget(self.jobs_table)
        layout.addWidget(jobs_card, 1)

        self.log_output = QtWidgets.QPlainTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(140)
        log_card, log_layout = self.create_card(
            "Activity Log",
            "Live updates from compression and scheduled jobs.",
        )
        log_layout.addWidget(self.log_output)
        layout.addWidget(log_card)

        layout.addStretch(1)

        scroll.setWidget(inner)
        outer_layout.addWidget(scroll)
        return widget

    def pick_folder(self, target_input: QtWidgets.QLineEdit):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Folder")
        if folder:
            target_input.setText(folder)

    def add_source_files(self):
        files, _ = QtWidgets.QFileDialog.getOpenFileNames(
            self,
            "Select Files",
            "",
            "All files (*)",
        )
        self.add_source_paths(files)

    def add_source_folder(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, "Select Source Folder")
        if folder:
            self.add_source_paths([folder])

    def add_typed_source(self):
        path = sanitize_path(self.root_input.text())
        if not path:
            return
        self.add_source_paths([path])
        self.root_input.clear()

    def add_source_paths(self, paths: List[str]):
        existing = {self.sources_list.item(i).text() for i in range(self.sources_list.count())}
        for p in paths:
            sp = sanitize_path(p)
            if not sp or sp in existing:
                continue
            self.sources_list.addItem(sp)
            existing.add(sp)

    def remove_selected_sources(self):
        for item in self.sources_list.selectedItems():
            row = self.sources_list.row(item)
            self.sources_list.takeItem(row)

    def clear_sources(self):
        self.sources_list.clear()

    def get_source_paths(self) -> List[str]:
        paths = [self.sources_list.item(i).text() for i in range(self.sources_list.count())]
        # Also accept a manually typed path if it was not explicitly added yet.
        typed = sanitize_path(self.root_input.text())
        if typed and typed not in paths:
            paths.append(typed)
        return paths

    def get_selected_or_all_sources(self) -> List[str]:
        selected = [item.text() for item in self.sources_list.selectedItems()]
        if selected:
            return selected
        return self.get_source_paths()

    def on_schedule_toggle(self, state: int):
        enabled = state == QtCore.Qt.Checked
        self.schedule_time.setEnabled(enabled)
        self.schedule_button.setEnabled(enabled)
        for btn in getattr(self, "schedule_preset_buttons", []):
            btn.setEnabled(enabled)

    def set_schedule_offset(self, minutes: int):
        dt = QtCore.QDateTime.currentDateTime().addSecs(minutes * 60)
        self.schedule_time.setDateTime(dt)
        self.schedule_enabled.setChecked(True)

    def set_schedule_tomorrow_morning(self):
        dt = QtCore.QDateTime.currentDateTime().addDays(1)
        dt.setTime(QtCore.QTime(9, 0, 0))
        self.schedule_time.setDateTime(dt)
        self.schedule_enabled.setChecked(True)

    def log(self, message: str):
        self.log_output.appendPlainText(message)

    def validate_inputs(self):
        roots = self.get_source_paths()
        output = sanitize_path(self.output_input.text())

        if not roots:
            QtWidgets.QMessageBox.warning(
                self,
                "Invalid Source",
                "Please add at least one valid source file or folder.",
            )
            return None, None

        invalid = [p for p in roots if not os.path.exists(p)]
        if invalid:
            QtWidgets.QMessageBox.warning(
                self,
                "Invalid Source",
                f"These paths do not exist:\n- " + "\n- ".join(invalid[:6]),
            )
            return None, None

        if not output:
            QtWidgets.QMessageBox.warning(self, "Invalid Output", "Please select an output folder.")
            return None, None

        return roots, output

    def run_compression(self):
        roots, output = self.validate_inputs()
        if not roots:
            return
        roots = self.get_selected_or_all_sources()
        if not roots:
            return

        self.run_button.setEnabled(False)
        self.log_output.clear()
        self.log(f"Compressing {len(roots)} source(s)...")

        self.worker = CompressWorker(roots, output, self.compress_checkbox.isChecked())
        self.worker.status.connect(self.log)
        self.worker.finished.connect(self.on_finished)
        self.worker.failed.connect(self.on_failed)
        self.worker.start()

    def schedule_compression(self):
        roots, output = self.validate_inputs()
        if not roots:
            return
        roots = self.get_selected_or_all_sources()
        if not roots:
            return
        if not getattr(self, "schedule_enabled", None) or not self.schedule_enabled.isChecked():
            QtWidgets.QMessageBox.information(
                self,
                "Scheduling Disabled",
                "Enable scheduling or use 'Compress Now' to run immediately.",
            )
            return

        run_at = self.schedule_time.dateTime().toPython()
        now = datetime.now(run_at.tzinfo) if run_at.tzinfo else datetime.now()
        if run_at <= now:
            run_at = now + timedelta(seconds=1)
            self.log("Selected time already passed; scheduling for now.")

        job_id = uuid.uuid4().hex[:8]
        self.scheduler.add_job(
            self.run_scheduled_job,
            "date",
            run_date=run_at,
            args=[job_id, roots, output, self.compress_checkbox.isChecked()],
            id=job_id,
        )
        self.add_job_row(job_id, run_at, "scheduled")
        self.log(f"Scheduled job {job_id} ({len(roots)} source(s)) at {run_at.isoformat()}")

    def run_scheduled_job(self, job_id: str, roots: List[str], output: str, use_compression: bool):
        self.job_signals.status.emit(job_id, "running", "")
        try:
            for idx, root in enumerate(roots, start=1):
                LOG.info("Scheduled job %s [%d/%d]: %s", job_id, idx, len(roots), root)
                create_zip_outputs(root, output, use_compression)
            self.job_signals.status.emit(job_id, "success", "Completed successfully")
        except Exception as exc:
            LOG.exception("Scheduled job failed")
            self.job_signals.status.emit(job_id, "failed", str(exc))

    def add_job_row(self, job_id: str, run_at: datetime, status: str):
        row = self.jobs_table.rowCount()
        self.jobs_table.insertRow(row)
        self.jobs_table.setItem(row, 0, QtWidgets.QTableWidgetItem(job_id))
        self.jobs_table.setItem(row, 1, QtWidgets.QTableWidgetItem(run_at.strftime("%Y-%m-%d %H:%M:%S")))
        self.jobs_table.setItem(row, 2, QtWidgets.QTableWidgetItem(status))
        self.job_rows[job_id] = row
        self.style_job_row(row, status)

    def style_job_row(self, row: int, status: str):
        status_colors = {
            "scheduled": QtGui.QColor("#f1f5f9"),
            "running": QtGui.QColor("#fef3c7"),
            "success": QtGui.QColor("#d1fae5"),
            "failed": QtGui.QColor("#fee2e2"),
        }
        bg = status_colors.get(status)
        if bg is None:
            return
        for col in range(self.jobs_table.columnCount()):
            item = self.jobs_table.item(row, col)
            if item is not None:
                item.setData(QtCore.Qt.BackgroundRole, bg)

    def on_job_status(self, job_id: str, status: str, message: str):
        row = self.job_rows.get(job_id)
        if row is not None:
            self.jobs_table.item(row, 2).setText(status)
            self.style_job_row(row, status)
        if message:
            self.log(f"{job_id}: {status} - {message}")
        else:
            self.log(f"{job_id}: {status}")

    def on_finished(self, zip_paths):
        self.run_button.setEnabled(True)
        if zip_paths:
            self.log("Done:")
            for path in zip_paths:
                self.log(f"- {path}")
        else:
            self.log("Done (no files created).")

    def on_failed(self, error_message: str):
        self.run_button.setEnabled(True)
        self.log(f"Failed: {error_message}")
        QtWidgets.QMessageBox.critical(self, "Compression Failed", error_message)


def main():
    app = QtWidgets.QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
