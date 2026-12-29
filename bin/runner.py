"""Launch the bundled npm sources, even if an older stata-cli is on PATH."""
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit(86)
try:
    from click.core import ParameterSource  # added in Click 8
except ImportError:
    sys.exit(86)

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from stata_cli.main import main

main()
