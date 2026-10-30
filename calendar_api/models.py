from __future__ import annotations

from enum import StrEnum


class EventType(StrEnum):
    REGISTER = "REGISTER"
    COMMAND = "COMMAND"
    RESULT = "RESULT"


class EventStatus(StrEnum):
    REGISTERED = "registered"
    PENDING = "pending"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    FAILED = "failed"


class CommandType(StrEnum):
    GET_HOST_INFO = "GET_HOST_INFO"
    GET_CURRENT_USER = "GET_CURRENT_USER"
    GET_CURRENT_TIME = "GET_CURRENT_TIME"


ALLOWED_COMMANDS = tuple(command.value for command in CommandType)
