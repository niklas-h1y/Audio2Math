import unittest
from pathlib import Path

import numpy as np

from audio2math.analysis import AudioData, frequency_spectrum, dominant_frequencies


class AudioAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.sample_rate = 8000
        time = np.arange(self.sample_rate) / self.sample_rate
        self.audio = AudioData(
            path=Path("synthetic.wav"),
            samples=np.sin(2 * np.pi * 440 * time).astype(np.float32),
            sample_rate=self.sample_rate,
        )

    def test_duration_and_signal_metrics(self):
        self.assertAlmostEqual(self.audio.duration, 1.0)
        self.assertAlmostEqual(self.audio.peak, 1.0, places=5)
        self.assertAlmostEqual(self.audio.rms, 2 ** -0.5, places=3)

    def test_fft_finds_tone_frequency(self):
        frequencies, magnitudes = frequency_spectrum(self.audio)
        peak_hz = float(frequencies[int(np.argmax(magnitudes))])
        self.assertAlmostEqual(peak_hz, 440.0, delta=1.0)

    def test_dominant_frequency_list(self):
        peaks = dominant_frequencies(self.audio)
        self.assertTrue(peaks)
        self.assertAlmostEqual(peaks[0][0], 440.0, delta=1.0)


if __name__ == "__main__":
    unittest.main()
