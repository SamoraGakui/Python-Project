"""
main.py — Weather Data App
===========================
Collects weather data from:
  • Open-Meteo REST API   (current weather + 7-day forecast, no key needed)
  • wttr.in via BeautifulSoup scraping (extra current conditions)

Saves results to a CSV file and a SQLite database.

"""

from datetime import date, timedelta

from modules.user_input import get_cities
from modules.api        import fetch_weather
from modules.scraper    import scrape_current_weather
from modules.processor  import merge_and_analyse
from modules.storage    import save_csv, save_database


def main():
    print("=" * 48)
    print("   🌦  Weather Data App")
    print("=" * 48)

    # ── 1. Get cities from the user ───────────────────────────────────────
    cities = get_cities()

    # ── 2. Set date range (last 7 days) ───────────────────────────────────
    end_date   = date.today().strftime("%Y-%m-%d")
    start_date = (date.today() - timedelta(days=7)).strftime("%Y-%m-%d")
    print(f"Fetching data from {start_date} to {end_date}\n")

    all_records = []    # list of dicts — one per city per day

    # ── 3. Fetch data for each city ───────────────────────────────────────
    for city in cities:
        print(f"── {city} ──────────────────────────────")

        # Open-Meteo API → current + 7-day forecast (JSON)
        records = fetch_weather(city, start_date, end_date)

        # BeautifulSoup scraper → extra current conditions from wttr.in
        scraped = scrape_current_weather(city)

        # If scraping worked, update the current condition on all rows
        if scraped and scraped.get("condition") != "N/A":
            for rec in records:
                rec["condition"] = scraped.get("condition", rec.get("condition"))

        all_records.extend(records)

    # ── 4. Clean and analyse with Pandas ──────────────────────────────────
    print("\n── Processing data ──────────────────────────")
    df = merge_and_analyse(all_records)

    if df.empty:
        print("\n⚠️  No data collected. Check your city names and internet connection.")
        return

    # ── 5. Save to CSV and SQLite ─────────────────────────────────────────
    print("── Saving results ───────────────────────────")
    save_csv(df)
    save_database(df)

    print("\n✅  Done!\n")


if __name__ == "__main__":
    main()