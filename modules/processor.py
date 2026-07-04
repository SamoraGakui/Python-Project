"""
Takes the list of daily records from Open-Meteo and uses
Pandas to clean, enrich, and analyse the data.
"""

import pandas as pd

def merge_and_analyse(records):
    """
    Accept the flat list of daily weather records (from Open-Meteo)
    and return a cleaned, enriched Pandas DataFrame ready for export.
    """

    if not records:
        return pd.DataFrame()

    # ── Create a DataFrame from the list of dicts ──────────────────────────
    df = pd.DataFrame(records)

    # ── Rename columns to be human friendly ───────────────────────────────
    df.rename(columns={
        "city":           "City",
        "country":        "Country",
        "date":           "Date",
        "tmax_c":         "Max Temp (°C)",
        "tmin_c":         "Min Temp (°C)",
        "prcp_mm":        "Precipitation (mm)",
        "wind_kmh":       "Max Wind (km/h)",
        "dduration":      "Daylight Duration",
        "sduration":      "Sunshine Duration",
        "description":    "Forecast Condition",
        "current_temp_c": "Current Temp (°C)",
        "humidity_pct":   "Humidity (%)",
        "condition":      "Current Condition",
        "day_night":      "Dar or Night",
    }, inplace=True)

    # ── Convert numeric columns to proper numbers ──────────────────────────
    for col in ["Max Temp (°C)", "Min Temp (°C)", "Precipitation (mm)", "Max Wind (km/h)"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # ── Add a temperature range column ─────────────────────────────────────
    df["Temp Range (°C)"] = (df["Max Temp (°C)"] - df["Min Temp (°C)"]).round(1)

    # ── Add comfort label using apply() + conditional function ─────────────
    df["Comfort"] = df["Max Temp (°C)"].apply(comfort_label)

    # ── Sort by city then date ──────────────────────────────────────────────
    df.sort_values(["City", "Date"], inplace=True, ignore_index=True)

    # ── Print a quick stats summary to the terminal ────────────────────────
    print("\n── Summary Statistics ──────────────────────────")
    print(df[["Max Temp (°C)", "Min Temp (°C)", "Precipitation (mm)"]].describe().round(1))
    print("────────────────────────────────────────────────\n")

    return df


def comfort_label(temp):
    """Classify a temperature into a comfort label."""
    if pd.isna(temp):  return "Unknown"
    elif temp < 0:     return "Freezing"
    elif temp < 10:    return "Cold"
    elif temp < 18:    return "Cool"
    elif temp < 25:    return "Comfortable"
    elif temp < 32:    return "Warm"
    else:              return "Hot"