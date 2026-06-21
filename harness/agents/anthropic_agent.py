"""Anthropic SDK adapter. See DESIGN.md §5.5."""

from __future__ import annotations

import anthropic

from harness.agents.base import (
    AgentAdapter,
    FatalProviderError,
    NormalizedResponse,
    NormalizedToolCall,
    TransientProviderError,
)


class AnthropicAdapter(AgentAdapter):
    model_name = "claude-sonnet-4-6"

    def __init__(self, system_prompt: str, tools: list[dict]) -> None:
        self._client = anthropic.Anthropic()
        self._system = system_prompt
        # Anthropic's native tool format already matches our schema (name,
        # description, input_schema) — pass through unchanged.
        self._tools = [
            {
                "name": t["name"],
                "description": t["description"],
                "input_schema": t["input_schema"],
            }
            for t in tools
        ]
        self._messages: list[dict] = []
        self._last_assistant_blocks: list = []

    def append_user_message(self, text: str) -> None:
        self._messages.append({"role": "user", "content": text})

    def append_tool_results(self, results: list[tuple[str, str]]) -> None:
        content = [
            {
                "type": "tool_result",
                "tool_use_id": call_id,
                "content": result,
            }
            for call_id, result in results
        ]
        self._messages.append({"role": "user", "content": content})

    def step(self) -> NormalizedResponse:
        try:
            response = self._client.messages.create(
                model=self.model_name,
                max_tokens=4096,
                system=self._system,
                tools=self._tools,
                messages=self._messages,
            )
        except anthropic.APIStatusError as e:
            status = getattr(e, "status_code", None)
            if status == 429 or (status is not None and 500 <= status < 600):
                raise TransientProviderError(f"{status}: {e}") from e
            raise FatalProviderError(f"{status}: {e}") from e
        except anthropic.APIConnectionError as e:
            raise TransientProviderError(str(e)) from e
        except anthropic.APIError as e:
            raise FatalProviderError(str(e)) from e

        # Record assistant turn in native format so subsequent calls have history.
        assistant_blocks = []
        text_parts: list[str] = []
        tool_calls: list[NormalizedToolCall] = []
        for block in response.content:
            btype = getattr(block, "type", None)
            if btype == "text":
                text_parts.append(block.text)
                assistant_blocks.append({"type": "text", "text": block.text})
            elif btype == "tool_use":
                tool_calls.append(
                    NormalizedToolCall(
                        name=block.name,
                        args=dict(block.input) if block.input else {},
                        call_id=block.id,
                    )
                )
                assistant_blocks.append(
                    {
                        "type": "tool_use",
                        "id": block.id,
                        "name": block.name,
                        "input": block.input,
                    }
                )
        self._messages.append({"role": "assistant", "content": assistant_blocks})

        return NormalizedResponse(
            text="".join(text_parts),
            tool_calls=tool_calls,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            stop_reason=response.stop_reason or "",
        )
