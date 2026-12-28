import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from click.testing import CliRunner

from stata_cli import daemon
from stata_cli.engine import Result
from stata_cli.main import cli


class StreamTests(unittest.TestCase):
    def setUp(self):
        engine_patch = patch("stata_cli.main._new_engine")
        self.factory = engine_patch.start()
        self.addCleanup(engine_patch.stop)
        self.engine = self.factory.return_value
        self.engine.run.return_value = Result(True, "2", "", 0.01)

    def invoke(self, *requests, args=(), code=0):
        lines = (r if isinstance(r, str) else json.dumps(r) for r in requests)
        with patch("stata_cli.main._exit", new=sys.exit):
            result = CliRunner().invoke(cli, ["--no-daemon", "stream", *args],
                                        input="\n".join(lines) + "\n")
        self.assertEqual(result.exit_code, code, (result.output, result.exception))
        return [json.loads(row) for row in result.stdout.splitlines()]

    def test_one_engine_and_ordered_responses(self):
        self.engine.run.return_value = Result(True, "\n. log using test\n估计\n值\n", "", 0.01,
                                              extra={"graphs": [{"name": "Graph"}]})
        self.engine.get_return.return_value = {"status": "success", "results": {"N": 74}}
        self.engine.get_matrix.return_value = {"status": "success", "data": [[2]]}
        self.engine.get_vars.return_value = {"status": "success", "n_vars": 12}
        self.engine.get_data.return_value = {"status": "success", "rows": 3}
        rows = self.invoke("", {"cmd": "run", "id": "a", "code": "regress price mpg"},
                           {"cmd": "return", "id": 2, "type": "e"},
                           {"cmd": "matrix", "name": "e(b)"}, {"cmd": "vars"},
                           {"cmd": "data", "if": "price>5000", "rows": 3})
        self.factory.assert_called_once()
        self.engine._ensure_initialized.assert_called_once()
        self.engine.get_return.assert_called_once_with(rtype="e")
        self.engine.get_matrix.assert_called_once_with("e(b)")
        self.engine.get_data.assert_called_once_with(if_condition="price>5000", max_rows=3)
        self.assertEqual([r["id"] for r in rows], ["a", 2, None, None, None])
        self.assertTrue(all(r["success"] for r in rows))
        self.assertEqual(rows[0]["output"], "估计\n值")
        self.assertEqual(rows[0]["extra"]["graphs"][0]["name"], "Graph")
        self.assertEqual(rows[1]["results"]["N"], 74)

    def test_do_resolves_relative_path(self):
        with CliRunner().isolated_filesystem():
            Path("analysis.do").write_text("display 2")
            self.engine.run_file.return_value = Result(True, "2", "", 0.1)
            self.invoke({"cmd": "do", "path": "analysis.do"})
            self.engine.run_file.assert_called_once_with(os.path.abspath("analysis.do"), timeout=600)

    def test_validation_before_initialization(self):
        invalid = ["{", "[]", {"cmd": "shutdown"}, {"cmd": "data", "rows": 0},
                   {"cmd": "data", "rows": True}, {"cmd": "return", "type": "q"},
                   {"cmd": "run", "code": " "}, {"cmd": "data", "row": 2},
                   {"cmd": "vars", "id": []}, {"cmd": "do", "path": "missing.do"}]
        rows = self.invoke(*invalid, args=["--keep-going"], code=2)
        self.assertEqual(len(rows), len(invalid))
        self.assertTrue(all(not r["success"] for r in rows))
        self.factory.assert_not_called()

    def test_stop_or_continue(self):
        self.engine.run.side_effect = lambda *a, **kw: Result(False, "r(198);", "", 0, 198)
        self.engine.get_vars.return_value = {"status": "success", "n_vars": 0}
        commands = [{"cmd": "run", "code": "bad"}, {"cmd": "vars"}]
        rows = self.invoke(*commands, code=1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["return_code"], 198)
        self.engine.get_vars.assert_not_called()
        rows = self.invoke(*commands, args=["--keep-going"], code=1)
        self.assertEqual([r["success"] for r in rows], [False, True])

    def test_init_error_is_fatal(self):
        self.factory.side_effect = RuntimeError("missing Stata")
        rows = self.invoke({"cmd": "vars"}, {"cmd": "vars"}, args=["--keep-going"], code=3)
        self.assertEqual(rows, [{"id": None, "success": False, "error": "missing Stata"}])

    def test_dropped_response_never_replays(self):
        with patch.object(daemon.DaemonClient, "connect", return_value=True), \
             patch.object(daemon.DaemonClient, "send", side_effect=ConnectionResetError("lost")) as send, \
             patch("stata_cli.main._exit", new=sys.exit):
            result = CliRunner().invoke(cli, ["--json", "run", "save example"])
        self.assertEqual(result.exit_code, 1)
        self.assertFalse(json.loads(result.stdout)["success"])
        self.factory.assert_not_called()
        send.assert_called_once()

    def test_session_change_stops_stream(self):
        with patch.object(daemon.DaemonClient, "read_pid", side_effect=[{"pid": 1}, {"pid": 2}]), \
             patch("stata_cli.main._exit", new=sys.exit):
            result = CliRunner().invoke(cli, ["stream", "--keep-going"], input='{"cmd":"vars"}\n'*2)
        self.assertEqual(result.exit_code, 3)
        self.assertFalse(json.loads(result.stdout)["success"])
        self.factory.assert_not_called()

    def test_real_pipe_flushes_before_eof(self):
        # Install a tiny fake PyStata in a private Stata directory. The real
        # CLI process, engine initialization, log capture and pipes are used.
        with tempfile.TemporaryDirectory() as root:
            package = Path(root, "utilities", "pystata")
            package.mkdir(parents=True)
            (package / "__init__.py").touch()
            (package / "config.py").write_text("def init(edition): print('init')\n")
            (package / "stata.py").write_text(
                'counter = 0\ndef run(cmd, **kw):\n'
                '    global counter\n'
                '    if "log using" in cmd:\n'
                '        counter += 1\n'
                '        with open(cmd.split(chr(34))[1], "w") as f: f.write(str(counter))\n'
            )
            cmd = [sys.executable, "-m", "stata_cli", "--stata-path", root, "--no-daemon", "stream"]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
                from threading import Timer
                watchdog = Timer(10, proc.kill)
                watchdog.start()
                try:
                    for n in (1, 2):
                        proc.stdin.write('{"cmd":"run","code":"display 1"}\n')
                        proc.stdin.flush()
                        self.assertEqual(json.loads(proc.stdout.readline())["output"], str(n))
                    proc.stdin.close()
                    self.assertEqual(proc.wait(timeout=5), 0)
                finally:
                    watchdog.cancel()
                    if proc.poll() is None:
                        proc.kill()


class SocketTests(unittest.TestCase):
    def test_large_fragmented_message(self):
        payload = {"data": "数据" * 50000}
        wire = Mock()
        daemon._send_msg(wire, payload)
        raw = wire.sendall.call_args.args[0]
        pieces = [raw[:2], raw[2:4]] + [raw[i:i+500] for i in range(4, len(raw), 500)]
        wire.recv.side_effect = pieces
        self.assertEqual(daemon._recv_msg(wire), payload)

    def test_truncated_response(self):
        left, right = socket.socketpair()
        with left, right:
            right.sendall(b"\x00\x00\x00\x04{")
            right.shutdown(socket.SHUT_WR)
            client = daemon.DaemonClient()
            client._sock = left
            with self.assertRaises(ConnectionError):
                client.send("get_vars")
