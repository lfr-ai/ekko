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
    """Chat provider options."""

    OPENAI = auto()
    AZURE_OPENAI = auto()
    ANTHROPIC = auto()
    COHERE = auto()
    GOOGLE = auto()
    OTHER = auto()


@unique
class ChatModel(StrEnum):
    """Chat deployment model identifiers."""

    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"
    GPT_5 = "gpt-5"
    GPT_5_4_MINI = "gpt-5.4-mini"
    GPT_5_5 = "gpt-5.5"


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
