"""Run the queue migration on the same connection as the application."""
from pathlib import Path

from alembic import command
from alembic.config import Config


def upgrade(engine):
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent))
    with engine.begin() as connection:
        cfg.attributes["connection"] = connection
        command.upgrade(cfg, "head")
