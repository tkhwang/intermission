"""The MCP server through which a coding agent hands intermission the plan of an idea.

An agent that shapes an idea with the user may only read the project, so it
cannot write the plan anywhere itself. intermission has the agent start this server
instead, as ``python -m intermission.work.plan_server <plan file> <task type>...``.
Its one tool, ``submit_plan``, checks the plan and writes it to the plan file,
which intermission made in a folder of its own and reads once the agent has ended.
A plan that cannot be used is not written: the agent is told why, so it can
submit it again.

The server speaks the part of MCP a tool server needs, over standard input and
output, one JSON-RPC message a line, as ``nano_onto``'s server does:
``initialize``, ``ping``, ``tools/list`` and ``tools/call``.
"""

import json
import os
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import IO, Any

from intermission import __version__
from intermission.work import plan_prompt
from intermission.work.flow import Failed

PROTOCOLS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")


def _error(message_id: Any, code: int, message: str) -> dict[str, Any]:
    """Return a JSON-RPC error answer."""
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    }


def _text(text: str, *, error: bool) -> dict[str, Any]:
    """Return the result of a tool call that says ``text``."""
    return {"content": [{"type": "text", "text": text}], "isError": error}


class PlanServer:
    """The ``submit_plan`` tool, writing the plans it accepts to ``plan_file``."""

    def __init__(self, plan_file: Path, task_types: Sequence[str]) -> None:
        """Accept work of ``task_types``, and keep the plan in ``plan_file``."""
        self.plan_file = plan_file
        self.task_types = tuple(task_types)

    def submit(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """Check the plan in ``arguments``, write it if it can be used, and say so.

        The plan is written whole or not at all: a later plan replaces an
        earlier one only once it is complete on disk.
        """
        tool = plan_prompt.TOOL
        try:
            plan = plan_prompt.plan(tool, arguments, self.task_types)
        except Failed as failed:
            reason = str(failed).removeprefix(f"{tool}: ")
            return _text(
                f"intermission cannot use this plan: {reason}. "
                f"Fix it and call {tool} again.",
                error=True,
            )
        written = self.plan_file.with_name(f"{self.plan_file.name}.part")
        written.write_text(json.dumps(arguments, ensure_ascii=False), encoding="utf-8")
        os.replace(written, self.plan_file)
        left_out = len(arguments["work"]) - len(plan.work)
        lines = [
            f"intermission has the plan: {len(plan.work)} piece(s) of work to start, "
            f"{len(plan.later)} to wait.",
        ]
        if left_out:
            lines.append(
                f"{left_out} piece(s) of work were left out: they lacked a field, "
                "had an unknown type, named a branch twice or held a NUL character."
            )
        lines.append("Tell the user to exit this session to go back to intermission.")
        return _text(" ".join(lines), error=False)

    def handle(self, message: Any) -> dict[str, Any] | None:
        """Answer one JSON-RPC message, or return None for a notification."""
        if (
            not isinstance(message, dict)
            or message.get("jsonrpc") != "2.0"
            or not isinstance(message.get("method"), str)
        ):
            return _error(None, -32600, "invalid request")
        if "id" not in message:
            return None
        message_id = message["id"]
        method = message["method"]
        params = message.get("params", {})
        if not isinstance(params, dict):
            return _error(message_id, -32602, "params must be an object")
        if method == "initialize":
            asked = params.get("protocolVersion")
            result: dict[str, Any] = {
                "protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": plan_prompt.SERVER, "version": __version__},
            }
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": [plan_prompt.tool(self.task_types)]}
        elif method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments", {})
            if name != plan_prompt.TOOL:
                return _error(message_id, -32602, f"unknown tool: {name}")
            if not isinstance(arguments, dict):
                return _error(message_id, -32602, "arguments must be an object")
            result = self.submit(arguments)
        else:
            return _error(message_id, -32601, f"method not found: {method}")
        return {"jsonrpc": "2.0", "id": message_id, "result": result}

    def serve(self, given: IO[str], answers: IO[str]) -> None:
        """Answer each message read from ``given`` on ``answers``, until it ends."""
        for line in given:
            if not line.strip():
                continue
            try:
                message = json.loads(line)
            except ValueError:
                answer = _error(None, -32700, "parse error")
            else:
                answer = self.handle(message)
            if answer is not None:
                answers.write(json.dumps(answer, ensure_ascii=False) + "\n")
                answers.flush()


def main(arguments: Sequence[str]) -> int:
    """Serve ``submit_plan`` on standard input and output.

    ``arguments`` are the plan file, then the task types.
    """
    if len(arguments) < 2:
        print("usage: plan_server <plan file> <task type>...", file=sys.stderr)
        return 2
    PlanServer(Path(arguments[0]), arguments[1:]).serve(sys.stdin, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
