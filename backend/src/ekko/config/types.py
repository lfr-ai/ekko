"""Reusable configuration types."""

from typing import Annotated

from pydantic import Field

_MAX_PORT = 65535

type Port = Annotated[int, Field(ge=1, le=_MAX_PORT)]
