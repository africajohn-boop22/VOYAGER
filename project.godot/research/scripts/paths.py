import os
from pathlib import Path

# Root of the research directory
RESEARCH_ROOT = Path(__file__).resolve().parent.parent

CONFIG_DIR = RESEARCH_ROOT / "config"
DATA_DIR = RESEARCH_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EXPORTS_DIR = DATA_DIR / "exports"
CACHE_DIR = RESEARCH_ROOT / "cache"
CHECKPOINTS_DIR = RESEARCH_ROOT / "checkpoints"
LOGS_DIR = RESEARCH_ROOT / "logs"
DATABASE_DIR = RESEARCH_ROOT / "database"

def ensure_dirs():
    """Ensure all required directories exist."""
    for path in [CONFIG_DIR, RAW_DIR, PROCESSED_DIR, EXPORTS_DIR, CACHE_DIR, CHECKPOINTS_DIR, LOGS_DIR, DATABASE_DIR]:
        path.mkdir(parents=True, exist_ok=True)