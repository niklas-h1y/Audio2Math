"""Interactive PyQtGraph viewers used by the desktop interface."""
from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Signal
from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from .analysis import AudioData, dominant_frequencies, frequency_spectrum, spectrogram


class PlotViewer(QWidget):
    point_selected = Signal(float, float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.audio: AudioData | None = None
        self.mode = "Waveform"
        self.plot = pg.PlotWidget()
        self.plot.setBackground("#111827")
        self.plot.showGrid(x=True, y=True, alpha=0.22)
        self.plot.getAxis("left").setTextPen("#cbd5e1")
        self.plot.getAxis("bottom").setTextPen("#cbd5e1")
        self.plot.getAxis("left").setPen("#64748b")
        self.plot.getAxis("bottom").setPen("#64748b")
        self.plot.scene().sigMouseClicked.connect(self._on_click)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.plot)

    def set_audio(self, audio: AudioData | None):
        self.audio = audio
        self.render()

    def set_mode(self, mode: str):
        self.mode = mode
        self.render()

    def render(self):
        self.plot.clear()
        if self.audio is None:
            self.plot.setTitle("Open an audio file to begin", color="#94a3b8")
            self.plot.setLabel("bottom", "Time", units="s")
            self.plot.setLabel("left", "Amplitude")
            return

        audio = self.audio
        if self.mode == "Waveform":
            self.plot.setTitle("WAVEFORM · amplitude over time", color="#e2e8f0")
            self.plot.setLabel("bottom", "Time", units="s")
            self.plot.setLabel("left", "Amplitude")
            self.plot.plot(
                audio.times, audio.samples, pen=pg.mkPen("#38bdf8", width=1.15),
                downsample=4, autoDownsample=True, clipToView=True
            )
            self.plot.setYRange(-1.05, 1.05, padding=0)
        elif self.mode in ("Fourier", "FFT", "Spectrum"):
            self.plot.setTitle("FOURIER TRANSFORM · frequency spectrum", color="#e2e8f0")
            self.plot.setLabel("bottom", "Frequency", units="Hz")
            self.plot.setLabel("left", "Magnitude")
            freq, mag = frequency_spectrum(audio)
            self.plot.plot(freq, mag, pen=pg.mkPen("#a78bfa", width=1.4))
            self.plot.setXRange(0, audio.sample_rate / 2, padding=0)
            peaks = dominant_frequencies(audio)
            if peaks:
                scatter = pg.ScatterPlotItem(
                    x=[p[0] for p in peaks], y=[p[1] for p in peaks],
                    size=8, brush="#fbbf24", pen=None
                )
                self.plot.addItem(scatter)
        elif self.mode == "Spectrogram":
            self.plot.setTitle("SPECTROGRAM · frequency over time", color="#e2e8f0")
            self.plot.setLabel("bottom", "Time", units="s")
            self.plot.setLabel("left", "Frequency", units="Hz")
            _, times, db = spectrogram(audio)
            image = pg.ImageItem()
            image.setImage(db, autoLevels=True)
            dt = audio.duration / max(db.shape[1], 1)
            df = (audio.sample_rate / 2) / max(db.shape[0] - 1, 1)
            image.setRect(QRectF(0, 0, max(dt * db.shape[1], 0.001), df * db.shape[0]))
            self.plot.addItem(image)
            self.plot.setYRange(0, audio.sample_rate / 2, padding=0)
        else:
            self.plot.setTitle("Select a visualization", color="#e2e8f0")

    def _on_click(self, event):
        if self.audio is None or self.mode != "Waveform":
            return
        point = self.plot.plotItem.vb.mapSceneToView(event.scenePos())
        index = int(round(point.x() * self.audio.sample_rate))
        if 0 <= index < len(self.audio.samples):
            self.point_selected.emit(index / self.audio.sample_rate,
                                      float(self.audio.samples[index]))


class RawDataViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Sample", "Time (s)", "Amplitude"])
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.table)

    def set_audio(self, audio: AudioData | None):
        self.table.setRowCount(0)
        if audio is None:
            return
        # A bounded preview keeps the UI responsive for long recordings.
        stride = max(1, len(audio.samples) // 5000)
        indices = np.arange(0, len(audio.samples), stride)[:5000]
        self.table.setRowCount(len(indices))
        for row, index in enumerate(indices):
            values = (str(int(index)), f"{index / audio.sample_rate:.6f}",
                      f"{audio.samples[index]:.8f}")
            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))
