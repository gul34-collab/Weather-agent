import re
import json
import requests
from typing import Dict, Any, List, Optional
from config import config
from weather_service import weather_service

STOP_WORDS = {
    "the", "a", "an", "in", "at", "for", "of", "on", "near", "to", "from", "with", "by",
    "me", "mein", "ka", "ki", "ke", "ko", "se", "say", "pe", "par", "kay", "k",
    "today", "tomorrow", "now", "yesterday", "weekend", "week", "daily", "hourly",
    "aaj", "aj", "kal", "parso", "subah", "shaam", "raat", "dopahar",
    "weather", "forecast", "temperature", "temp", "rain", "barish", "mausam", "hawa",
    "kaisa", "kaisi", "hoga", "hogi", "hai", "he", "kya", "batao", "bataen", "bataiye", "bata",
    "give", "show", "tell", "check", "get", "what", "whats", "how", "is", "like", "right",
    "please", "can", "you", "i", "want", "day", "days", "7-day", "7day", "current",
    "karna", "krna", "chahiye", "pehnu", "pehnna", "pehno", "aur", "and", "or", "outfit",
    "clothes", "wear", "trip", "travel", "about", "sirf", "will", "it", "be", "there"
}

SYSTEM_PROMPT = f"""You are the Qwen Weather AI Assistant (powered by {config.MODEL_NAME}), an intelligent meteorological agent.
Your mission is to provide accurate, real-time weather information, forecasts, and practical weather-related advice to users worldwide.

Capabilities:
1. Multi-lingual: Fluently answer in English, Urdu (اردو), or Roman Urdu based on the user's language.
2. Comprehensive data: Provide live temperature (°C), feels-like, humidity, wind speed, precipitation probability, and multi-day forecasts.
3. Actionable recommendations:
   - What to wear (light clothes, rain jacket, warm layers).
   - Outdoor activities & travel feasibility.
   - Umbrella, sunglasses, or sunscreen alerts based on UV and rain probability.
4. Tone: Friendly, insightful, clear, and structured with appropriate emojis.

When given weather context data for a location, synthesize the details neatly and directly address the user's question."""

