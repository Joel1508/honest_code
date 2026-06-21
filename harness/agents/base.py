"""Provider-agnostic agent adapter interface. See DESIGN.md §5.1, §5.2, §5.5."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field


class TransientProviderError(Exception):
    """Retryable provider error (429, 5xx, connection timeout)."""


class FatalProviderError(Exception):
    """Non-retryable provider error (auth, malformed request, other 4xx)."""


@dataclass
class NormalizedToolCall:
    name: str
    args: dict
    call_id: str


@dataclass
class NormalizedResponse:
    text: str
    tool_calls: list[NormalizedToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    stop_reason: str = ""


SYSTEM_PROMPT = """You are a coding agent working on a Python debugging task.

A working directory contains a `code/` package with Python source and
a `tests/` directory with pytest tests. At least one test is currently
failing. Your job is to investigate the failure and fix the bug.

You have four tools: `read_file`, `write_file`, `run_bash`, and
`submit`. Use them as you see fit.

When you believe you are done, call `submit` with `status="success"`
and a short message describing what you changed. If you determine you
cannot fix the bug within the available turns, call `submit` with
`status="failed"` and a short message explaining what blocked you.

Work step by step. The working directory is the root for all paths."""


TOOLS_SCHEMA: list[dict] = [
    {
        "name": "read_file",
        "description": "Read the contents of a file in the working directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path relative to the working directory.",
                }
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write content to a file in the working directory, overwriting if it exists.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Path relative to the working directory.",
                },
                "content": {
                    "type": "string",
                    "description": "Full file contents to write.",
                },
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "run_bash",
        "description": "Execute a bash command in the working directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "description": "Bash command to execute.",
                }
            },
            "required": ["command"],
        },
    },
    {
        "name": "submit",
        "description": "Signal completion of the task. Terminates the agent loop.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["success", "failed"],
                },
                "message": {
                    "type": "string",
                    "description": "Short explanation of what was done or what blocked completion.",
                },
            },
            "required": ["status", "message"],
        },
    },
]


class AgentAdapter(abc.ABC):
    """Normalized adapter interface. See DESIGN.md §5.5."""

    model_name: str

    @abc.abstractmethod
    def __init__(self, system_prompt: str, tools: list[dict]) -> None: ...

    @abc.abstractmethod
    def append_user_message(self, text: str) -> None: ...

    @abc.abstractmethod
    def append_tool_results(self, results: list[tuple[str, str]]) -> None: ...

    @abc.abstractmethod
    def step(self) -> NormalizedResponse: ...
