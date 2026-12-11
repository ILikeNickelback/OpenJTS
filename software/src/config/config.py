"""Get base path of user's system to access config files and resources"""

# config/config.py
import json
from pathlib import Path
import sys

# This ensures the path works both in script and exe form
if getattr(sys, "frozen", False):
    # Running as compiled executable
    base_path = Path(sys._MEIPASS)  # pylint: disable=protected-access
else:
    # Running as script
    base_path = Path(__file__).parent.parent

config_path = base_path / "config" / "config.json"

with open(config_path, "r", encoding="utf-8") as f:
    config = json.load(f)


def save_config() -> None:
    """Write the in-memory ``config`` dict back to ``config.json``.

    Every module shares the same ``config`` dict, so a change made in memory
    is seen by the whole app immediately; this only makes it persist across
    restarts.
    """
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)
        f.write("\n")
