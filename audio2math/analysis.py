"""Audio decoding and numerical analysis helpers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np
from scipy.signal import find_peaks


@dataclass
class AudioData:
    path: Path
    samples: np.ndarray
    sample_rate: int

    @property
    def duration(self) -> float:
        return len(self.samples) / self.sample_rate if self.sample_rate else 0.0

    @property
    def times(self) -> np.ndarray:
        return np.arange(len(self.samples), dtype=np.float64) / self.sample_rate

    @property
    def peak(self) -> float:
        return float(np.max(np.abs(self.samples))) if self.samples.size else 0.0

    @property
    def rms(self) -> float:
        return float(np.sqrt(np.mean(np.square(self.samples)))) if self.samples.size else 0.0


def load_audio(filename: str | Path) -> AudioData:
    """Decode an audio file and create a mono floating-point signal."""
    path = Path(filename)
    samples, sample_rate = librosa.load(str(path), sr=None, mono=True)
    samples = np.asarray(samples, dtype=np.float32)
    if samples.size == 0:
        raise ValueError("The selected audio file contains no samples.")
    return AudioData(path=path, samples=samples, sample_rate=int(sample_rate))


def frequency_spectrum(audio: AudioData) -> tuple[np.ndarray, np.ndarray]:
    """Return one-sided FFT frequencies and normalized magnitudes."""
    signal = audio.samples.astype(np.float64)
    if signal.size < 2:
        return np.array([0.0]), np.array([0.0])
    window = np.hanning(signal.size)
    spectrum = np.fft.rfft(signal * window)
    magnitude = np.abs(spectrum) * (2.0 / max(window.sum(), 1.0))
    frequencies = np.fft.rfftfreq(signal.size, d=1.0 / audio.sample_rate)
    return frequencies, magnitude


def dominant_frequencies(audio: AudioData, count: int = 8) -> list[tuple[float, float]]:
    frequencies, magnitude = frequency_spectrum(audio)
    if magnitude.size < 3:
        return []
    peaks, _ = find_peaks(magnitude)
    if not peaks.size:
        return []
    ranked = peaks[np.argsort(magnitude[peaks])[::-1][:count]]
    return [(float(frequencies[i]), float(magnitude[i])) for i in ranked]


def spectrogram(audio: AudioData, n_fft: int = 2048, hop_length: int = 512):
    """Return frequency bins, time bins and dB-scaled STFT magnitude."""
    stft = librosa.stft(audio.samples, n_fft=n_fft, hop_length=hop_length)
    db = librosa.amplitude_to_db(np.abs(stft), ref=np.max)
    frequencies = librosa.fft_frequencies(sr=audio.sample_rate, n_fft=n_fft)
    times = librosa.frames_to_time(
        np.arange(db.shape[1]), sr=audio.sample_rate, hop_length=hop_length
    )
    return frequencies, times, db
