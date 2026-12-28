"""Sequential JSON Lines transport for agents and pipelines."""

import json
import os
import sys
from contextlib import redirect_stdout

import click

from .daemon import DaemonClient, execute_request
from .output_filter import format_output


def _parse(request, timeout):
    cmd = request.get("cmd")
    fields = {
        "run": {"code"}, "do": {"path"}, "return": {"type"},
        "vars": set(), "matrix": {"name"}, "data": {"if", "rows"},
    }
    if not isinstance(cmd, str) or cmd not in fields:
        raise ValueError("cmd must be run, do, return, vars, matrix or data")
    extra = request.keys() - fields[cmd] - {"cmd", "id"}
    if extra:
        raise ValueError(f"Unexpected fields for {cmd}: {', '.join(sorted(extra))}")

    def required(key):
        value = request.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
        return value

    if cmd == "run":
        return "execute", {"code": required("code"), "timeout": timeout}
    if cmd == "do":
        path = os.path.abspath(required("path"))
        if not os.path.isfile(path):
            raise ValueError(f"File not found: {path}")
        return "execute_file", {"path": path, "timeout": timeout}
    if cmd == "return":
        rtype = request.get("type", "r")
        if rtype not in ("r", "e", "s"):
            raise ValueError("type must be r, e or s")
        return "get_return", {"rtype": rtype}
    if cmd == "matrix":
        return "get_matrix", {"name": required("name")}
    if cmd == "vars":
        return "get_vars", {}
    rows = request.get("rows", 10000)
    if type(rows) is not int or rows < 1:
        raise ValueError("rows must be a positive integer")
    return "get_data", {"max_rows": rows, "if_condition": required("if") if "if" in request else None}


def run_stream(options, create_engine, keep_going):
    """Choose a backend once. Never replay a submitted command on another engine."""
    client = DaemonClient(options["session"])
    instance = None if options["no_daemon"] else client.read_pid()
    engine = None
    exit_code = 0
    for line in sys.stdin:
        if not line.strip():
            continue
        request_id = None
        try:
            request = json.loads(line)
            if not isinstance(request, dict):
                raise ValueError("Expected a JSON object")
            if request.get("id") is not None and type(request["id"]) not in (str, int):
                raise ValueError("id must be a string or integer")
            request_id = request.get("id")
            cmd, payload = _parse(request, options["timeout"])
        except ValueError as exc:
            click.echo(json.dumps({"id": request_id, "success": False, "error": str(exc)}))
            if not keep_going:
                return 2
            exit_code = 2
            continue

        try:
            if instance is not None:
                if not client.connect(expected=instance):
                    raise ConnectionError("Daemon stopped or changed during stream")
                try:
                    response = client.send(cmd, payload)
                finally:
                    client.close()
            else:
                # PyStata can print diagnostics. Reserve stdout for the protocol.
                with redirect_stdout(sys.stderr):
                    if engine is None:
                        engine = create_engine()
                        engine._ensure_initialized()
                    response = execute_request(engine, cmd, payload)
            if "output" in response:
                response["output"] = format_output(
                    response["output"], options["compact"], options["max_tokens"], cmd == "execute_file"
                )
            success = response.get("success", response.get("status") == "success")
            reply = json.dumps({"id": request_id, "success": success, **response}, allow_nan=False)
        except Exception as exc:
            click.echo(json.dumps({"id": request_id, "success": False, "error": str(exc)}))
            return 3

        click.echo(reply)
        if not success:
            if not keep_going:
                return 1
            exit_code = max(1, exit_code)
    return exit_code
