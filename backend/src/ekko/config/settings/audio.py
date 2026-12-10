"""Audio capture and IPC streamer settings (``EKKO_AUDIO__*``)."""

from ekko.config.settings._shared import NestedSettings
from ekko.config.types import Port

_DEFAULT_STREAMER_TCP_PORT = 6600
_STEREO_CHANNELS = 2


class AudioSettings(NestedSettings):
    """Audio capture format and TCP streamer transport knobs."""

    disabled: bool = False
    streamer_tcp_port: Port = _DEFAULT_STREAMER_TCP_PORT
    channels: int = _STEREO_CHANNELS
