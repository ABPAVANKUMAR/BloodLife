import os
import shutil
import sys
import tempfile
from pathlib import Path


_TEST_DATABASE_DIR = Path(tempfile.mkdtemp(prefix="bloodlife-pytest-"))
_TEST_DATABASE_PATH = _TEST_DATABASE_DIR / "bloodlife-tests.sqlite3"

# Always override external configuration so tests can never touch Neon or another configured database.
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DATABASE_PATH.as_posix()}"


def pytest_unconfigure(config):
    database_module = sys.modules.get("app.db.database")
    if database_module is not None and database_module.engine is not None:
        database_module.engine.dispose()
    shutil.rmtree(_TEST_DATABASE_DIR)
