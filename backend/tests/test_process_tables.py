"""Each process (API, engine, jobs) knows every table: a foreign key to a table it never imported breaks the first write."""

import subprocess
import sys

import pytest

CHECK = """
import importlib, sys
importlib.import_module(sys.argv[1])
from sqlalchemy.orm import configure_mappers
from sqlalchemy.sql.ddl import sort_tables
from app.db.base import Base
configure_mappers()
sort_tables(Base.metadata.tables.values())
"""


@pytest.mark.parametrize("module", ["app.main", "app.worker", "app.jobs_worker"])
def test_process_resolves_every_foreign_key(module: str) -> None:
    result = subprocess.run([sys.executable, "-c", CHECK, module], capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr[-2000:]
