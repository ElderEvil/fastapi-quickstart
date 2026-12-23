"""The migration CLI, run the way a user runs it: in a separate project directory."""

import os
import sqlite3
import subprocess
import sys

import pytest

MODELS = """
from sqlmodel import SQLModel

from fastapi_quickstart.models.mixins import BaseIDModel, TimestampMixin


class Hero(BaseIDModel, TimestampMixin, table=True):
    name: str


metadata = SQLModel.metadata
"""


@pytest.fixture
def migrate(tmp_path):
    (tmp_path / "heroes.py").write_text(MODELS)
    env = {**os.environ, "DB_TYPE": "sqlite", "DB_NAME": "heroes.db"}

    def run(*args: str) -> str:
        code = "from fastapi_quickstart.cli import app; app()"
        result = subprocess.run(
            [sys.executable, "-c", code, "migrate", *args],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    return run


def _tables(tmp_path) -> set[str]:
    with sqlite3.connect(tmp_path / "heroes.db") as connection:
        return {name for (name,) in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def test_init_revision_upgrade_downgrade(migrate, tmp_path):
    migrate("init", "heroes.metadata")
    migrate("revision", "add heroes")
    migrate("upgrade")
    assert "hero" in _tables(tmp_path)

    migrate("downgrade", "base")
    assert "hero" not in _tables(tmp_path)


def test_upgrade_dry_run_leaves_the_database_alone(migrate, tmp_path):
    migrate("init", "heroes.metadata")
    migrate("revision", "add heroes")
    assert "CREATE TABLE hero" in migrate("upgrade", "--dry-run")
    assert "hero" not in _tables(tmp_path)
