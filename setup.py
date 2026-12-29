"""Include the repository's single SKILL.md in Python wheels."""
from pathlib import Path

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildWithAgentSkill(build_py):
    def run(self):
        super().run()
        if not getattr(self, "editable_mode", False):
            self.copy_file("SKILL.md", str(Path(self.build_lib) / "stata_cli" / "SKILL.md"))


setup(cmdclass={"build_py": BuildWithAgentSkill})
