"""Opt-in check using a licensed local Stata and the data extra."""

import json
import os
import subprocess
import sys
import unittest


@unittest.skipUnless(os.environ.get("STATA_CLI_TEST_REAL") == "1", "requires local Stata")
class StataIntegrationTest(unittest.TestCase):
    def test_auto_workflow(self):
        requests = [
            {"cmd": "run", "code": "sysuse auto, clear\nregress price mpg weight"},
            {"cmd": "return", "type": "e"},
            {"cmd": "matrix", "name": "e(b)"},
            {"cmd": "data", "if": "foreign == 1", "rows": 3},
        ]
        proc = subprocess.run(
            [sys.executable, "-m", "stata_cli", "--no-daemon", "--edition",
             os.environ.get("STATA_CLI_TEST_EDITION", "mp"), "stream"],
            text=True, input="".join(json.dumps(r) + "\n" for r in requests),
            capture_output=True, timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        run, results, matrix, data = map(json.loads, proc.stdout.splitlines())
        self.assertTrue(run["success"])
        self.assertEqual(results["results"]["N"], 74)
        self.assertEqual(matrix["cols"], 3)
        self.assertEqual((data["total_rows"], data["rows"]), (22, 3))
        self.assertEqual(data["index"], [52, 53, 54])
