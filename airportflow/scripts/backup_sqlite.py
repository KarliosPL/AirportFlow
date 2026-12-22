"""Kopia zapasowa i weryfikacja spojnosci baz SQLite (tryb lokalny / NFR-15)."""

from __future__ import annotations

import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BACKUP_ROOT = ROOT / "backups"


def backup_all() -> Path:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest_dir = BACKUP_ROOT / f"sqlite_{stamp}"
    dest_dir.mkdir(parents=True, exist_ok=True)
    db_files = sorted(DATA_DIR.glob("*.db"))
    if not db_files:
        raise FileNotFoundError(f"Brak plikow .db w katalogu {DATA_DIR}")

    for db_file in db_files:
        target = dest_dir / db_file.name
        with sqlite3.connect(str(db_file)) as src, sqlite3.connect(str(target)) as dst:
            src.backup(dst)
        # Weryfikacja spojnosci kopii
        with sqlite3.connect(str(target)) as check:
            res = check.execute("PRAGMA integrity_check").fetchone()[0]
            if res != "ok":
                shutil.rmtree(dest_dir, ignore_errors=True)
                raise RuntimeError(f"Nieprawidlowa spojnosc kopii {target}: {res}")
        print(f"  [OK] {db_file.name} -> {target.name} (integrity_check=ok)")

    print(f"Kopia zapasowa zakonczona pomyslnie: {dest_dir}")
    return dest_dir


if __name__ == "__main__":
    backup_all()
