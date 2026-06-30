import sqlite3
from datetime import datetime

DB_PATH = "freshplantia.db"

def init_db():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp    TEXT NOT NULL,
                moisture     INTEGER NOT NULL,
                tank         INTEGER NOT NULL,
                pump_active  INTEGER NOT NULL DEFAULT 0
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS alerts (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp  TEXT NOT NULL,
                type       TEXT NOT NULL,
                message    TEXT NOT NULL,
                seen       INTEGER NOT NULL DEFAULT 0,
                plant_id   INTEGER
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS plants (
                id                       INTEGER PRIMARY KEY AUTOINCREMENT,
                name                     TEXT NOT NULL,
                moisture_threshold       INTEGER NOT NULL DEFAULT 500,
                watering_interval_hours  INTEGER NOT NULL DEFAULT 24,
                pump_ml_per_cycle        INTEGER NOT NULL DEFAULT 50,
                tank_volume_ml           INTEGER NOT NULL DEFAULT 1000,
                tank_cycles_used         INTEGER NOT NULL DEFAULT 0,
                last_watered_at          TEXT,
                active                   INTEGER NOT NULL DEFAULT 0
            )
        """)
        con.execute("""
            CREATE TABLE IF NOT EXISTS wet_phases (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                cause     TEXT NOT NULL,
                plant_id  INTEGER
            )
        """)
        # Migration: add new columns to existing databases
        # Migration: alerts.plant_id
        try:
            con.execute("ALTER TABLE alerts ADD COLUMN plant_id INTEGER")
        except Exception:
            pass
        for col, definition in [
            ("watering_interval_hours", "INTEGER NOT NULL DEFAULT 24"),
            ("pump_ml_per_cycle",       "INTEGER NOT NULL DEFAULT 50"),
            ("tank_volume_ml",          "INTEGER NOT NULL DEFAULT 1000"),
            ("tank_cycles_used",        "INTEGER NOT NULL DEFAULT 0"),
            ("last_watered_at",         "TEXT"),
        ]:
            try:
                con.execute(f"ALTER TABLE plants ADD COLUMN {col} {definition}")
            except Exception:
                pass
        # Ensure at least one default plant exists
        row = con.execute("SELECT COUNT(*) FROM plants").fetchone()
        if row[0] == 0:
            con.execute(
                "INSERT INTO plants (name, moisture_threshold, watering_interval_hours, pump_ml_per_cycle, active) VALUES (?,?,?,?,1)",
                ("Standardpflanze", 500, 24, 50)
            )

# --- Readings & Alerts ---

def save_reading(moisture: int, tank: int, pump_active: bool):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO readings (timestamp, moisture, tank, pump_active) VALUES (?,?,?,?)",
            (datetime.now().isoformat(), moisture, tank, int(pump_active))
        )

def save_alert(type: str, message: str, plant_id: int = None):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO alerts (timestamp, type, message, plant_id) VALUES (?,?,?,?)",
            (datetime.now().isoformat(), type, message, plant_id)
        )

def get_latest(limit: int = 50):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]

def get_last_reading():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute(
            "SELECT * FROM readings ORDER BY id DESC LIMIT 1"
        ).fetchone()
    return dict(row) if row else None

def get_unseen_alerts():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT * FROM alerts WHERE seen = 0 ORDER BY id DESC"
        ).fetchall()
    return [dict(r) for r in rows]

def mark_alerts_seen():
    with sqlite3.connect(DB_PATH) as con:
        con.execute("UPDATE alerts SET seen = 1 WHERE seen = 0")

# --- Plants ---

def get_all_plants():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute("SELECT * FROM plants ORDER BY id").fetchall()
    return [dict(r) for r in rows]

def get_active_plant():
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM plants WHERE active = 1 LIMIT 1").fetchone()
    return dict(row) if row else None

def create_plant(name: str, moisture_threshold: int, watering_interval_hours: int, pump_ml_per_cycle: int, tank_volume_ml: int) -> int:
    with sqlite3.connect(DB_PATH) as con:
        cur = con.execute(
            "INSERT INTO plants (name, moisture_threshold, watering_interval_hours, pump_ml_per_cycle, tank_volume_ml) VALUES (?,?,?,?,?)",
            (name, moisture_threshold, watering_interval_hours, pump_ml_per_cycle, tank_volume_ml)
        )
    return cur.lastrowid

def update_plant(plant_id: int, name: str, moisture_threshold: int, watering_interval_hours: int, pump_ml_per_cycle: int, tank_volume_ml: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "UPDATE plants SET name=?, moisture_threshold=?, watering_interval_hours=?, pump_ml_per_cycle=?, tank_volume_ml=? WHERE id=?",
            (name, moisture_threshold, watering_interval_hours, pump_ml_per_cycle, tank_volume_ml, plant_id)
        )

def save_wet_phase(plant_id: int, cause: str):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "INSERT INTO wet_phases (timestamp, cause, plant_id) VALUES (?,?,?)",
            (datetime.now().isoformat(), cause, plant_id)
        )

def get_wet_phases(plant_id: int, limit: int = 20):
    with sqlite3.connect(DB_PATH) as con:
        con.row_factory = sqlite3.Row
        rows = con.execute(
            "SELECT * FROM wet_phases WHERE plant_id=? ORDER BY id DESC LIMIT ?",
            (plant_id, limit)
        ).fetchall()
    return [dict(r) for r in rows]

def increment_tank_cycles(plant_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("UPDATE plants SET tank_cycles_used = tank_cycles_used + 1 WHERE id=?", (plant_id,))

def reset_tank_cycles(plant_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("UPDATE plants SET tank_cycles_used = 0 WHERE id=?", (plant_id,))

def update_last_watered(plant_id: int, timestamp: str):
    with sqlite3.connect(DB_PATH) as con:
        con.execute(
            "UPDATE plants SET last_watered_at=? WHERE id=?",
            (timestamp, plant_id)
        )

def delete_plant(plant_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM plants WHERE id=?", (plant_id,))
        # If deleted plant was active, activate first remaining plant
        row = con.execute("SELECT COUNT(*) FROM plants WHERE active=1").fetchone()
        if row[0] == 0:
            con.execute("UPDATE plants SET active=1 WHERE id=(SELECT MIN(id) FROM plants)")

def set_active_plant(plant_id: int):
    with sqlite3.connect(DB_PATH) as con:
        con.execute("UPDATE plants SET active=0")
        con.execute("UPDATE plants SET active=1 WHERE id=?", (plant_id,))
