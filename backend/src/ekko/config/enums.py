"""Configuration enumerations."""

from enum import StrEnum, auto, unique


@unique
class Environment(StrEnum):
    """Deployment environments.

    Members:
        LOCAL (str): Developer machine or desktop executable.
        DEV (str): Shared development environment.
        TEST (str): Automated test runs.
        STAGING (str): Pre-production environment.
        PROD (str): Production environment.
    """

    LOCAL = auto()
    DEV = auto()
    TEST = auto()
    STAGING = auto()
    PROD = auto()


@unique
class ChatProvider(StrEnum):
    """Chat providers routed through LiteLLM.

    Members:
        OPENAI (str): OpenAI API.
        AZURE_OPENAI (str): Azure OpenAI deployments.
        ANTHROPIC (str): Anthropic API.
        COHERE (str): Cohere API.
        GOOGLE (str): Google Gemini API.
        OTHER (str): Any other LiteLLM-supported provider.
    """

    OPENAI = auto()
    AZURE_OPENAI = auto()
    ANTHROPIC = auto()
    COHERE = auto()
    GOOGLE = auto()
    OTHER = auto()


@unique
class PromptSource(StrEnum):
    """Prompt template backends.

    Members:
        FILESYSTEM (str): Templates bundled with the package.
        LANGFUSE (str): Managed, versioned prompts in Langfuse.
    """

    FILESYSTEM = auto()
    LANGFUSE = auto()


@unique
class PIIPolicyProfile(StrEnum):
    """PII policy strictness.

    Members:
        STANDARD (str): Pass text through unchanged if the anonymizer fails.
        STRICT (str): Fail closed when the anonymizer fails.
    """

    STANDARD = auto()
    STRICT = auto()


@unique
class LogLevel(StrEnum):
    """Root logger severity names accepted by ``logging``."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@unique
class LogFormat(StrEnum):
    """Log line formats.

    Members:
        TEXT (str): Human-readable ``key=value`` lines for local runs.
        JSON (str): One JSON object per line for log aggregators.
    """

    TEXT = auto()
    JSON = auto()
