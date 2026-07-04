"""
  Step 1 — Geocoding:   city name  →  latitude & longitude
  Step 2 — Weather:     lat/lon    →  weather data (JSON)
"""
import requests
#from config import GEOCODING_URL, OPEN_METEO_URL

# REST Architecture
GEOCODING_URL   = "https://geocoding-api.open-meteo.com/v1/search"
OPEN_METEO_URL  = "https://api.open-meteo.com/v1/forecast"

# ─── Step 1: Convert city name → latitude & longitude ────────────────────────

def get_coordinates(city):
    params = {
        "name": city,   # city name to search for
    }

    try:
        response = requests.get(GEOCODING_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()          # parse JSON response → dict
    except requests.RequestException as e:
        print(f"Geocoding failed for '{city}': {e}")
        return None

    results = data.get("results", [])   # list of matching places

    if not results:
        print(f"Could not find coordinates for '{city}'.")
        return None

    place = results[0]   # first result — best match

    coords = {
        "lat":     place.get("latitude"),
        "lon":     place.get("longitude"),
        "timezone": place.get("timezone"),
        "population": place.get("population"),
        "country": place.get("country", ""),
    }

    print(f"Found: {city}, {coords['country']} ({coords['lat']}, {coords['lon']})")
    return coords


# ─── Step 2: Fetch weather data using coordinates ─────────────────────────────

def fetch_weather(city, date_start, date_end):
    """
    Fetch daily weather data from Open-Meteo for a given city
    between date_start and date_end (format: YYYY-MM-DD).
    """

    # Step 1 — get coordinates for this city
    coords = get_coordinates(city)
    if coords is None:
        print(f"Could not find weather content for '{city}'.")
        return []

    # Step 2 — build the API request parameters
    params = {
        "latitude":   coords["lat"],
        "longitude":  coords["lon"],
        "daily": [
            "temperature_2m_max",    # max temperature of the day
            "temperature_2m_min",    # min temperature of the day
            "precipitation_sum",     # total rainfall in mm
            "wind_speed_10m_max",    # max wind speed
            "weather_code",          # weather condition code
            "sunrise",               # Sunrise
            "sunset",                # Sunset
            "daylight_duration",     # Daylight Duration
            "sunshine_duration",     # Sunshine Duration
        ],
        "current": [
            "temperature_2m",        # current temperature
            "relative_humidity_2m",  # current humidity
            "wind_speed_10m",        # current wind speed
            "weather_code",          # current condition code
            "is_day",                # is it day or Night
        ],
        "timezone":   "auto",        # auto-detect timezone for the city
        "start_date": date_start,      # YYYY-MM-DD
        "end_date":   date_end,      # YYYY-MM-DD
    }

    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()       # parse JSON → dict
    except requests.RequestException as e:
        print(f"Open-Meteo fetch failed for '{city}': {e}")
        return []
    print(data)

    #Get daily data
    daily_data = data.get("daily", {})

    dates = daily_data.get("time", [])
    tmax_list = daily_data.get("temperature_2m_max", [])
    tmin_list = daily_data.get("temperature_2m_min", [])
    prcp_list = daily_data.get("precipitation_sum", [])
    wind_list = daily_data.get("wind_speed_10m_max", [])
    code_list = daily_data.get("weather_code", [])
    sunset_list = daily_data.get("sunset", [])
    sunrise_list = daily_data.get("sunrise", [])
    dduration_list = daily_data.get("daylight_duration", [])
    sduration_list = daily_data.get("sunshine_duration", [])
    print(daily_data)

    #Get current data
    current_data = data.get("current", {})
    current = {
        "current_temp_c" : current_data.get("temperature_2m", []),
        "humidity_pct" : current_data.get("relative_humidity_2m", []),
        "wind_kmh" : current_data.get("wind_speed_10m", []),
        "condition": wmo_to_description(current_data.get("weather_code")),
        "day_night" : wmo_to_day_night(current_data.get("is_day")),
    }
    print(current)

    # ── Loop through the lists and build one dict per day ─────────────────
    records = []

    for i in range(len(dates)):  # loop using index to access all lists
        day = {
            "city": city,
            "country": coords["country"],
            "date": dates[i],
            "tmax_c": tmax_list[i] if i < len(tmax_list) else None,
            "tmin_c": tmin_list[i] if i < len(tmin_list) else None,
            "prcp_mm": prcp_list[i] if i < len(prcp_list) else None,
            "wind_kmh": wind_list[i] if i < len(wind_list) else None,

            "sunset": sunset_list[i] if i < len(sunset_list) else None,
            "sunrise": sunrise_list[i] if i < len(sunrise_list) else None,
            "dduration": dduration_list[i] if i < len(dduration_list) else None,
            "sduration": sduration_list[i] if i < len(sduration_list) else None,

            "description": code_list[i] if i < len(code_list) else None,

            # Attach current conditions to every row for easy access
            "current_temp_c": current["current_temp_c"],
            "humidity_pct": current["humidity_pct"],
            "condition": current["condition"],
            "day_night": current["day_night"],
        }
        records.append(day)
        print(records)
    print(f"Open-Meteo returned {len(records)} days for '{city}'.")
    return records


# ─── WMO weather code → human readable description ───────────────────────────

def wmo_to_description(code):
    """
    Convert a WMO weather interpretation code into a readable string.
    Open-Meteo uses these standard codes in its JSON response.
    """
    if code is None:
        return "Unknown"

    # Dictionary mapping code → description
    descriptions = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Fog",
        48: "Icy fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Heavy drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        80: "Slight showers",
        81: "Moderate showers",
        82: "Violent showers",
        95: "Thunderstorm",
        99: "Thunderstorm with hail",
    }

    return descriptions.get(int(code), f"Code {code}")

def wmo_to_day_night(code):
    """
    Convert a WMO weather interpretation code into a readable string.
    Open-Meteo uses these standard codes in its JSON response.

    Demonstrates: dictionary lookup, conditional function.
    """
    if code is None:
        return "Unknown"

    # Dictionary mapping code → description
    descriptions = {
        0: "Day",
        1: "Night",
    }

    return descriptions.get(int(code), f"Code {code}")

# get_coordinates('Nairobi')
fetch_weather('Nairobi', '2026-06-25', '2026-06-26')