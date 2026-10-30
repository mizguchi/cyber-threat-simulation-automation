from __future__ import annotations

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

Encoding = Literal["plain-json", "xor-lznt1"]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    slot_date: date
    payload: dict[str, Any]
    encoding: Encoding = "plain-json"


class CommandRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    slot_date: date
    command_type: str = Field(min_length=1, max_length=100)
    payload: dict[str, Any] | str = Field(default_factory=dict)
    encoding: Encoding = "plain-json"


class ResultRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.-]+$")
    command_id: str = Field(min_length=1, max_length=100)
    success: bool
    payload: dict[str, Any] | str
    encoding: Encoding = "plain-json"
