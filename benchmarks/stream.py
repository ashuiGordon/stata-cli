"""Measure CLI wall time including process startup, socket I/O and JSON parsing.

Run after installing the checkout. By default a private daemon with a stub
engine measures client overhead. For real Stata, start a dedicated daemon,
then pass --session NAME. Both modes run the same display command.
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

CODE = "display 1+1"


def serve_stub():
    from unittest.mock import patch
    from stata_cli.daemon import DaemonServer
    from stata_cli.engine import Result, StataEngine

    with patch.object(StataEngine, "_ensure_initialized", lambda self: None), \
         patch.object(StataEngine, "run", lambda self, code, timeout: Result(True, "2", "", 0)):
        DaemonServer("", session="bench").serve()


@contextmanager
def stub_daemon():
    with tempfile.TemporaryDirectory() as home:
        env = dict(os.environ, HOME=home, USERPROFILE=home)
        server = subprocess.Popen([sys.executable, __file__, "--stub-server"], env=env)
        try:
            pid_file = Path(home, ".stata-cli", "daemon-bench.pid")
            for _ in range(500):
                if server.poll() is not None:
                    raise RuntimeError("Stub daemon failed to start")
                if pid_file.exists() and pid_file.stat().st_size:
                    break
                time.sleep(0.01)
            else:
                raise TimeoutError("Stub daemon startup timed out")
            yield env
        finally:
            server.kill()
            server.wait()


def measure(session, env, count, repeats):
    cli = [sys.executable, "-m", "stata_cli", "--session", session]
    line = json.dumps({"cmd": "run", "code": CODE}) + "\n"

    def invoke(*args, stdin=None):
        return subprocess.check_output(cli + list(args), text=True, input=stdin, env=env)

    def single():
        return json.loads(invoke("--json", "run", CODE))

    def stream(n):
        return [json.loads(row) for row in invoke("stream", stdin=line*n).splitlines()]

    def check(rows, n):
        if len(rows) != n or not all(row["success"] and "2" in row["output"] for row in rows):
            raise RuntimeError("Unexpected benchmark result")

    check([single()], 1)
    check(stream(1), 1)
    samples = {"run": [], "stream": []}
    for i in range(repeats):
        for mode in (["run", "stream"] if i % 2 == 0 else ["stream", "run"]):
            start = time.perf_counter()
            rows = [single() for _ in range(count)] if mode == "run" else stream(count)
            samples[mode].append(1000 * (time.perf_counter() - start))
            check(rows, count)
    for mode, times in samples.items():
        median = statistics.median(times)
        print(f"{mode:6} {median:.2f} ms per {count} requests ({median/count:.3f} ms/request)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stub-server", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--session", help="Use a running Stata daemon instead of the stub")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.stub_server:
        serve_stub()
    elif args.count < 1 or args.repeats < 1:
        parser.error("count and repeats must be positive")
    elif args.session:
        from stata_cli.daemon import daemon_status
        if not daemon_status(args.session):
            parser.error("Start the requested daemon session first")
        print("Real Stata daemon, median wall time")
        measure(args.session, os.environ, args.count, args.repeats)
    else:
        print("Stub engine, median wall time (no Stata computation)")
        with stub_daemon() as env:
            measure("bench", env, args.count, args.repeats)
