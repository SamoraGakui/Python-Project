"""
modules/user_input.py
─────────────────────
Collects city names from the user at runtime.
Demonstrates: lists, loops, conditional functions, regex.
"""

import re

# Regex: city name must contain only letters, spaces, hyphens, apostrophes
CITY_PATTERN = re.compile(r"^[A-Za-z][A-Za-z\s'\-]{1,50}$")


def get_cities():
    """
    Ask the user to type in city names one by one.
    Returns a list of validated city name strings.
    """
    print("\nEnter the cities you want weather data for.")
    print("Press Enter with no input when you are done.\n")

    cities = []   # empty list — will be filled by the loop

    while True:
        city = input(f"  City #{len(cities) + 1}: ").strip()

        # ── Stop condition ───────────────────────────────────────────────
        if city == "" and len(cities) == 0:
            print("  ⚠️  Please enter at least one city.\n")
            continue

        if city == "":
            break

        # ── Validate with regex ──────────────────────────────────────────
        if not CITY_PATTERN.match(city):
            print(f"  ❌  '{city}' is not a valid city name. Try again.\n")
            continue

        # ── Duplicate check ──────────────────────────────────────────────
        if city.title() in cities:
            print(f"  ⚠️  '{city}' is already in your list.\n")
            continue

        cities.append(city.title())   # store in Title Case
        print(f"  ✅  Added '{city.title()}'\n")

    print(f"\n📋  Cities selected: {cities}\n")
    return cities