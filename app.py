"""
A browser-based user interface built with Streamlit.

Tabs:
  Fetch Weather  — scrape + fetch new data for any cities
  View Data      — browse everything stored in the database  (READ)
  Edit Record   — update a specific row's values            (UPDATE)
  Delete Data   — remove a record or a whole city           (DELETE)
  Export CSV     — download current database as a CSV file
"""

import streamlit as st
from datetime import date, timedelta, datetime

# ── Import our own modules (packages) ────────────────────────────────────────
from modules.scraper import scrape_current_weather
from modules.api import fetch_weather
from modules.processor import merge_and_analyse
from modules.storage import (
    init_db, save_database,
    read_all, read_by_city, get_cities_in_db,
    update_record, delete_record, delete_city,
)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Weather Data App",
    page_icon="🌦",
    layout="wide",
)

# Initialize the database table on startup
init_db()

# ── Header ────────────────────────────────────────────────────────────────────
st.title("🌦 Weather Data App")
st.caption("Fetch · Store · View · Edit · Delete weather data from Open-Meteo & wttr.in")
st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "🌍 Fetch Weather",
    "📋 View Data",
    "✏️  Edit Record",
    "🗑️  Delete Data",
    "📥 Export CSV"
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — FETCH WEATHER  (CREATE)
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.header("Fetch New Weather Data")
    st.write("Enter city names below, choose a date range, and hit **Fetch**.")

    # ── City input ────────────────────────────────────────────────────────
    city_input = st.text_area(
        "Cities (one per line)",
        placeholder="Nairobi\nPretoria\nLagos",
        height=120,
    )

    # ── Date range ────────────────────────────────────────────────────────
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("Start date", value=date.today() - timedelta(days=7))
    with col2:
        end_date = st.date_input("End date", value=date.today())

    # ── Fetch button ──────────────────────────────────────────────────────
    if st.button("🌍 Fetch Weather", type="primary"):

        # Parse city names from the text area into a list
        cities = [c.strip().title() for c in city_input.splitlines() if c.strip()]

        if not cities:
            st.warning("Please enter at least one city.")
        elif start_date > end_date:
            st.warning("End date must be after start date.")
        else:
            all_records = []  # list of dicts — one per city per day

            progress = st.progress(0, text="Starting...")

            for i, city in enumerate(cities):  # loop with index for progress bar
                progress.progress(
                    int((i / len(cities)) * 80),
                    text=f"Fetching {city}..."
                )

                # Open-Meteo API → current + forecast
                records = fetch_weather(
                    city,
                    start_date.strftime("%Y-%m-%d"),
                    end_date.strftime("%Y-%m-%d"),
                )

                # BeautifulSoup scraper → extra current conditions
                scraped = scrape_current_weather(city)
                if scraped and scraped.get("condition") != "N/A":
                    for rec in records:
                        print(rec)
                        print(type(rec))
                        rec["condition"] = scraped.get("condition", rec.get("condition"))

                all_records.extend(records)

            progress.progress(85, text="Processing with Pandas...")

            # Merge + clean with Pandas
            df = merge_and_analyse(all_records)

            progress.progress(95, text="Saving to database...")

            if df.empty:
                st.error("No data returned. Check city names and try again.")
            else:
                save_database(df)
                progress.progress(100, text="Done!")
                st.success(f"✅ Saved {len(df)} rows for {len(cities)} city/cities.")
                st.dataframe(df, use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — VIEW DATA  (READ)
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.header("View Stored Weather Data")

    cities_in_db = get_cities_in_db()  # list of city names from db

    if not cities_in_db:
        st.info("No data in the database yet. Go to **Fetch Weather** to add some.")
    else:
        # ── Filter by city ────────────────────────────────────────────────
        filter_choice = st.selectbox(
            "Filter by city",
            options=["All cities"] + cities_in_db,
        )

        # Conditional: fetch all or just one city
        if filter_choice == "All cities":
            df = read_all()
        else:
            df = read_by_city(filter_choice)

        st.write(f"Showing **{len(df)} rows**")
        st.dataframe(df, use_container_width=True)

        # ── Quick stats ───────────────────────────────────────────────────
        if not df.empty:
            st.subheader("Quick Statistics")
            numeric_cols = df.select_dtypes(include="number").drop(columns=["id"], errors="ignore")
            st.dataframe(numeric_cols.describe().round(1), use_container_width=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — EDIT RECORD  (UPDATE)
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.header("Edit a Record")
    st.write("Select a record by its ID and update any of its values.")

    df_all = read_all()

    if df_all.empty:
        st.info("No records in the database yet.")
    else:
        # ── Pick a record ID ──────────────────────────────────────────────
        record_ids = df_all["id"].tolist()  # list of all IDs
        selected_id = st.selectbox("Select record ID to edit", options=record_ids)

        # Find the matching row — returns a dict
        row = df_all[df_all["id"] == selected_id].iloc[0].to_dict()

        st.write(f"**Editing:** {row.get('city')} — {row.get('date')}")
        st.divider()

        # ── Editable fields ───────────────────────────────────────────────
        col1, col2, col3 = st.columns(3)

        with col1:
            new_max_temp = st.number_input(
                "Max Temp (°C)",
                value=float(row.get("max_temp_c") or 0),
                step=0.1,
            )
            new_min_temp = st.number_input(
                "Min Temp (°C)",
                value=float(row.get("min_temp_c") or 0),
                step=0.1,
            )

        with col2:
            new_precip = st.number_input(
                "Precipitation (mm)",
                value=float(row.get("precipitation_mm") or 0),
                step=0.1,
            )
            new_wind = st.number_input(
                "Max Wind (km/h)",
                value=float(row.get("max_wind_kmh") or 0),
                step=0.1,
            )

        with col3:
            new_condition = st.text_input(
                "Forecast Condition",
                value=str(row.get("forecast_condition") or ""),
            )
            new_humidity = st.number_input(
                "Humidity (%)",
                value=float(row.get("humidity_pct") or 0),
                step=1.0,
            )

        # ── Save changes button ───────────────────────────────────────────
        if st.button("💾 Save Changes", type="primary"):
            updated_fields = {
                "max_temp_c": new_max_temp,
                "min_temp_c": new_min_temp,
                "precipitation_mm": new_precip,
                "max_wind_kmh": new_wind,
                "forecast_condition": new_condition,
                "humidity_pct": new_humidity,
                "temp_range_c": round(new_max_temp - new_min_temp, 1),
            }
            update_record(selected_id, updated_fields)
            st.success(f"✅ Record {selected_id} updated successfully.")
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — DELETE DATA  (DELETE)
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.header("Delete Data")

    cities_in_db = get_cities_in_db()

    if not cities_in_db:
        st.info("No data in the database yet.")
    else:
        # ── Option 1: delete a single record by ID ────────────────────────
        st.subheader("Delete a Single Record")
        df_for_delete = read_all()
        del_id = st.selectbox("Select record ID to delete", options=df_for_delete["id"].tolist())

        # Show the row so the user knows what they're deleting
        preview = df_for_delete[df_for_delete["id"] == del_id][
            ["id", "city", "date", "max_temp_c", "forecast_condition"]]
        st.dataframe(preview, use_container_width=True)

        if st.button("🗑️ Delete this record", type="secondary"):
            delete_record(del_id)
            st.success(f"✅ Record {del_id} deleted.")
            st.rerun()

        st.divider()

        # ── Option 2: delete ALL records for a city ───────────────────────
        st.subheader("Delete All Records for a City")
        city_to_delete = st.selectbox("Select city to remove", options=cities_in_db)

        st.warning(f"This will permanently delete **all** records for **{city_to_delete}**.")

        if st.button(f"🗑️ Delete all {city_to_delete} records", type="secondary"):
            count = delete_city(city_to_delete)
            st.success(f"✅ Deleted {count} records for {city_to_delete}.")
            st.rerun()

# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — EXPORT CSV
# ══════════════════════════════════════════════════════════════════════════════
with tab5:
    st.header("Export to CSV")
    st.write("Download everything currently in the database as a CSV file.")

    df_export = read_all()

    if df_export.empty:
        st.info("No data to export yet.")
    else:
        st.write(f"**{len(df_export)} rows** ready to export.")
        st.dataframe(df_export, use_container_width=True)

        # Convert DataFrame to CSV bytes for download
        csv_bytes = df_export.to_csv(index=False, encoding="utf-8").encode("utf-8")

        st.download_button(
            label="📥 Download CSV",
            data=csv_bytes,
            file_name="weather_data.csv",
            mime="text/csv",
            type="primary",
        )