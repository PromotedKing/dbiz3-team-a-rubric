"""Build the SQLite database from the schema and the seed (specs/001-alr-core/research.md R2).

data/ is read-only: the schema and the CSV files are executed / loaded as they are,
in filename order, which is foreign-key order (data/data-model-MB360.md §10)."""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "data" / "schema" / "schema-MB360.sql"
SEED_DIR = ROOT / "data" / "seed"


def build(path: str = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    conn.execute("PRAGMA foreign_keys = ON")
    load_seed(conn)
    return conn


def schema_sql() -> dict[str, str]:
    """Each table the schema creates, with its CREATE statement as SQLite keeps it (columns and checks included)."""
    probe = sqlite3.connect(":memory:")
    probe.executescript(SCHEMA.read_text(encoding="utf-8"))
    tables = dict(probe.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall())
    probe.close()
    return tables


def matches_schema(conn: sqlite3.Connection) -> bool:
    """D-161 (proposed, research R15): a database file holds every table of the schema exactly as the schema creates it
    now — a file built before a column or a check was added (no new table) does not match. Other tables are ignored."""
    have = dict(conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall())
    return all(have.get(name) == sql for name, sql in schema_sql().items())


def columns(conn: sqlite3.Connection) -> set[tuple[str, str]]:
    """Every (table, column) of a database."""
    tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    return {(t, c[1]) for t in tables for c in conn.execute(f'PRAGMA table_info("{t}")')}


def schema_columns() -> set[tuple[str, str]]:
    """Every (table, column) the schema creates — a new column (e.g. D-153 CONSENT_RECORD.mood_sharing) is a schema change too."""
    probe = sqlite3.connect(":memory:")
    probe.executescript(SCHEMA.read_text(encoding="utf-8"))
    found = columns(probe)
    probe.close()
    return found


def open_file(path: str) -> sqlite3.Connection:
    """An existing database file of mb360.server."""
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def load_seed(conn: sqlite3.Connection) -> None:
    for csv_path in sorted(SEED_DIR.glob("[0-9][0-9]_*.csv")):
        table = csv_path.stem.split("_", 1)[1]
        with csv_path.open(encoding="utf-8", newline="") as f:
            reader = csv.reader(f)
            header = next(reader)
            rows = [[None if cell == "" else cell for cell in row] for row in reader]
        cols = ", ".join(header)
        marks = ", ".join("?" for _ in header)
        conn.executemany(f"INSERT INTO {table} ({cols}) VALUES ({marks})", rows)
    conn.commit()
