"""Streaming conversion from native capture PCM to Azure Speech's wire format."""

import numpy as np
import soxr

from ekko.core.enums import SampleRate


class PCMConverter:
    """Downmix native PCM16 and resample continuously to 16 kHz mono PCM16."""

    def __init__(self, *, sample_rate: int, channels: int):
        """Configure one independent capture source.

        Args:
            sample_rate (int): Native device sample rate in hertz.
            channels (int): Native device input-channel count.
        """
        self._channels = channels
        self._resampler = soxr.ResampleStream(
            sample_rate, SampleRate.SR_16000, 1, dtype="float32", quality="HQ"
        )

    def reset(self) -> None:
        """Begin a fresh recording without carrying delayed samples across sessions."""
        self._resampler.clear()

    def convert(self, data: bytes, *, final: bool = False) -> bytes:
        """Convert whole PCM16 frames, flushing delayed filter output at EOF."""
        frames = np.frombuffer(data, dtype="<i2").reshape(-1, self._channels)
        mono = frames.mean(axis=1, dtype=np.float32)
        converted = self._resampler.resample_chunk(mono, last=final)
        bounds = np.iinfo(np.int16)
        return (
            np.clip(np.rint(converted), bounds.min, bounds.max).astype("<i2").tobytes()
        )
