# Audio2Math

**Turn audio into mathematics.**

Audio2Math is a desktop audio-analysis application that converts MP3 and other supported audio files into mathematical data and interactive visualizations.

## Features

- Load MP3, WAV, FLAC, OGG and other formats supported by the installed audio decoder.
- Interactive waveform viewer with time and amplitude axes.
- Function/sample inspector with timestamp and amplitude readouts.
- FFT frequency spectrum with peak-frequency detection.
- Log-frequency spectrogram.
- Raw sample data table.
- Export plots as PNG and numerical data as CSV or JSON.

## Interface

The interface follows a stable dark desktop layout:

- **Top bar:** Audio2Math title and Settings.
- **Left sidebar:** loaded file, analysis views and export actions.
- **Main panel:** selected visualization with tabs for Waveform, Fourier, FFT, Spectrogram and Raw Data.
- **Lower inspector:** mathematical values and selected-point details.

The layout is intentionally consistent across all analysis views.

## Requirements

- Python 3.10+
- FFmpeg (recommended for broad MP3/codec support)

## Install

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Use **Open MP3** (or File → Open Audio) to load an audio file. Select a view in the sidebar or the tabs. Click the waveform to inspect a point; drag to select a time interval.

## Mathematics

For decoded samples (x[n]) at sample rate (f_s), sample (n) occurs at:

`t_n = n / f_s`

The waveform is the sampled signal `x[n]`. The frequency spectrum is computed using the Fast Fourier Transform (FFT), and the spectrogram uses the short-time Fourier transform (STFT).

Audio is not generally one simple sine wave: real recordings contain many frequencies that vary over time.

## Export

- **PNG:** export the currently visible plot.
- **CSV:** export sample time/amplitude pairs.
- **JSON:** export metadata and sample values.

## License

MIT. See [LICENSE](LICENSE).
