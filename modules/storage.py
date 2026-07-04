"""
Handles all database operations — Create, Read, Update, Delete (CRUD)
plus CSV export.
"""

import sqlite3
import pandas as pd
# from config import CSV_FILE, DB_FILE

# Output files
CSV_FILE = "weather_data.csv"
DB_FILE  = "../weather.db"

# ── Helper: get a database connection ────────────────────────────────────────

def get_connection():
    """Open and return a SQLite connection."""
    return sqlite3.connect(DB_FILE)


def init_db():
    """
    Create the weather table if it doesn't exist yet.
    Called once on app startup.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS weather (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            city              TEXT,
            country           TEXT,
            date              TEXT,
            max_temp_c        REAL,
            min_temp_c        REAL,
            precipitation_mm  REAL,
            max_wind_kmh      REAL,
            temp_range_c      REAL,
            forecast_condition TEXT,
            current_temp_c    REAL,
            humidity_pct      REAL,
            current_condition TEXT,
            comfort           TEXT
        )
    """)
    conn.commit()
    conn.close()


# ── CREATE ────────────────────────────────────────────────────────────────────

def save_database(df):
    """
    INSERT all rows from a DataFrame into the database.
    (CREATE operation)
    """
    if df.empty:
        print("  ⚠️  No data to save to database.")
        return

    init_db()
    conn   = get_connection()
    cursor = conn.cursor()

    for _, row in df.iterrows():       # loop through each DataFrame row
        cursor.execute("""
            INSERT INTO weather (
                city, country, date, max_temp_c, min_temp_c,
                precipitation_mm, max_wind_kmh, temp_range_c,
                forecast_condition, current_temp_c, humidity_pct,
                current_condition, comfort
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            row.get("City"),
            row.get("Country"),
            row.get("Date"),
            row.get("Max Temp (°C)"),
            row.get("Min Temp (°C)"),
            row.get("Precipitation (mm)"),
            row.get("Max Wind (km/h)"),
            row.get("Temp Range (°C)"),
            row.get("Forecast Condition"),
            row.get("Current Temp (°C)"),
            row.get("Humidity (%)"),
            row.get("Current Condition"),
            row.get("Comfort"),
        ))

    conn.commit()
    cursor.execute("SELECT COUNT(*) FROM weather")
    total = cursor.fetchone()[0]
    conn.close()
    print(f"  🗄️  Database saved → {DB_FILE}  ({total} total rows)")


# ── READ ──────────────────────────────────────────────────────────────────────

def read_all():
    """
    Fetch every row from the database.
    Returns a Pandas DataFrame.
    (READ operation)
    """
    init_db()
    conn = get_connection()
    df = pd.read_sql_query("SELECT * FROM weather ORDER BY city, date", conn)
    conn.close()
    return df


def read_by_city(city):
    """
    Fetch rows for a specific city.
    Returns a Pandas DataFrame.
    (READ operation — filtered)
    """
    init_db()
    conn = get_connection()
    df = pd.read_sql_query(
        "SELECT * FROM weather WHERE city = ? ORDER BY date",
        con=conn,
        params=[city]
    )
    conn.close()
    return df


def get_cities_in_db():
    """
    Return a list of unique city names currently stored in the database.
    """
    init_db()
    conn   = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT city FROM weather ORDER BY city")
    cities = [row[0] for row in cursor.fetchall()]   # list comprehension
    conn.close()
    return cities


# ── UPDATE ────────────────────────────────────────────────────────────────────

def update_record(record_id, fields: dict):
    """
    Update a single row in the database by its ID.
    `fields` is a dictionary of column names → new values.
    (UPDATE operation)
    """
    if not fields:
        return

    # Build the SET clause dynamically from the dict keys
    set_clause = ", ".join(f"{col} = ?" for col in fields.keys())
    values     = list(fields.values()) + [record_id]

    conn   = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"UPDATE weather SET {set_clause} WHERE id = ?",
        values
    )
    conn.commit()
    conn.close()


# ── DELETE ────────────────────────────────────────────────────────────────────

def delete_record(record_id):
    """
    Delete a single row by its ID.
    (DELETE operation)
    """
    conn   = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM weather WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()


def delete_city(city):
    """
    Delete ALL records for a given city.
    (DELETE operation — bulk)
    """
    conn   = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM weather WHERE city = ?", (city,))
    affected = cursor.rowcount     # how many rows were deleted
    conn.commit()
    conn.close()
    return affected


# ── CSV export ────────────────────────────────────────────────────────────────

def save_csv(df):
    """Export the DataFrame to a CSV file."""
    if df.empty:
        print("  ⚠️  No data to save to CSV.")
        return
    df.to_csv(CSV_FILE, index=False, encoding="utf-8-sig")
    print(f"  📄  CSV saved → {CSV_FILE}  ({len(df)} rows)")