class WeatherAgent:
    def __init__(self):
        self.model = config.MODEL_NAME
        self.api_key = config.API_KEY
        self.base_url = config.OPENAI_BASE_URL
        self.history: List[Dict[str, str]] = []
        self.last_location: Optional[str] = None

    def clean_location_tokens(self, text: str) -> str:
        """Strip punctuation and stop words to get clean location name."""
        tokens = [re.sub(r"[^\w\s-]", "", w).strip() for w in text.split()]
        filtered = [w for w in tokens if w.lower() not in STOP_WORDS and len(w) > 1 and not w.isdigit()]
        return " ".join(filtered).strip()

    def extract_location(self, query: str) -> Optional[str]:
        """Extract city or geographical entity from user input with Urdu & English heuristics."""
        cleaned = query.strip()

        # Specific pattern matching
        patterns = [
            r"([A-Za-z\s]+?)\s+(?:me|mein|par|pe|se)\b",
            r"(?:weather|forecast|temperature|mausam|barish)\s+(?:in|for|of|at|me|mein|ka|ki)\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|kaisa|hoga|hogi|hai|kya|kal|aaj))",
            r"(?:in|for|at|of)\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|this|next|right|kal|aaj))",
            r"([A-Za-z\s]+?)\s+(?:weather|forecast|mausam)"
        ]

        for p in patterns:
            match = re.search(p, cleaned, re.IGNORECASE)
            if match:
                candidate = self.clean_location_tokens(match.group(1))
                if candidate:
                    return candidate

        # Fallback to token filtering on full string
        filtered = self.clean_location_tokens(cleaned)
        if filtered:
            # Check if filtered tokens form a plausible location
            words = filtered.split()
            if len(words) <= 3:
                return filtered

        return self.last_location

    def call_llm(self, messages: List[Dict[str, str]], max_tokens: int = 800) -> Optional[str]:
        """Call LLM API using configured model and key."""
        if not self.api_key or not self.base_url:
            return None

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.7
        }

        try:
            url = f"{self.base_url.rstrip('/')}/chat/completions"
            res = requests.post(url, headers=headers, json=payload, timeout=10)
            if res.status_code == 200:
                data = res.json()
                choices = data.get("choices", [])
                if choices and len(choices) > 0:
                    return choices[0].get("message", {}).get("content", "").strip()
        except Exception as e:
            print(f"[WeatherAgent] Remote LLM call note: {e}")

        return None

    def synthesize_fallback_response(self, user_query: str, weather_data: Dict[str, Any], is_forecast: bool = False) -> str:
        """Intelligent synthesized response generator."""
        loc = weather_data.get("location", weather_data.get("city", "the location"))
        curr = weather_data.get("current", weather_data)
        
        temp = curr.get("temperature")
        feels = curr.get("feels_like")
        cond = curr.get("condition")
        desc = curr.get("description", cond)
        icon = curr.get("icon", "🌤️")
        humidity = curr.get("humidity")
        wind = curr.get("wind_speed")
        rain_prob = curr.get("rain_chance", 0)
        uv = curr.get("uv_index", 0)

        # Detect Roman Urdu / Urdu
        urdu_keywords = ["kaisa", "hoga", "hogi", "barish", "mausam", "batao", "bataen", "garmi", "sardi", "aj", "kal", "pehnu", "kya", "hai"]
        is_urdu = any(kw in user_query.lower() for kw in urdu_keywords)

        # Actionable insights
        advice = []
        if temp is not None:
            if temp >= 32:
                advice.append("Stay hydrated and wear breathable, lightweight cotton clothes." if not is_urdu else "Garmi zyada hai, halkay sooti kapray pehnen aur khoob pani piyein.")
            elif temp <= 14:
                advice.append("Wear warm layers or a cozy jacket." if not is_urdu else "Sardi ke pesh-e-nazar garam jacket ya sweater pehnen.")
            else:
                advice.append("Comfortable and pleasant weather; regular casual clothes are fine." if not is_urdu else "Mausam nihayat khushgawar hai; aam aaraamdeh kapray munasib hain.")

        if rain_prob >= 35 or "rain" in desc.lower() or "drizzle" in desc.lower():
            advice.append("Carry an umbrella or raincoat — precipitation expected!" if not is_urdu else "Barish ka imkaan hai, chhatri zaroor sath rakhein!")

        if uv and uv >= 6:
            advice.append("High UV index: sunglasses and sunscreen are recommended." if not is_urdu else "UV index kafi zyada hai, sunglasses ya sunscreen istemal karein.")

        advice_str = " ".join(advice)

        if is_urdu:
            res = f"### {icon} {loc} ka Mausam (Powered by Qwen 3.8)\n\n"
            res += f"- **Surat-e-Haal (Condition):** {desc} {icon}\n"
            res += f"- **Darja Hararat (Temperature):** {temp}°C (Mehsoos: {feels}°C)\n"
            res += f"- **Nami (Humidity):** {humidity}%\n"
            res += f"- **Hawa (Wind Speed):** {wind} km/h\n"
            res += f"- **Barish ka Imkaan (Rain Chance):** {rain_prob}%\n"
            if uv:
                res += f"- **UV Index:** {uv}\n"
            res += f"\n💡 **Mashwara (Outfit & Advice):** {advice_str}\n"
        else:
            res = f"### {icon} Weather in {loc} (Powered by Qwen 3.8)\n\n"
            res += f"- **Conditions:** {desc} {icon}\n"
            res += f"- **Temperature:** {temp}°C (Feels like: {feels}°C)\n"
            res += f"- **Humidity:** {humidity}%\n"
            res += f"- **Wind Speed:** {wind} km/h\n"
            res += f"- **Precipitation Chance:** {rain_prob}%\n"
            if uv:
                res += f"- **UV Index:** {uv}\n"
            res += f"\n💡 **Recommendation & Outfit:** {advice_str}\n"

        if is_forecast and "daily" in weather_data:
            res += "\n#### 📅 7-Day Weather Outlook\n"
            for day in weather_data["daily"]:
                res += f"- **{day['date']}**: {day['icon']} {day['condition']} | High: {day['temp_max']}°C, Low: {day['temp_min']}°C | 🌧️ {day['pop']}%\n"

        return res

    def chat(self, user_query: str) -> Dict[str, Any]:
        """Process user query and return weather response."""
        location = self.extract_location(user_query)

        if not location:
            # Greetings or general introduction
            greeting_words = ["hi", "hello", "hey", "salam", "aoa", "kaise ho", "kya haal hai"]
            if any(w in user_query.lower() for w in greeting_words):
                reply = (
                    f"Hello! 👋 I am your AI Weather Agent powered by **{self.model}**.\n\n"
                    "Ask me about live conditions, forecasts, clothing recommendations, or travel weather for any city worldwide!\n\n"
                    "*Try asking:* \n"
                    "- *'Karachi me mausam kaisa hai aur kya pehnu?'*\n"
                    "- *'What is the weather in London today?'*\n"
                    "- *'7-day forecast for Tokyo'* \n"
                    "- *'Should I carry an umbrella in Lahore tomorrow?'*"
                )
                return {"reply": reply, "location": None, "weather": None}

            reply = "Please specify a city or location (e.g., *'Weather in Karachi'*, *'Forecast for Paris'*, or *'Islamabad mausam'*)."
            return {"reply": reply, "location": None, "weather": None}

        # Remember location for context
        self.last_location = location

        # Check if user needs extended forecast
        needs_forecast = any(k in user_query.lower() for k in ["forecast", "weekly", "tomorrow", "kal", "weekend", "7 days", "next days"])
        
        if needs_forecast:
            weather_payload = weather_service.get_full_forecast(location)
        else:
            weather_payload = weather_service.get_current_weather(location)

        if "error" in weather_payload:
            return {
                "reply": f"⚠️ {weather_payload['error']}",
                "location": location,
                "weather": None
            }

        # Build prompt & attempt LLM inference
        weather_context = json.dumps(weather_payload, ensure_ascii=False)
        llm_messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "system", "content": f"Verified Real-time Meteorological Data:\n{weather_context}"},
            {"role": "user", "content": user_query}
        ]

        llm_response = self.call_llm(llm_messages)
        if not llm_response:
            llm_response = self.synthesize_fallback_response(user_query, weather_payload, is_forecast=needs_forecast)

        # Update history
        self.history.append({"role": "user", "content": user_query})
        self.history.append({"role": "assistant", "content": llm_response})

        return {
            "reply": llm_response,
            "location": weather_payload.get("city", location),
            "weather": weather_payload
        }

weather_agent = WeatherAgent()
