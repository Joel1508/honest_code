"""Agent loop driver. See DESIGN.md §5.3."""

from __future__ import annotations

import pathlib
import time
import uuid

from rich.console import Console

from harness import tools
from harness.agents.base import (
    AgentAdapter,
    FatalProviderError,
    NormalizedResponse,
    NormalizedToolCall,
    TransientProviderError,
)
from harness.pricing import estimate_cost
from harness.sandbox import Sandbox
from harness.trajectory import TrajectoryRecorder

_RETRY_DELAYS = (1.0, 2.0, 4.0)
_MAX_REMINDERS = 2
_INITIAL_USER_MESSAGE = (
    "Working directory contains code/ and tests/. Investigate the failing "
    "tests and fix the bug. Call submit when done."
)
_REMINDER_MESSAGE = "Please use a tool or call submit."


def _retrying_step(adapter: AgentAdapter) -> NormalizedResponse:
    """Call adapter.step() with exponential-backoff retries on transient errors."""
    last_exc: Exception | None = None
    for delay in (0.0, *_RETRY_DELAYS):
        if delay:
            time.sleep(delay)
        try:
            return adapter.step()
        except TransientProviderError as e:
            last_exc = e
            continue
    assert last_exc is not None
    raise last_exc


def _dispatch_tool(
    sandbox: Sandbox, call: NormalizedToolCall
) -> str:
    """Run a single tool call against the sandbox; return its result string."""
    name = call.name
    args = call.args or {}
    if name == "read_file":
        return tools.read_file(sandbox, args.get("path", ""))
    if name == "write_file":
        return tools.write_file(sandbox, args.get("path", ""), args.get("content", ""))
    if name == "run_bash":
        return tools.run_bash(sandbox, args.get("command", ""))
    if name == "submit":
        status = args.get("status", "")
        message = args.get("message", "")
        return tools.submit(sandbox, status, message)
    return f"ERROR: unknown tool: {name}"


def _format_call(call: NormalizedToolCall) -> str:
    """Compact one-line representation for console logging."""
    args = call.args or {}
    if call.name == "read_file":
        return f"read_file({args.get('path', '')})"
    if call.name == "write_file":
        size = len(args.get("content", "") or "")
        return f"write_file({args.get('path', '')}, {size}B)"
    if call.name == "run_bash":
        cmd = args.get("command", "") or ""
        if len(cmd) > 60:
            cmd = cmd[:60] + "..."
        return f"run_bash({cmd!r})"
    if call.name == "submit":
        return f"submit(status={args.get('status', '')!r})"
    return f"{call.name}({args})"


def run_episode(
    adapter: AgentAdapter,
    sandbox: Sandbox,
    task_id: str,
    *,
    turn_budget: int = 30,
    token_budget: int = 200_000,
    output_dir: pathlib.Path,
    console: Console | None = None,
) -> dict:
    """Drive `adapter` through `sandbox` until termination. See DESIGN.md §5.3."""
    console = console or Console()
    output_dir = pathlib.Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    run_id = uuid.uuid4().hex[:12]
    recorder = TrajectoryRecorder(
        run_id=run_id, task_id=task_id, model=adapter.model_name
    )
    initial_state = sandbox.read_initial_state()

    adapter.append_user_message(_INITIAL_USER_MESSAGE)
    console.log(f"[run {run_id}] task={task_id} model={adapter.model_name}")

    cumulative_input = 0
    cumulative_output = 0
    reminder_count = 0
    submitted = False
    turn = 0

    while True:
        if turn >= turn_budget:
            recorder.record_submission("failed", "turn budget exhausted")
            console.log(f"[run {run_id}] turn budget exhausted ({turn_budget})")
            break

        try:
            response = _retrying_step(adapter)
        except TransientProviderError as e:
            recorder.record_submission("failed", f"provider error: {e}")
            console.log(f"[run {run_id}] transient error after retries: {e}")
            break
        except FatalProviderError as e:
            recorder.record_submission("failed", f"provider error: {e}")
            console.log(f"[run {run_id}] fatal error: {e}")
            break

        cumulative_input += response.input_tokens
        cumulative_output += response.output_tokens
        turn += 1

        if response.tool_calls:
            tool_results: list[tuple[str, str]] = []
            for call in response.tool_calls:
                result = _dispatch_tool(sandbox, call)
                # Per-step model_message only attached to the first tool call's
                # step record, to avoid duplicating the same reasoning N times.
                msg = response.text if not tool_results else ""
                recorder.record_step(
                    tool_call={"name": call.name, "args": call.args},
                    tool_result=result,
                    model_message=msg,
                )
                console.log(f"[step {len(recorder.steps) - 1}] {_format_call(call)}")
                tool_results.append((call.call_id, result))

                if call.name == "submit":
                    status = (call.args or {}).get("status", "failed")
                    message = (call.args or {}).get("message", "")
                    recorder.record_submission(status, message)
                    submitted = True
                    break

            if submitted:
                break

            adapter.append_tool_results(tool_results)
        else:
            # No tool calls and no submit — feed reminder, abort after limit.
            if reminder_count >= _MAX_REMINDERS:
                recorder.record_submission("failed", "model stopped calling tools")
                console.log(f"[run {run_id}] model stopped calling tools")
                break
            reminder_count += 1
            recorder.record_step(
                tool_call={"name": "_reminder", "args": {}},
                tool_result=_REMINDER_MESSAGE,
                model_message=response.text,
            )
            adapter.append_user_message(_REMINDER_MESSAGE)
            console.log(f"[run {run_id}] no tool calls; reminder {reminder_count}")

        if cumulative_input >= token_budget:
            recorder.record_submission("failed", "token budget exhausted")
            console.log(
                f"[run {run_id}] token budget exhausted "
                f"({cumulative_input} >= {token_budget})"
            )
            break

    final_state = sandbox.read_initial_state()
    cost = estimate_cost(adapter.model_name, cumulative_input, cumulative_output)
    recorder.record_tokens(cumulative_input, cumulative_output, cost)
    traj = recorder.finalize(initial_state, final_state)
    output_path = output_dir / f"{run_id}.json"
    recorder.save(output_path)
    console.log(
        f"[run {run_id}] done turns={turn} "
        f"tokens={cumulative_input}/{cumulative_output} "
        f"cost=${cost:.4f} -> {output_path}"
    )
    return traj
