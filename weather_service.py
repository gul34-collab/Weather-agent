import requests
from typing import Dict, Any, Optional, List

# WMO Weather interpretation codes (WW)
WEATHER_CODES = {
    0: {"description": "Clear sky", "icon": "☀️", "condition": "Clear"},
    1: {"description": "Mainly clear", "icon": "🌤️", "condition": "Mainly Clear"},
    2: {"description": "Partly cloudy", "icon": "⛅", "condition": "Partly Cloudy"},
    3: {"description": "Overcast", "icon": "☁️", "condition": "Overcast"},
    45: {"description": "Foggy", "icon": "🌫️", "condition": "Fog"},
    48: {"description": "Depositing rime fog", "icon": "🌫️", "condition": "Rime Fog"},
    51: {"description": "Light drizzle", "icon": "🌦️", "condition": "Light Drizzle"},
    53: {"description": "Moderate drizzle", "icon": "🌦️", "condition": "Moderate Drizzle"},
    55: {"description": "Dense drizzle", "icon": "🌧️", "condition": "Heavy Drizzle"},
    56: {"description": "Light freezing drizzle", "icon": "🌨️", "condition": "Freezing Drizzle"},
    57: {"description": "Dense freezing drizzle", "icon": "🌨️", "condition": "Freezing Drizzle"},
    61: {"description": "Slight rain", "icon": "🌦️", "condition": "Light Rain"},
    63: {"description": "Moderate rain", "icon": "🌧️", "condition": "Moderate Rain"},
    65: {"description": "Heavy rain", "icon": "🌧️", "condition": "Heavy Rain"},
    66: {"description": "Light freezing rain", "icon": "🌨️", "condition": "Freezing Rain"},
    67: {"description": "Heavy freezing rain", "icon": "🌨️", "condition": "Freezing Rain"},
    71: {"description": "Slight snowfall", "icon": "🌨️", "condition": "Light Snow"},
    73: {"description": "Moderate snowfall", "icon": "❄️", "condition": "Snow"},
    75: {"description": "Heavy snowfall", "icon": "❄️", "condition": "Heavy Snow"},
    77: {"description": "Snow grains", "icon": "❄️", "condition": "Snow Grains"},
    80: {"description": "Slight rain showers", "icon": "🌦️", "condition": "Showers"},
    81: {"description": "Moderate rain showers", "icon": "🌧️", "condition": "Showers"},
    82: {"description": "Violent rain showers", "icon": "⛈️", "condition": "Violent Showers"},
    85: {"description": "Slight snow showers", "icon": "🌨️", "condition": "Snow Showers"},
    86: {"description": "Heavy snow showers", "icon": "❄️", "condition": "Heavy Snow Showers"},
    95: {"description": "Thunderstorm", "icon": "⛈️", "condition": "Thunderstorm"},
    96: {"description": "Thunderstorm with slight hail", "icon": "⛈️", "condition": "Thunderstorm & Hail"},
    99: {"description": "Thunderstorm with heavy hail", "icon": "⛈️", "condition": "Severe Thunderstorm"}
}

def get_code_info(code: int) -> Dict[str, str]:
    return WEATHER_CODES.get(code, {"description": "Variable conditions", "icon": "🌤️", "condition": "Unknown"})

