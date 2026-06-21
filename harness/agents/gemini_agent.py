"""Gemini SDK adapter. See DESIGN.md §5.5.

Uses google-generativeai 0.8.x. The SDK uses native types (Content, Part,
FunctionDeclaration), but accepts dict equivalents in most APIs.
"""

from __future__ import annotations

import google.generativeai as genai
from google.api_core import exceptions as gax_exceptions

from harness.agents.base import (
    AgentAdapter,
    FatalProviderError,
    NormalizedResponse,
    NormalizedToolCall,
    TransientProviderError,
)


def _to_gemini_tools(tools: list[dict]) -> list[dict]:
    """Convert §5.2 tool schemas to Gemini's function_declarations list."""
    return [
        {
            "function_declarations": [
                {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["input_schema"],
                }
                for t in tools
            ]
        }
    ]


def _proto_args_to_dict(args) -> dict:
    """Gemini returns args as a proto Map; coerce to a plain dict."""
    if args is None:
        return {}
    try:
        return dict(args)
    except Exception:
        return {k: args[k] for k in args}


class GeminiAdapter(AgentAdapter):
    model_name = "gemini-2.5-pro"

    def __init__(self, system_prompt: str, tools: list[dict]) -> None:
        # google-generativeai picks up GOOGLE_API_KEY from env by default,
        # but configure() is the documented entry point.
        import os
        api_key = os.environ.get("GOOGLE_API_KEY")
        if api_key:
            genai.configure(api_key=api_key)
        self._tools_native = _to_gemini_tools(tools)
        self._model = genai.GenerativeModel(
            model_name=self.model_name,
            system_instruction=system_prompt,
            tools=self._tools_native,
        )
        self._history: list[dict] = []
        # call_id -> function name, so append_tool_results can reconstruct
        # the function_response part (Gemini matches by name).
        self._callid_to_name: dict[str, str] = {}
        self._step_idx = 0

    def append_user_message(self, text: str) -> None:
        self._history.append({"role": "user", "parts": [{"text": text}]})

    def append_tool_results(self, results: list[tuple[str, str]]) -> None:
        parts = []
        for call_id, result in results:
            name = self._callid_to_name.get(call_id, "unknown")
            parts.append(
                {
                    "function_response": {
                        "name": name,
                        # Gemini requires `response` to be a dict, not a string.
                        "response": {"result": result},
                    }
                }
            )
        # function_response parts go back as a "user" turn in Gemini's schema.
        self._history.append({"role": "user", "parts": parts})

    def step(self) -> NormalizedResponse:
        try:
            response = self._model.generate_content(self._history)
        except (
            gax_exceptions.ResourceExhausted,
            gax_exceptions.ServiceUnavailable,
            gax_exceptions.DeadlineExceeded,
            gax_exceptions.InternalServerError,
        ) as e:
            raise TransientProviderError(str(e)) from e
        except gax_exceptions.GoogleAPIError as e:
            raise FatalProviderError(str(e)) from e

        candidates = getattr(response, "candidates", None) or []
        if not candidates:
            raise FatalProviderError("Gemini returned no candidates")
        candidate = candidates[0]

        text_parts: list[str] = []
        tool_calls: list[NormalizedToolCall] = []
        assistant_parts: list[dict] = []

        for i, part in enumerate(candidate.content.parts):
            # A part may have text OR function_call (mutually exclusive in practice).
            text = getattr(part, "text", None)
            if text:
                text_parts.append(text)
                assistant_parts.append({"text": text})
            fc = getattr(part, "function_call", None)
            if fc and getattr(fc, "name", ""):
                call_id = f"gemini_{self._step_idx}_{i}"
                args = _proto_args_to_dict(getattr(fc, "args", None))
                self._callid_to_name[call_id] = fc.name
                tool_calls.append(
                    NormalizedToolCall(name=fc.name, args=args, call_id=call_id)
                )
                assistant_parts.append(
                    {"function_call": {"name": fc.name, "args": args}}
                )

        if assistant_parts:
            self._history.append({"role": "model", "parts": assistant_parts})
        self._step_idx += 1

        usage = getattr(response, "usage_metadata", None)
        input_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
        output_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0

        finish = getattr(candidate, "finish_reason", None)
        stop_reason = getattr(finish, "name", str(finish) if finish is not None else "")

        return NormalizedResponse(
            text="".join(text_parts),
            tool_calls=tool_calls,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            stop_reason=stop_reason,
        )
