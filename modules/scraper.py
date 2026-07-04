"""
Scrapes current weather conditions from wttr.in using
requests + BeautifulSoup, then extracts values with regex.
"""

import re
import requests
from bs4 import BeautifulSoup

# ── Regex patterns ────────────────────────────────────────────────────────────
TEMP_RE      = re.compile(r"([+-]?\d+)\s*°C")
HUMIDITY_RE = re.compile(r"(\d{1,3})\s*%")
WIND_RE      = re.compile(r"(\d+)\s*km/h")
CONDITION_RE = re.compile(
    r"(Sunny|Clear|Cloud|Overcast|Rain|Drizzle|Snow|Sleet|Fog|Storm|Thunder|Partly Cloudy)",
    re.IGNORECASE,
)

def scrape_current_weather(city):
    """
    Scrape wttr.in for the current conditions of a city.
    Returns a dictionary with current weather values.
    """
    url = f"https://wttr.in/{city.replace(' ', '+')}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Scraping failed for '{city}': {e}")
        return None

    # ── Parse HTML with BeautifulSoup ─────────────────────────────────────
    soup = BeautifulSoup(response.content, "html.parser")
    body  = soup.find("body")                 # weather data is inside <pre> tags

    if not body:
        print(f"Could not find weather content for '{city}'.")
        return None

    text = body.text.strip()
    print(text)

    # ── Extract values with regex ─────────────────────────────────────────
    temp      = TEMP_RE.search(text)
    humidity  = HUMIDITY_RE.search(text)
    wind      = WIND_RE.search(text)
    condition = CONDITION_RE.search(text)

    result = {
        "city":            city,
        "current_temp_c":  temp.group(0)      if temp      else "N/A",
        "humidity_percentage":    humidity.group(0)  if humidity  else "N/A",
        "wind_kmh":        wind.group(0)      if wind      else "N/A",
        "condition":       condition.group(0) if condition else "N/A",
    }

    print(f"Scraped '{city}': {result['current_temp_c']}°C, {result['condition']}")
    print(result)
    return result

scrape_current_weather('Nairobi')