class WeatherService:
    def __init__(self):
        self.geo_url = "https://geocoding-api.open-meteo.com/v1/search"
        self.weather_url = "https://api.open-meteo.com/v1/forecast"
        self.air_url = "https://air-quality-api.open-meteo.com/v1/air-quality"

    def get_coordinates(self, location_name: str) -> Optional[Dict[str, Any]]:
        """Fetch geographical coordinates and metadata for a city/location, prioritizing largest population."""
        try:
            params = {
                "name": location_name.strip(),
                "count": 5,
                "language": "en",
                "format": "json"
            }
            res = requests.get(self.geo_url, params=params, timeout=8)
            if res.status_code == 200:
                data = res.json()
                results = data.get("results", [])
                if results:
                    # Sort by population descending to pick primary city
                    results.sort(key=lambda x: x.get("population", 0) or 0, reverse=True)
                    item = results[0]
                    return {
                        "name": item.get("name"),
                        "latitude": item.get("latitude"),
                        "longitude": item.get("longitude"),
                        "country": item.get("country", ""),
                        "country_code": item.get("country_code", ""),
                        "admin1": item.get("admin1", ""),
                        "timezone": item.get("timezone", "auto")
                    }
        except Exception as e:
            print(f"[WeatherService] Geocoding error for '{location_name}': {e}")
        return None

    def get_current_weather(self, location_name: str) -> Dict[str, Any]:
        """Fetch real-time weather details for any given city."""
        geo = self.get_coordinates(location_name)
        if not geo:
            return {"error": f"Location '{location_name}' could not be found. Please check the spelling."}

        try:
            params = {
                "latitude": geo["latitude"],
                "longitude": geo["longitude"],
                "current": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "apparent_temperature",
                    "is_day",
                    "precipitation",
                    "rain",
                    "weather_code",
                    "surface_pressure",
                    "wind_speed_10m",
                    "wind_direction_10m"
                ],
                "daily": [
                    "weather_code",
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_probability_max",
                    "uv_index_max",
                    "sunrise",
                    "sunset"
                ],
                "timezone": geo["timezone"]
            }
            res = requests.get(self.weather_url, params=params, timeout=8)
            if res.status_code == 200:
                data = res.json()
                current = data.get("current", {})
                daily = data.get("daily", {})
                
                w_code = current.get("weather_code", 0)
                code_info = get_code_info(w_code)

                high_today = daily.get("temperature_2m_max", [current.get("temperature_2m")])[0]
                low_today = daily.get("temperature_2m_min", [current.get("temperature_2m")])[0]
                uv_today = daily.get("uv_index_max", [None])[0]
                pop_today = daily.get("precipitation_probability_max", [0])[0]

                return {
                    "success": True,
                    "location": f"{geo['name']}, {geo['admin1'] + ', ' if geo['admin1'] else ''}{geo['country']}",
                    "city": geo["name"],
                    "country": geo["country"],
                    "coordinates": {"lat": geo["latitude"], "lon": geo["longitude"]},
                    "timezone": geo["timezone"],
                    "temperature": round(current.get("temperature_2m", 0), 1),
                    "feels_like": round(current.get("apparent_temperature", 0), 1),
                    "humidity": current.get("relative_humidity_2m", 0),
                    "wind_speed": current.get("wind_speed_10m", 0),
                    "wind_direction": current.get("wind_direction_10m", 0),
                    "pressure": current.get("surface_pressure", 0),
                    "precipitation": current.get("precipitation", 0),
                    "weather_code": w_code,
                    "condition": code_info["condition"],
                    "description": code_info["description"],
                    "icon": code_info["icon"],
                    "is_day": bool(current.get("is_day", 1)),
                    "temp_max": high_today,
                    "temp_min": low_today,
                    "uv_index": uv_today,
                    "rain_chance": pop_today
                }
        except Exception as e:
            return {"error": f"Failed to fetch weather data: {str(e)}"}
        
        return {"error": "Unexpected error retrieving weather."}

    def get_full_forecast(self, location_name: str) -> Dict[str, Any]:
        """Fetch current weather, 24h hourly timeline, and 7-day extended forecast."""
        geo = self.get_coordinates(location_name)
        if not geo:
            return {"error": f"Location '{location_name}' could not be found."}

        try:
            params = {
                "latitude": geo["latitude"],
                "longitude": geo["longitude"],
                "current": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "apparent_temperature",
                    "is_day",
                    "precipitation",
                    "weather_code",
                    "surface_pressure",
                    "wind_speed_10m",
                    "wind_direction_10m"
                ],
                "hourly": [
                    "temperature_2m",
                    "relative_humidity_2m",
                    "precipitation_probability",
                    "weather_code",
                    "wind_speed_10m"
                ],
                "daily": [
                    "weather_code",
                    "temperature_2m_max",
                    "temperature_2m_min",
                    "precipitation_probability_max",
                    "uv_index_max",
                    "sunrise",
                    "sunset"
                ],
                "timezone": geo["timezone"]
            }
            res = requests.get(self.weather_url, params=params, timeout=8)
            if res.status_code == 200:
                data = res.json()
                current = data.get("current", {})
                hourly = data.get("hourly", {})
                daily = data.get("daily", {})
                
                w_code = current.get("weather_code", 0)
                code_info = get_code_info(w_code)

                # 24-hour hourly slice
                hourly_list = []
                times = hourly.get("time", [])[:24]
                temps = hourly.get("temperature_2m", [])[:24]
                h_codes = hourly.get("weather_code", [])[:24]
                pops = hourly.get("precipitation_probability", [])[:24]
                
                for i in range(len(times)):
                    t_str = times[i].split("T")[-1] if "T" in times[i] else times[i]
                    c_info = get_code_info(h_codes[i] if i < len(h_codes) else 0)
                    hourly_list.append({
                        "time": t_str,
                        "temp": round(temps[i], 1) if i < len(temps) else None,
                        "icon": c_info["icon"],
                        "condition": c_info["condition"],
                        "pop": pops[i] if i < len(pops) else 0
                    })

                # 7-day forecast
                daily_list = []
                d_times = daily.get("time", [])
                d_max = daily.get("temperature_2m_max", [])
                d_min = daily.get("temperature_2m_min", [])
                d_codes = daily.get("weather_code", [])
                d_pop = daily.get("precipitation_probability_max", [])
                d_uv = daily.get("uv_index_max", [])

                for i in range(min(7, len(d_times))):
                    c_info = get_code_info(d_codes[i] if i < len(d_codes) else 0)
                    daily_list.append({
                        "date": d_times[i],
                        "temp_max": round(d_max[i], 1) if i < len(d_max) else None,
                        "temp_min": round(d_min[i], 1) if i < len(d_min) else None,
                        "icon": c_info["icon"],
                        "condition": c_info["condition"],
                        "pop": d_pop[i] if i < len(d_pop) else 0,
                        "uv": d_uv[i] if i < len(d_uv) else None
                    })

                return {
                    "success": True,
                    "location": f"{geo['name']}, {geo['admin1'] + ', ' if geo['admin1'] else ''}{geo['country']}",
                    "city": geo["name"],
                    "country": geo["country"],
                    "coordinates": {"lat": geo["latitude"], "lon": geo["longitude"]},
                    "timezone": geo["timezone"],
                    "current": {
                        "temperature": round(current.get("temperature_2m", 0), 1),
                        "feels_like": round(current.get("apparent_temperature", 0), 1),
                        "humidity": current.get("relative_humidity_2m", 0),
                        "wind_speed": current.get("wind_speed_10m", 0),
                        "pressure": current.get("surface_pressure", 0),
                        "precipitation": current.get("precipitation", 0),
                        "condition": code_info["condition"],
                        "description": code_info["description"],
                        "icon": code_info["icon"],
                        "is_day": bool(current.get("is_day", 1)),
                        "temp_max": daily_list[0]["temp_max"] if daily_list else None,
                        "temp_min": daily_list[0]["temp_min"] if daily_list else None,
                        "uv_index": daily_list[0]["uv"] if daily_list else None,
                        "rain_chance": daily_list[0]["pop"] if daily_list else 0
                    },
                    "hourly": hourly_list,
                    "daily": daily_list
                }
        except Exception as e:
            return {"error": f"Failed to fetch forecast data: {str(e)}"}

        return {"error": "Failed to fetch weather forecast."}

weather_service = WeatherService()
