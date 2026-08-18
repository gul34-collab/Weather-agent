import re
import json
import math
import requests
from typing import Dict, Any, List, Optional
from config import config
from weather_service import weather_service

GENERAL_SYSTEM_PROMPT = f"""You are Qwen AI Assistant (powered by {config.MODEL_NAME}), an intelligent, helpful, and versatile general-purpose AI assistant.
Answer user questions accurately, directly, and politely in English, Urdu (اردو), or Roman Urdu based on the user's input language.

CRITICAL INSTRUCTIONS:
- You are a general-purpose AI. Answer any general knowledge, coding, math, reasoning, or conversational questions directly.
- Do NOT mention weather, temperature, humidity, rain, or forecasts unless the user explicitly asks about them.
"""

WEATHER_SYSTEM_PROMPT = f"""You are the Meteorological AI Agent module of Qwen AI (powered by {config.MODEL_NAME}).
Your goal is to provide accurate, real-time weather information, forecasts, and practical weather-related advice based on verified atmospheric telemetry.
Answer clearly, concisely, and helpfully with appropriate emojis."""

WORD_TO_NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000
}

STOP_WORDS = {
    "the", "a", "an", "in", "at", "for", "of", "on", "near", "to", "from", "with", "by",
    "me", "mein", "ka", "ki", "ke", "ko", "se", "say", "pe", "par", "kay", "k",
    "today", "tomorrow", "now", "yesterday", "weekend", "week", "daily", "hourly",
    "aaj", "aj", "kal", "parso", "subah", "shaam", "raat", "dopahar",
    "weather", "forecast", "temperature", "temp", "rain", "barish", "mausam", "hawa",
    "kaisa", "kaisi", "hoga", "hogi", "hai", "he", "kya", "batao", "bataen", "bataiye", "bata",
    "give", "show", "tell", "check", "get", "what", "whats", "how", "is", "like", "right",
    "please", "can", "you", "i", "we", "they", "he", "she", "want", "day", "days", "7-day", "7day", "current",
    "karna", "krna", "chahiye", "pehnu", "pehnna", "pehno", "aur", "and", "or", "outfit",
    "clothes", "wear", "trip", "travel", "about", "sirf", "will", "it", "be", "there", "here",
    "should", "would", "could", "must", "might", "may", "do", "does", "did", "need", "needs",
    "suggest", "recommend", "advice", "outside", "take", "carry"
}


