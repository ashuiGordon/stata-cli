"""Opt-in check using a licensed local Stata and the data extra."""

import json
import os
import re
import subprocess
import sys
import unittest


@unittest.skipUnless(os.environ.get("STATA_CLI_TEST_REAL") == "1", "requires local Stata")
class StataIntegrationTest(unittest.TestCase):
    def run_stream(self, requests, *flags):
        return subprocess.run(
            [sys.executable, "-m", "stata_cli", "--no-daemon", "--edition",
             os.environ.get("STATA_CLI_TEST_EDITION", "mp"), "stream", *flags],
            text=True, input="".join(json.dumps(r) + "\n" for r in requests),
            capture_output=True, timeout=120,
        )

    def test_empirical_guides(self):
        from stata_cli.skill_registry import get_topic
        topics = ["sample-audit", "robustness", "replication", "power-analysis"]
        requests = [{"id": topic, "cmd": "run",
                     "code": re.search(r"```stata\n(.*?)\n```", get_topic(topic), re.S).group(1)}
                    for topic in topics]
        proc = self.run_stream(requests)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        replies = [json.loads(line) for line in proc.stdout.splitlines()]
        self.assertEqual([r["id"] for r in replies if r["success"]], topics)
        self.assertIn("Schools per arm = 25 and 25", replies[-1]["output"])

    def test_auto_workflow(self):
        requests = [
            {"cmd": "run", "code": "sysuse auto, clear\nregress price mpg weight"},
            {"cmd": "return", "type": "e"},
            {"cmd": "matrix", "name": "e(b)"},
            {"cmd": "data", "if": "foreign == 1", "rows": 3},
        ]
        proc = self.run_stream(requests)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        run, results, matrix, data = map(json.loads, proc.stdout.splitlines())
        self.assertTrue(run["success"])
        self.assertEqual(results["results"]["N"], 74)
        self.assertEqual(matrix["cols"], 3)
        self.assertEqual((data["total_rows"], data["rows"]), (22, 3))
        self.assertEqual(data["index"], [52, 53, 54])

    def test_error_code_and_recovery(self):
        requests = [
            {"cmd": "run", "code": 'display "中文"\ndisplay unknown_variable_xyz'},
            {"cmd": "run", "code": "display 1+1"},
        ]
        proc = self.run_stream(requests, "--keep-going")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        failure, success = map(json.loads, proc.stdout.splitlines())
        self.assertFalse(failure["success"])
        self.assertEqual(failure["return_code"], 111)
        self.assertIn("中文", failure["output"])
        self.assertTrue(success["success"])
        self.assertEqual(success["output"].splitlines()[-1], "2")
