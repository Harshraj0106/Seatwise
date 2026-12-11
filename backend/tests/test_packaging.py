"""Vercel installs from pyproject.toml; pip users install from requirements.txt. Keep them equal."""

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _requirements():
    lines = (ROOT / "requirements.txt").read_text().splitlines()
    return sorted(l.strip() for l in lines if l.strip() and not l.startswith("#"))


def test_pyproject_dependencies_match_requirements_txt():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]

    assert sorted(project["dependencies"]) == _requirements()


def test_vercel_entrypoint_builds_the_app():
    config = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["vercel"]
    module, attr = config["entrypoint"].split(":")

    app = getattr(__import__(module), attr)

    assert any(getattr(r, "path", None) == "/api/health" for r in app.routes)
