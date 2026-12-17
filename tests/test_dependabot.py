from fnmatch import fnmatchcase
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_root_dev_tools_group_excludes_runtime_dependencies():
    config = yaml.safe_load((ROOT / ".github" / "dependabot.yml").read_text())
    root_pip = next(
        update for update in config["updates"] if update["package-ecosystem"] == "pip" and update["directory"] == "/"
    )
    patterns = root_pip["groups"]["dev-tools"]["patterns"]
    dev_tools = {
        line.split("==")[0].strip()
        for line in (ROOT / "requirements-dev.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }
    runtime = {
        line.split("==")[0].strip()
        for line in (ROOT / "src" / "requirements.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    }

    assert set(patterns) == dev_tools
    assert not any(fnmatchcase(package, pattern) for package in runtime for pattern in patterns)
