import os
import shutil
import sqlite3
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger("bloodlife.backup")

BACKUP_DIR = Path(__file__).resolve().parent.parent.parent / "backups"

def perform_database_backup(db_path: str = None) -> str:
    """
    Performs a safe, non-blocking backup of the SQLite database.
    Retains the latest 10 backup archives.
    """
    if db_path is None:
        db_path = str(Path(__file__).resolve().parent.parent.parent / "bloodlife_dev.db")

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_filename = f"bloodlife_backup_{timestamp}.db"
    backup_path = BACKUP_DIR / backup_filename

    if not os.path.exists(db_path):
        logger.warning(f"Database file not found at {db_path}. Creating initial blank backup.")
        return ""

    try:
        # Use sqlite3 online backup API to ensure ACID consistency without blocking writes
        source = sqlite3.connect(db_path)
        dest = sqlite3.connect(str(backup_path))
        with dest:
            source.backup(dest, pages=100)
        dest.close()
        source.close()

        logger.info(f"Database backup completed successfully: {backup_path}")

        # Cleanup old backups (keep latest 10)
        existing_backups = sorted(BACKUP_DIR.glob("bloodlife_backup_*.db"), key=os.path.getmtime)
        if len(existing_backups) > 10:
            for old_backup in existing_backups[:-10]:
                try:
                    old_backup.unlink()
                    logger.info(f"Pruned older backup: {old_backup.name}")
                except Exception as err:
                    logger.warning(f"Could not remove old backup {old_backup}: {err}")

        return str(backup_path)

    except Exception as exc:
        logger.error(f"Backup failed: {exc}", exc_info=True)
        # Fallback copy
        try:
            shutil.copy2(db_path, str(backup_path))
            return str(backup_path)
        except Exception as copy_err:
            logger.error(f"Fallback backup copy also failed: {copy_err}")
            raise exc

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    path = perform_database_backup()
    print(f"Backup snapshot saved to: {path}")
