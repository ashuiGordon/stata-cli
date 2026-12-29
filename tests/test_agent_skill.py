"""Exercise the shipped entry point without touching any real agent configuration."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from click.testing import CliRunner

from stata_cli import __version__, agent_skill, skill_registry
from stata_cli.main import cli


ROOT = Path(__file__).resolve().parents[1]


class AgentSkillTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        patcher = patch.dict(os.environ, {
            "HOME": temp.name, "USERPROFILE": temp.name, "CODEX_HOME": "",
            "CLAUDE_CONFIG_DIR": "", "STATA_CLI_AUTO_SKILL": "1",
        })
        patcher.start()
        self.addCleanup(patcher.stop)
        self.codex = self.home / ".agents/skills/stata-cli/SKILL.md"
        self.claude = self.home / ".claude/skills/stata-cli/SKILL.md"

    def invoke(self, *args, code=0, command=None):
        result = subprocess.run(
            [*(command or [sys.executable, "-m", "stata_cli"]), *args],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        return result.stdout

    def test_catalog(self):
        names = skill_registry.get_all_topic_names()
        self.assertEqual(len(set(names)), 61)
        for topic in names + ["power", "mde", "audit", "replicate", "did", "diff-in-diff"]:
            with self.subTest(topic=topic):
                result = CliRunner().invoke(cli, ["skill", topic])
                self.assertEqual(result.exit_code, 0)
                self.assertGreater(len(result.output), 100)
        self.assertTrue(agent_skill.source().read_text(encoding="utf-8").startswith("---\nname: stata-cli"))
        self.assertEqual(agent_skill.source().read_bytes(), (ROOT / "SKILL.md").read_bytes())
        self.assertEqual(json.loads((ROOT / "package.json").read_text())["version"], __version__)

    def test_wheel_in_src_uses_bundled_skill(self):
        package = self.home / "src/stata_cli"
        package.mkdir(parents=True)
        bundled = package / "SKILL.md"
        bundled.write_text("packaged")
        (self.home / "SKILL.md").write_text("unrelated project")
        with patch.object(agent_skill, "__file__", str(package / "agent_skill.py")):
            self.assertEqual(agent_skill.source(), bundled.resolve())
            bundled.unlink()
            with self.assertRaises(FileNotFoundError):
                agent_skill.source()

    def test_detect_and_register_on_first_run(self):
        self.invoke("--help")
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.claude.exists())
        (self.home / ".codex").mkdir()
        self.assertIn("missing", self.invoke("skill", "status"))
        self.assertFalse(self.codex.exists())
        self.assertEqual(self.invoke("--version").strip(), "stata-cli, version " + __version__)
        self.assertEqual(self.codex.read_bytes(), agent_skill.source().read_bytes())
        timestamp = self.codex.stat().st_mtime_ns
        self.assertFalse(self.claude.exists())
        (self.home / ".claude").mkdir()
        self.invoke("skill", "--list")
        self.assertEqual(timestamp, self.codex.stat().st_mtime_ns)
        self.assertEqual(self.codex.read_bytes(), self.claude.read_bytes())

    def test_opt_out_and_manual_controls(self):
        (self.home / ".codex").mkdir()
        os.environ["STATA_CLI_AUTO_SKILL"] = "0"
        self.invoke("--version")
        self.assertFalse(self.codex.exists())
        self.invoke("skill", "install", "--agent", "claude")
        self.assertTrue(self.claude.is_file())
        self.assertFalse(self.codex.exists())
        os.environ["STATA_CLI_AUTO_SKILL"] = "1"
        self.invoke("skill", "uninstall")
        self.invoke("--help")
        self.assertFalse(self.codex.exists())
        self.assertFalse(self.claude.exists())
        rows = json.loads(self.invoke("--json", "skill", "status"))
        self.assertEqual([row["status"] for row in rows], ["disabled", "disabled"])
        self.invoke("skill", "install")
        self.assertTrue(self.codex.is_file() and self.claude.is_file())

    def test_upgrade_and_protect_local_changes(self):
        with patch.object(agent_skill, "VERSION", "0.6.0"):
            agent_skill.manage("install")
        self.assertEqual(agent_skill.manage("status", "codex")[0]["status"], "outdated")
        self.assertEqual(agent_skill.manage("auto", "codex")[0]["status"], "updated")
        with patch.object(agent_skill, "VERSION", "0.6.0"):
            self.assertEqual(agent_skill.manage("auto", "codex")[0]["status"], "newer")
        self.claude.write_text("edited")
        self.invoke("--version")
        for action in ("install", "uninstall"):
            self.assertIn("modified", self.invoke("skill", action, "--agent", "claude", code=1))
        self.assertEqual(self.claude.read_text(), "edited")

    def test_protect_unmanaged_and_legacy_files(self):
        legacy = self.home / ".codex/skills/stata-cli/SKILL.md"
        for p in (legacy, self.claude):
            p.parent.mkdir(parents=True)
            p.write_text("private")
        self.invoke("--version")
        self.assertFalse(self.codex.exists())
        self.assertIn("protected", self.invoke("skill", "install", code=1))
        self.assertEqual(legacy.read_text(), "private")
        self.assertEqual(self.claude.read_text(), "private")

    def test_symlink_and_invalid_metadata(self):
        self.codex.parent.mkdir(parents=True)
        target = self.home / "personal.md"
        target.write_text("personal")
        try:
            self.codex.symlink_to(target)
        except OSError:
            self.skipTest("OS does not allow symlinks")
        self.claude.parent.mkdir(parents=True)
        (self.claude.parent / ".stata-cli.json").write_text("not json")
        self.assertIn("Data Operations", self.invoke("skill", "--list"))
        self.assertIn("protected", self.invoke("skill", "install", code=1))
        self.assertEqual(target.read_text(), "personal")
        self.assertFalse(self.claude.exists())

    def test_agent_isolation(self):
        (self.home / ".codex").mkdir()
        os.environ["CLAUDE_CONFIG_DIR"] = "~nonexistent-user-12345/foo"
        self.invoke("--version")
        self.assertTrue(self.codex.exists())
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.home / "alternate")
        self.invoke("skill", "install", "--agent", "claude")
        self.assertTrue((self.home / "alternate/skills/stata-cli/SKILL.md").is_file())
        self.assertFalse(self.claude.exists())

    @unittest.skipUnless(shutil.which("node"), "requires Node.js")
    def test_npm_hook_and_bundled_runner(self):
        (self.home / ".codex").mkdir()
        node = shutil.which("node")
        os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"]
        package = self.home / "node_modules/stata-cli"
        for folder in ("bin", "src"):
            shutil.copytree(ROOT / folder, package / folder)
        for filename in ("SKILL.md", "package.json"):
            shutil.copy(ROOT / filename, package)
        hook = [node, str(package / "bin/postinstall.js")]
        os.environ["npm_config_global"] = "false"
        self.invoke(command=hook)
        self.assertFalse(self.codex.exists())
        os.environ["npm_config_global"] = "true"
        nested = self.home / "node_modules/other/node_modules/stata-cli"
        shutil.copytree(package, nested)
        self.invoke(command=[node, str(nested / "bin/postinstall.js")])
        self.assertFalse(self.codex.exists())
        self.invoke(command=hook)
        self.assertEqual(self.codex.read_bytes(), (ROOT / "SKILL.md").read_bytes())
        command = [node, str(package / "bin/cli.js")]
        self.assertIn("Sample Size", self.invoke("skill", "power", command=command))
        self.assertIn(__version__, self.invoke("--version", command=command))