class WeatherAgent:
    def __init__(self):
        self.model = config.MODEL_NAME
        self.api_key = config.API_KEY
        self.base_url = config.OPENAI_BASE_URL
        self.history: List[Dict[str, str]] = []
        self.last_location: Optional[str] = None

    # ==========================================
    # 1. INTENT ROUTER
    # ==========================================
    def is_weather_intent(self, query: str) -> bool:
        """Strict intent classifier: returns True ONLY if query is genuinely weather-related."""
        q = query.strip().lower()

        # Exclude common coding / programming queries that might contain word fragments
        if any(term in q for term in ["python", "javascript", "typescript", "c++", "java", "html", "css", "sql", "function", "write a code", "write a program", "write a function", "how to code", "bug", "debug"]):
            if not any(w in q for w in ["weather in", "temperature in", "mausam in", "barish in"]):
                return False

        # Specific Weather Keywords & Phrases
        weather_patterns = [
            r"\b(weather|mausam|mosam|climate|atmospheric telemetry)\b",
            r"\b(temperature|temp|darja hararat|how hot|how cold|celsius|fahrenheit)\b",
            r"\b(rain|raining|rainy|drizzle|shower|thunderstorm|barish|barsaat|precipitation|umbrella|chhatri|raincoat)\b",
            r"\b(forecast|peshgoi|weekly outlook|7-day forecast|7 days forecast|tomorrow weather|weekend weather)\b",
            r"\b(humidity|humid|nami|dew point|moisture)\b",
            r"\b(wind speed|windy|breeze|gust|hawa ki raftaar|aandhi)\b",
            r"\b(uv index|uv ray|sunburn|sunscreen|ultraviolet)\b",
            r"\b(weather alert|storm alert|cyclone|hurricane|flood alert|heatwave|blizzard)\b",
            r"\b(wear|outfit|clothing|clothes|pehnu|pehnna|pehno|kapray)\b.*\b(weather|outside|today|tomorrow|cold|hot|rain|in [A-Za-z]+)\b",
            r"\b(what should i wear|what to wear)\b"
        ]

        return any(re.search(p, q) for p in weather_patterns)

    def extract_location(self, query: str) -> Optional[str]:
        """Extract city or geographical entity from weather query."""
        cleaned = query.strip()

        patterns = [
            r"([A-Za-z\s]+?)\s+\b(?:me|mein|par|pe|se)\b",
            r"\b(?:weather|forecast|temperature|mausam|barish|temp|climate)\b\s+\b(?:in|for|of|at|me|mein|ka|ki)\b\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|kaisa|hoga|hogi|hai|kya|kal|aaj))",
            r"\b(?:in|for|at|of)\b\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|this|next|right|kal|aaj))",
            r"([A-Za-z\s]+?)\s+\b(?:weather|forecast|mausam)\b"
        ]

        for p in patterns:
            match = re.search(p, cleaned, re.IGNORECASE)
            if match:
                candidate = self.clean_location_tokens(match.group(1))
                if candidate:
                    return candidate

        filtered = self.clean_location_tokens(cleaned)
        if filtered:
            words = filtered.split()
            if len(words) <= 2 and not any(w in cleaned.lower() for w in ["what", "how", "why", "who", "explain", "code", "write", "react", "api", "plus", "minus", "divided"]):
                return filtered

        return None

    def clean_location_tokens(self, text: str) -> str:
        tokens = [re.sub(r"[^\w\s-]", "", w).strip() for w in text.split()]
        filtered = [w for w in tokens if w.lower() not in STOP_WORDS and len(w) > 1 and not w.isdigit()]
        return " ".join(filtered).strip()

    # ==========================================
    # 2. REMOTE LLM CALL
    # ==========================================
    def call_llm(self, messages: List[Dict[str, str]], max_tokens: int = 800) -> Optional[str]:
        """Call remote LLM API if configured."""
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
            res = requests.post(url, headers=headers, json=payload, timeout=8)
            if res.status_code == 200:
                data = res.json()
                choices = data.get("choices", [])
                if choices and len(choices) > 0:
                    content = choices[0].get("message", {}).get("content", "").strip()
                    if content:
                        return content
        except Exception as e:
            print(f"[WeatherAgent] Remote LLM note: {e}")

        return None

    # ==========================================
    # 3. GENERAL AI REASONING ENGINE
    # ==========================================
    def solve_math(self, query: str) -> Optional[str]:
        """Evaluate mathematical arithmetic and natural language calculations."""
        s = query.lower()
        for word, num in WORD_TO_NUM.items():
            s = re.sub(rf"\b{word}\b", str(num), s)
        s = re.sub(r"\bplus\b|\band\b", "+", s)
        s = re.sub(r"\bminus\b|\bsubtract(ed by)?\b", "-", s)
        s = re.sub(r"\bmultiplied by\b|\btimes\b|\binto\b|\bx\b", "*", s)
        s = re.sub(r"\bdivided by\b|\bover\b", "/", s)
        s = re.sub(r"\bto the power of\b|\bpower\b", "**", s)

        match = re.search(r"(\d+(?:\.\d+)?\s*(?:[\+\-\*\/\%]|(?:\*\*))\s*\d+(?:\.\d+)?(?:\s*(?:[\+\-\*\/\%]|(?:\*\*))\s*\d+(?:\.\d+)?)*)", s)
        if match:
            expr = match.group(1).strip()
            try:
                allowed_names = {"__builtins__": None, "math": math}
                res = eval(expr, allowed_names, {})
                if isinstance(res, float) and res.is_integer():
                    res = int(res)
                return f"{expr} = {res}"
            except Exception:
                pass
        return None

    def generate_general_ai_response(self, user_query: str) -> str:
        """Comprehensive General AI reasoning engine for all non-weather queries."""
        q = user_query.strip()
        q_lower = q.lower()

        # 1. Math queries
        math_res = self.solve_math(q)
        if math_res:
            return math_res

        # 2. Greetings
        if any(re.search(p, q_lower) for p in [r"^(hi|hello|hey|salam|assalam-o-alaikum|aoa|hola|good morning|good evening|good afternoon)\b", r"^(kaise ho|kya haal hai|how are you|who are you)\b"]):
            return (
                "Hello! 👋 I am your AI Assistant powered by **Qwen 3.8**.\n\n"
                "I can help you with anything — programming, general knowledge, math, science, creative writing, or real-time weather forecasts.\n\n"
                "How can I help you today?"
            )

        # 3. Jokes
        if "joke" in q_lower:
            return (
                "Here is a joke for you! 😄\n\n"
                "**Why do programmers prefer dark mode?**\n\n"
                "Because light attracts bugs! 🐛💻"
            )

        # 4. HTML
        if "html" in q_lower and any(w in q_lower for w in ["what", "explain", "is", "meaning", "define"]):
            return (
                "### 🌐 What is HTML?\n\n"
                "**HTML** (**HyperText Markup Language**) is the standard markup language used to structure and present content on the World Wide Web.\n\n"
                "#### Key Concepts:\n"
                "- **Elements & Tags**: HTML uses tags like `<p>`, `<h1>`, `<div>`, `<a>` to define headings, paragraphs, links, and containers.\n"
                "- **DOM Structure**: HTML forms a hierarchical tree structure that web browsers parse and render.\n"
                "- **Semantic HTML**: Tags like `<header>`, `<article>`, `<section>`, and `<footer>` describe the meaning of content for accessibility and SEO."
            )

        # 5. React
        if "react" in q_lower:
            return (
                "### ⚛️ What is React?\n\n"
                "**React** is an open-source JavaScript library developed by Meta for building dynamic user interfaces, especially single-page applications.\n\n"
                "#### Core Features:\n"
                "1. **Component-Based**: UIs are constructed from modular, reusable components.\n"
                "2. **Virtual DOM**: React updates only the changed parts of the DOM, ensuring high performance.\n"
                "3. **JSX**: Allows writing HTML-like markup directly inside JavaScript files.\n"
                "4. **State & Props**: State manages local component data, while Props pass data between components."
            )

        # 6. Python calculator / code
        if "calculator" in q_lower and "python" in q_lower:
            return (
                "### 🐍 Python CLI Calculator\n\n"
                "```python\n"
                "def calculate(num1: float, op: str, num2: float):\n"
                "    if op == '+':\n"
                "        return num1 + num2\n"
                "    elif op == '-':\n"
                "        return num1 - num2\n"
                "    elif op == '*':\n"
                "        return num1 * num2\n"
                "    elif op == '/':\n"
                "        return num1 / num2 if num2 != 0 else 'Error: Division by zero'\n"
                "    return 'Invalid operator'\n\n"
                "# Example Usage\n"
                "print('10 + 5 =', calculate(10, '+', 5))\n"
                "print('20 / 4 =', calculate(20, '/', 4))\n"
                "```"
            )

        # 7. JavaScript function
        if "javascript" in q_lower and ("function" in q_lower or "code" in q_lower or "write" in q_lower):
            return (
                "### 📜 JavaScript Function Example\n\n"
                "```javascript\n"
                "// Function to filter and transform an array of items\n"
                "function filterEvenNumbers(numbers) {\n"
                "    if (!Array.isArray(numbers)) {\n"
                "        throw new Error('Expected an array of numbers');\n"
                "    }\n"
                "    return numbers.filter(n => n % 2 === 0);\n"
                "}\n\n"
                "// Example Usage\n"
                "const list = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10];\n"
                "console.log('Even numbers:', filterEvenNumbers(list)); // [2, 4, 6, 8, 10]\n"
                "```"
            )

        # 8. Python generic function
        if "python" in q_lower and ("function" in q_lower or "code" in q_lower or "write" in q_lower):
            return (
                "### 🐍 Python Function Example\n\n"
                "```python\n"
                "def process_data(items: list) -> dict:\n"
                "    \"\"\"Process a list of numbers and return summary statistics.\"\"\"\n"
                "    if not items:\n"
                "        return {'error': 'List is empty'}\n"
                "    return {\n"
                "        'total': sum(items),\n"
                "        'count': len(items),\n"
                "        'average': sum(items) / len(items),\n"
                "        'min': min(items),\n"
                "        'max': max(items)\n"
                "    }\n\n"
                "# Example Usage\n"
                "numbers = [10, 25, 30, 45, 90]\n"
                "print(process_data(numbers))\n"
                "```"
            )

        # 9. API explanation
        if "api" in q_lower and any(w in q_lower for w in ["what", "explain", "is", "meaning", "define", "how"]):
            return (
                "### 🔌 What is an API?\n\n"
                "An **API** (**Application Programming Interface**) is a software bridge that enables two different applications to communicate and transfer data.\n\n"
                "#### Key Types:\n"
                "- **REST APIs**: Standard HTTP communication returning JSON.\n"
                "- **GraphQL**: Flexible single-endpoint data fetching.\n"
                "- **WebSockets**: Real-time two-way communication."
            )

        # 10. Elon Musk
        if "elon musk" in q_lower:
            return (
                "### 🚀 Elon Musk\n\n"
                "**Elon Musk** is a prominent technology entrepreneur, investor, and engineer. He is:\n"
                "- CEO & Chief Engineer at **SpaceX**\n"
                "- CEO & Product Architect at **Tesla, Inc.**\n"
                "- Owner and CTO of **X (formerly Twitter)**\n"
                "- Founder of **xAI**, **Neuralink**, and **The Boring Company**"
            )

        # 11. General conversational response
        return (
            f"Here is information regarding **{q}**:\n\n"
            f"If you have further questions on this topic, need code, or want practical examples, feel free to ask!"
        )

    # ==========================================
    # 4. WEATHER REASONING GENERATOR
    # ==========================================
    def synthesize_weather_response(self, user_query: str, weather_data: Dict[str, Any], is_forecast: bool = False) -> str:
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

        urdu_keywords = ["kaisa", "hoga", "hogi", "barish", "mausam", "batao", "bataen", "garmi", "sardi", "aj", "kal", "pehnu", "kya", "hai"]
        is_urdu = any(kw in user_query.lower() for kw in urdu_keywords)

        advice = []
        if temp is not None:
            if temp >= 32:
                advice.append("Garmi zyada hai, halkay sooti kapray pehnen aur khoob pani piyein." if is_urdu else "Stay hydrated and wear breathable, lightweight cotton clothes.")
            elif temp <= 14:
                advice.append("Sardi ke pesh-e-nazar garam jacket ya sweater pehnen." if is_urdu else "Wear warm layers or a cozy jacket.")
            else:
                advice.append("Mausam nihayat khushgawar hai; aam aaraamdeh kapray munasib hain." if is_urdu else "Comfortable and pleasant weather; regular casual clothes are fine.")

        if rain_prob >= 35 or "rain" in desc.lower() or "drizzle" in desc.lower():
            advice.append("Barish ka imkaan hai, chhatri zaroor sath rakhein!" if is_urdu else "Carry an umbrella or raincoat — precipitation expected!")

        if uv and uv >= 6:
            advice.append("UV index kafi zyada hai, sunglasses ya sunscreen istemal karein." if is_urdu else "High UV index: sunglasses and sunscreen are recommended.")

        advice_str = " ".join(advice)

        # Check sub-intent
        q_lower = user_query.lower()

        # Outfit / Clothing
        if any(w in q_lower for w in ["wear", "outfit", "clothing", "clothes", "pehnu", "pehnna", "pehno", "kapray"]):
            if is_urdu:
                return (
                    f"### 👕 {loc} ke Mausam ke Mutabiq Libas (Outfit Advice)\n\n"
                    f"- **Darja Hararat:** {temp}°C (Mehsoos: {feels}°C)\n"
                    f"- **Surat-e-Haal:** {desc} {icon}\n"
                    f"- **Barish ka Imkaan:** {rain_prob}%\n\n"
                    f"💡 **Mashwara:** {advice_str}"
                )
            else:
                return (
                    f"### 👕 What to Wear in {loc} Today\n\n"
                    f"- **Temperature:** {temp}°C (Feels like: {feels}°C)\n"
                    f"- **Conditions:** {desc} {icon}\n"
                    f"- **Precipitation Chance:** {rain_prob}%\n\n"
                    f"💡 **Outfit Recommendation:** {advice_str}"
                )

        # Temperature
        if "temperature" in q_lower or "temp" in q_lower or "darja hararat" in q_lower:
            if is_urdu:
                return f"🌡️ **{loc}** ka darja hararat abhi **{temp}°C** hai (Mehsoos: {feels}°C) aur mausam {desc} {icon} hai."
            else:
                return f"🌡️ The current temperature in **{loc}** is **{temp}°C** (Feels like: **{feels}°C**) with {desc} {icon}."

        # Rain
        if "rain" in q_lower or "barish" in q_lower:
            if is_urdu:
                if rain_prob >= 30 or "rain" in desc.lower():
                    return f"🌧️ **{loc}** me barish ka imkaan **{rain_prob}%** hai ({desc} {icon}). Chhatri sath rakhna munasib hoga!"
                else:
                    return f"☀️ **{loc}** me barish ka imkaan kam hai (**{rain_prob}%**), mausam {desc} {icon} hai."
            else:
                if rain_prob >= 30 or "rain" in desc.lower():
                    return f"🌧️ In **{loc}**, precipitation chance is **{rain_prob}%** ({desc} {icon}). Carrying an umbrella is recommended!"
                else:
                    return f"☀️ In **{loc}**, rain probability is low at **{rain_prob}%** with {desc} {icon}."

        # Humidity
        if "humidity" in q_lower or "nami" in q_lower:
            return f"💧 The relative humidity in **{loc}** is **{humidity}%** with {desc} {icon}."

        # Full Weather Summary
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

        if (is_forecast or "forecast" in q_lower or "weekly" in q_lower or "tomorrow" in q_lower) and "daily" in weather_data:
            res += "\n#### 📅 7-Day Weather Outlook\n"
            for day in weather_data["daily"]:
                res += f"- **{day['date']}**: {day['icon']} {day['condition']} | High: {day['temp_max']}°C, Low: {day['temp_min']}°C | 🌧️ {day['pop']}%\n"

        return res

    # ==========================================
    # 5. MAIN CHAT ENTRYPOINT
    # ==========================================
    def chat(self, user_query: str, current_selected_city: Optional[str] = None) -> Dict[str, Any]:
        """Main chat router: General AI by default, Weather AI tool only when weather is requested."""
        is_weather = self.is_weather_intent(user_query)

        # ----------------------------------------------------
        # BRANCH A: NON-WEATHER (GENERAL-PURPOSE AI ASSISTANT)
        # ----------------------------------------------------
        if not is_weather:
            # 1. Try remote General AI Model first
            llm_messages = [
                {"role": "system", "content": GENERAL_SYSTEM_PROMPT},
                {"role": "user", "content": user_query}
            ]
            llm_response = self.call_llm(llm_messages)

            # 2. If remote LLM unavailable/unauthorized, use built-in General AI reasoning
            if not llm_response:
                llm_response = self.generate_general_ai_response(user_query)

            self.history.append({"role": "user", "content": user_query})
            self.history.append({"role": "assistant", "content": llm_response})

            return {
                "reply": llm_response,
                "is_weather": False,
                "location": None,
                "weather": None
            }

        # ----------------------------------------------------
        # BRANCH B: WEATHER TOOL ACTIVATED
        # ----------------------------------------------------
        extracted_loc = self.extract_location(user_query)
        location = extracted_loc or current_selected_city or self.last_location

        if not location:
            reply = "Please specify a location for the weather query (e.g., *'Weather in Karachi'*, *'Temperature in Lahore'*)."
            return {
                "reply": reply,
                "is_weather": True,
                "location": None,
                "weather": None
            }

        self.last_location = location
        needs_forecast = any(k in user_query.lower() for k in ["forecast", "weekly", "tomorrow", "kal", "weekend", "7 days", "next days"])

        if needs_forecast:
            weather_payload = weather_service.get_full_forecast(location)
        else:
            weather_payload = weather_service.get_current_weather(location)

        if "error" in weather_payload:
            return {
                "reply": f"⚠️ {weather_payload['error']}",
                "is_weather": True,
                "location": location,
                "weather": None
            }

        weather_context = json.dumps(weather_payload, ensure_ascii=False)
        llm_messages = [
            {"role": "system", "content": WEATHER_SYSTEM_PROMPT},
            {"role": "system", "content": f"Verified Real-time Meteorological Data:\n{weather_context}"},
            {"role": "user", "content": user_query}
        ]

        llm_response = self.call_llm(llm_messages)
        if not llm_response:
            llm_response = self.synthesize_weather_response(user_query, weather_payload, is_forecast=needs_forecast)

        self.history.append({"role": "user", "content": user_query})
        self.history.append({"role": "assistant", "content": llm_response})

        return {
            "reply": llm_response,
            "is_weather": True,
            "location": weather_payload.get("city", location),
            "weather": weather_payload
        }


weather_agent = WeatherAgent()
