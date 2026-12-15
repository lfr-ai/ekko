"""Azure Speech (speech-to-text) settings (``EKKO_SPEECH__*``)."""

from pydantic import SecretStr

from ekko.config.settings._shared import NestedSettings


class SpeechSettings(NestedSettings):
    """Azure Speech Services credentials and recognition locale."""

    key: SecretStr | None = None
    region: str = "northeurope"
    language: str = "da-DK"
