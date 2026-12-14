"""Numerical wire-format checks for native-rate stereo capture."""

import numpy as np
import pytest

from ekko.infrastructure.audio_streamer.pcm_converter import PCMConverter

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("sample_rate", [44100, 48000])
def test_native_stereo_becomes_16khz_mono_with_final_filter_flush(
    sample_rate: int,
) -> None:
    """One second of capture remains one second of correctly downmixed PCM16."""
    frames = np.tile(np.array([1200, 2800], dtype="<i2"), (sample_rate, 1))
    converter = PCMConverter(sample_rate=sample_rate, channels=2)
    chunks = [
        converter.convert(frames[offset : offset + 1024].tobytes())
        for offset in range(0, sample_rate, 1024)
    ]
    tail = converter.convert(b"", final=True)
    assert tail
    pcm = np.frombuffer(b"".join([*chunks, tail]), dtype="<i2")
    assert len(pcm) == 16000
    assert np.abs(pcm[1000:-1000] - 2000).max() <= 1
    converter.reset()
    assert converter.convert(frames.tobytes(), final=True) == pcm.tobytes()


def test_resampler_filters_frequencies_above_speech_nyquist() -> None:
    """Downsampling suppresses ultrasonic aliases rather than interpolating them."""
    sample_rate = 48000
    phase = np.arange(sample_rate) / sample_rate
    samples = np.rint(12000 * np.sin(2 * np.pi * 12000 * phase)).astype("<i2")
    converter = PCMConverter(sample_rate=sample_rate, channels=1)
    output = np.frombuffer(
        converter.convert(samples.tobytes(), final=True), dtype="<i2"
    )
    assert np.abs(output[1000:-1000]).max() < 5
