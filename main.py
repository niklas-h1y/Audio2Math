"""Launch the Audio2Math desktop application."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pyqtgraph as pg
from pyqtgraph.exporters import ImageExporter
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
    QPushButton, QTabWidget, QVBoxLayout, QWidget, QDialog, QFormLayout,
    QSpinBox, QDialogButtonBox
)

from audio2math import __version__
from audio2math.analysis import AudioData, dominant_frequencies, load_audio
from audio2math.viewer import PlotViewer, RawDataViewer


STYLESHEET = """
QMainWindow, QWidget { background: #0b1120; color: #e2e8f0; font-family: 'Segoe UI', sans-serif; font-size: 13px; }
QWidget#Sidebar { background: #111827; border-right: 1px solid #263244; }
QLabel#Brand { color: #f8fafc; font-size: 20px; font-weight: 700; padding: 8px 4px 18px; }
QLabel#Section { color: #64748b; font-size: 10px; font-weight: 700; padding: 12px 8px 4px; }
QLabel#Inspector { background: #111827; border: 1px solid #263244; border-radius: 8px; padding: 12px; color: #cbd5e1; }
QPushButton { background: #1e293b; color: #cbd5e1; border: 1px solid #334155; border-radius: 6px; padding: 9px 10px; text-align: left; }
QPushButton:hover { background: #263449; border-color: #38bdf8; }
QPushButton:checked, QPushButton#Primary { background: #075985; color: white; border-color: #0284c7; }
QTabWidget::pane { border: 1px solid #263244; border-radius: 8px; background: #111827; }
QTabBar::tab { background: #111827; color: #94a3b8; padding: 10px 18px; border: 0; }
QTabBar::tab:selected { color: #38bdf8; border-bottom: 2px solid #38bdf8; }
QTableWidget { background: #111827; alternate-background-color: #172235; gridline-color: #263244; border: 0; }
QHeaderView::section { background: #1e293b; color: #cbd5e1; padding: 7px; border: 0; }
QMenuBar, QMenu { background: #111827; color: #e2e8f0; }
QMenu::item:selected { background: #075985; }
"""


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Audio2Math Settings")
        self.setMinimumWidth(340)
        layout = QFormLayout(self)
        self.rows = QSpinBox()
        self.rows.setRange(500, 20000)
        self.rows.setValue(5000)
        layout.addRow("Maximum raw-data preview rows", self.rows)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)


class Audio2MathWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.audio: AudioData | None = None
        self.setWindowTitle("Audio2Math")
        self.resize(1240, 800)
        self.setMinimumSize(900, 600)
        self._build_menu()
        self._build_ui()
        self.setStyleSheet(STYLESHEET)

    def _build_menu(self):
        file_menu = self.menuBar().addMenu("File")
        open_action = QAction("Open Audio…", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_audio)
        file_menu.addAction(open_action)
        file_menu.addSeparator()
        for label, callback in (
            ("Export Plot as PNG…", self.export_png),
            ("Export Samples as CSV…", self.export_csv),
            ("Export Analysis as JSON…", self.export_json),
        ):
            action = QAction(label, self)
            action.triggered.connect(callback)
            file_menu.addAction(action)
        file_menu.addSeparator()
        quit_action = QAction("Quit", self)
        quit_action.setShortcut("Ctrl+Q")
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

    def _build_ui(self):
        root = QWidget()
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 18, 14, 16)
        side.setSpacing(7)
        brand = QLabel("Audio2Math")
        brand.setObjectName("Brand")
        side.addWidget(brand)
        side.addWidget(self._section("FILE"))
        self.file_label = QLabel("No audio loaded")
        self.file_label.setWordWrap(True)
        self.file_label.setStyleSheet("color:#94a3b8; padding:4px 8px;")
        side.addWidget(self.file_label)
        open_button = QPushButton("＋  Open MP3 / Audio")
        open_button.setObjectName("Primary")
        open_button.clicked.connect(self.open_audio)
        side.addWidget(open_button)
        side.addWidget(self._section("ANALYSIS"))
        self.view_buttons = {}
        for name in ("Waveform", "Functions", "Spectrum", "Spectrogram", "Raw Data"):
            button = QPushButton("›  " + name)
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, n=name: self.select_view(n))
            side.addWidget(button)
            self.view_buttons[name] = button
        side.addStretch(1)
        side.addWidget(self._section("EXPORT"))
        for label, callback in (("PNG  ·  Plot", self.export_png),
                                ("CSV  ·  Samples", self.export_csv),
                                ("JSON ·  Analysis", self.export_json)):
            button = QPushButton(label)
            button.clicked.connect(callback)
            side.addWidget(button)

        content = QWidget()
        main = QVBoxLayout(content)
        main.setContentsMargins(22, 18, 22, 18)
        main.setSpacing(12)
        top = QHBoxLayout()
        heading = QLabel("AUDIO ANALYSIS")
        heading.setStyleSheet("font-size:11px; font-weight:700; color:#94a3b8; letter-spacing:1px;")
        top.addWidget(heading)
        top.addStretch(1)
        settings = QPushButton("⚙  Settings")
        settings.clicked.connect(self.show_settings)
        top.addWidget(settings)
        main.addLayout(top)

        self.tabs = QTabWidget()
        self.plot_views = {}
        for tab_name, plot_mode in (("Waveform", "Waveform"), ("Fourier", "Spectrum"),
                                    ("FFT", "Spectrum"), ("Spectrogram", "Spectrogram")):
            viewer = PlotViewer()
            viewer.set_mode(plot_mode)
            viewer.point_selected.connect(self._show_point)
            self.plot_views[tab_name] = viewer
            self.tabs.addTab(viewer, tab_name)
        self.plot_view = self.plot_views["Waveform"]
        self.raw_view = RawDataViewer()
        self.tabs.addTab(self.raw_view, "Raw Data")
        self.tabs.currentChanged.connect(self._tab_changed)
        main.addWidget(self.tabs, 1)

        self.inspector = QLabel(
            "MATHEMATICAL INSPECTOR     ·     Open an audio file to inspect its signal."
        )
        self.inspector.setObjectName("Inspector")
        self.inspector.setMinimumHeight(78)
        self.inspector.setWordWrap(True)
        main.addWidget(self.inspector)

        outer.addWidget(sidebar)
        outer.addWidget(content, 1)
        self.setCentralWidget(root)
        self.select_view("Waveform")

    @staticmethod
    def _section(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("Section")
        return label

    def open_audio(self):
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open audio file", "",
            "Audio files (*.mp3 *.wav *.flac *.ogg *.m4a *.aac *.aiff);;All files (*)"
        )
        if not filename:
            return
        QApplication.setOverrideCursor(__import__("PySide6.QtCore", fromlist=["Qt"]).Qt.CursorShape.WaitCursor)
        try:
            self.audio = load_audio(filename)
            self.file_label.setText(Path(filename).name)
            for viewer in self.plot_views.values():
                viewer.set_audio(self.audio)
            self.raw_view.set_audio(self.audio)
            self._update_summary()
            self.statusBar().showMessage(f"Loaded {Path(filename).name}", 5000)
        except Exception as exc:
            QMessageBox.critical(self, "Could not open audio", str(exc))
        finally:
            QApplication.restoreOverrideCursor()

    def select_view(self, name: str):
        for key, button in self.view_buttons.items():
            button.setChecked(key == name)
        mapping = {"Waveform": 0, "Functions": 0, "Spectrum": 1,
                   "Spectrogram": 3, "Raw Data": 4}
        index = mapping[name]
        self.tabs.setCurrentIndex(index)
        if name == "Functions":
            self.inspector.setText(
                "FUNCTION VIEW     ·     The decoded signal is represented by the discrete function "
                "x[n], with sample time tₙ = n / fₛ. Click the waveform to inspect a sample."
            )
        elif name == "Spectrum":
            self.inspector.setText("FREQUENCY SPECTRUM     ·     FFT magnitude plotted against frequency.")
        elif name == "Spectrogram":
            self.inspector.setText("SPECTROGRAM     ·     Short-time Fourier transform magnitude over time and frequency.")
        elif name == "Raw Data":
            self.inspector.setText("RAW SAMPLES     ·     A preview of the decoded sample index, time and amplitude.")
        else:
            self._update_summary()

    def _tab_changed(self, index: int):
        names = ["Waveform", "Fourier", "FFT", "Spectrogram", "Raw Data"]
        name = names[index]
        self.view_buttons["Spectrum"].setChecked(index in (1, 2))
        self.view_buttons["Spectrogram"].setChecked(index == 3)
        self.view_buttons["Raw Data"].setChecked(index == 4)
        self.view_buttons["Waveform"].setChecked(index == 0)

    def _show_point(self, time_value: float, amplitude: float):
        if self.audio is None:
            return
        sample = round(time_value * self.audio.sample_rate)
        self.inspector.setText(
            f"SELECTED SAMPLE     ·     n = {sample:,}     |     t = {time_value:.6f} s"
            f"     |     x[n] = {amplitude:+.8f}     |     fₛ = {self.audio.sample_rate:,} Hz"
        )

    def _update_summary(self):
        if self.audio is None:
            return
        a = self.audio
        self.inspector.setText(
            f"SIGNAL SUMMARY     ·     {a.sample_rate:,} Hz  |  {len(a.samples):,} samples"
            f"  |  {a.duration:.2f} s  |  peak {a.peak:.4f}  |  RMS {a.rms:.4f}"
            "     ·     Click the waveform to inspect a point."
        )

    def export_png(self):
        if self.audio is None or self.tabs.currentIndex() == 4:
            QMessageBox.information(self, "Nothing to export", "Load audio and select a plot first.")
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Export plot", "audio2math-plot.png", "PNG image (*.png)")
        if not filename:
            return
        try:
            names = ["Waveform", "Fourier", "FFT", "Spectrogram"]
            current_view = self.plot_views[names[self.tabs.currentIndex()]]
            exporter = ImageExporter(current_view.plot.plotItem)
            exporter.export(filename)
            self.statusBar().showMessage(f"Saved {filename}", 5000)
        except Exception as exc:
            QMessageBox.critical(self, "Export failed", str(exc))

    def export_csv(self):
        if self.audio is None:
            QMessageBox.information(self, "No audio", "Load an audio file first.")
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Export samples", "audio2math-samples.csv", "CSV (*.csv)")
        if not filename:
            return
        with open(filename, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["sample", "time_seconds", "amplitude"])
            for index, value in enumerate(self.audio.samples):
                writer.writerow([index, index / self.audio.sample_rate, float(value)])
        self.statusBar().showMessage(f"Exported {len(self.audio.samples):,} samples", 5000)

    def export_json(self):
        if self.audio is None:
            QMessageBox.information(self, "No audio", "Load an audio file first.")
            return
        filename, _ = QFileDialog.getSaveFileName(self, "Export analysis", "audio2math-analysis.json", "JSON (*.json)")
        if not filename:
            return
        a = self.audio
        data = {
            "file": a.path.name, "sample_rate": a.sample_rate,
            "sample_count": len(a.samples), "duration_seconds": a.duration,
            "peak_amplitude": a.peak, "rms_amplitude": a.rms,
            "dominant_frequencies_hz": [
                {"frequency": f, "magnitude": m} for f, m in dominant_frequencies(a)
            ],
            "samples": [
                {"sample": i, "time_seconds": i / a.sample_rate, "amplitude": float(v)}
                for i, v in enumerate(a.samples)
            ],
        }
        with open(filename, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2)
        self.statusBar().showMessage(f"Saved {filename}", 5000)

    def show_settings(self):
        dialog = SettingsDialog(self)
        dialog.exec()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Audio2Math")
    app.setApplicationVersion(__version__)
    window = Audio2MathWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
