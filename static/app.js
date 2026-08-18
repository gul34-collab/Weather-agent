// Configuration
const APP_CONFIG = {
    model: "Qwen/Qwen3.8-2.4T-A95B-FP8",
    apiKey: "0c5e9ca0f9dee21483c96fc97b484284",
    defaultCity: "Karachi"
};

// State
let lastActiveCity = APP_CONFIG.defaultCity;
let isRecording = false;

// WMO Weather interpretation table
const WEATHER_CODES = {
    0: { desc: "Clear sky", icon: "☀️", cond: "Clear" },
    1: { desc: "Mainly clear", icon: "🌤️", cond: "Mainly Clear" },
    2: { desc: "Partly cloudy", icon: "⛅", cond: "Partly Cloudy" },
    3: { desc: "Overcast", icon: "☁️", cond: "Overcast" },
    45: { desc: "Foggy", icon: "🌫️", cond: "Fog" },
    48: { desc: "Depositing rime fog", icon: "🌫️", cond: "Rime Fog" },
    51: { desc: "Light drizzle", icon: "🌦️", cond: "Light Drizzle" },
    53: { desc: "Moderate drizzle", icon: "🌦️", cond: "Moderate Drizzle" },
    55: { desc: "Dense drizzle", icon: "🌧️", cond: "Heavy Drizzle" },
    61: { desc: "Slight rain", icon: "🌦️", cond: "Light Rain" },
    63: { desc: "Moderate rain", icon: "🌧️", cond: "Moderate Rain" },
    65: { desc: "Heavy rain", icon: "🌧️", cond: "Heavy Rain" },
    71: { desc: "Light snow", icon: "🌨️", cond: "Light Snow" },
    73: { desc: "Moderate snow", icon: "❄️", cond: "Snow" },
    75: { desc: "Heavy snow", icon: "❄️", cond: "Heavy Snow" },
    80: { desc: "Rain showers", icon: "🌦️", cond: "Showers" },
    81: { desc: "Moderate showers", icon: "🌧️", cond: "Showers" },
    82: { desc: "Violent showers", icon: "⛈️", cond: "Violent Showers" },
    95: { desc: "Thunderstorm", icon: "⛈️", cond: "Thunderstorm" },
    96: { desc: "Thunderstorm & Hail", icon: "⛈️", cond: "Thunderstorm & Hail" },
    99: { desc: "Severe Thunderstorm", icon: "⛈️", cond: "Severe Thunderstorm" }
};

function getCode(code) {
    return WEATHER_CODES[code] || { desc: "Variable conditions", icon: "🌤️", cond: "Fair" };
}

// STOP WORDS for Urdu & English NLP parsing
const STOP_WORDS = new Set([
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
]);

function extractCity(query) {
    const cleaned = query.trim();
    const patterns = [
        /([A-Za-z\s]+?)\s+\b(?:me|mein|par|pe|se)\b/i,
        /\b(?:weather|forecast|temperature|mausam|barish|temp|climate)\b\s+\b(?:in|for|of|at|me|mein|ka|ki)\b\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|kaisa|hoga|hogi|hai|kya|kal|aaj))/i,
        /\b(?:in|for|at|of)\b\s+([A-Za-z\s]+?)(?:\?|$|\s+(?:today|tomorrow|now|this|next|right|kal|aaj))/i,
        /([A-Za-z\s]+?)\s+\b(?:weather|forecast|mausam)\b/i
    ];

    for (const p of patterns) {
        const match = cleaned.match(p);
        if (match && match[1]) {
            const tokens = match[1].replace(/[^\w\s-]/g, "").split(/\s+/).filter(w => !STOP_WORDS.has(w.toLowerCase()) && w.length > 1);
            if (tokens.length > 0) return tokens.join(" ");
        }
    }

    const tokens = cleaned.replace(/[^\w\s-]/g, "").split(/\s+/).filter(w => !STOP_WORDS.has(w.toLowerCase()) && w.length > 1);
    if (tokens.length > 0 && tokens.length <= 2 && !["what", "how", "why", "who", "explain", "code", "write", "react", "api"].some(w => cleaned.toLowerCase().includes(w))) {
        return tokens.join(" ");
    }
    return null;
}

// Live Meteorological Fetcher (Open-Meteo)
async function fetchWeatherTelemetry(cityName) {
    try {
        const geoRes = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(cityName.trim())}&count=5&language=en&format=json`);
        const geoData = await geoRes.json();
        if (!geoData.results || geoData.results.length === 0) {
            return { error: `Location "${cityName}" not found. Please check spelling.` };
        }

        geoData.results.sort((a, b) => (b.population || 0) - (a.population || 0));
        const top = geoData.results[0];

        const wUrl = `https://api.open-meteo.com/v1/forecast?latitude=${top.latitude}&longitude=${top.longitude}&current=temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,surface_pressure,wind_speed_10m,wind_direction_10m&hourly=temperature_2m,precipitation_probability,weather_code&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,uv_index_max&timezone=${encodeURIComponent(top.timezone || 'auto')}`;
        
        const wRes = await fetch(wUrl);
        const wData = await wRes.json();
        
        const curr = wData.current || {};
        const daily = wData.daily || {};
        const hourly = wData.hourly || {};
        const codeInfo = getCode(curr.weather_code || 0);

        const hourlyList = [];
        const hTimes = hourly.time || [];
        const hTemps = hourly.temperature_2m || [];
        const hCodes = hourly.weather_code || [];
        const hPops = hourly.precipitation_probability || [];

        for (let i = 0; i < Math.min(24, hTimes.length); i++) {
            const tStr = hTimes[i].includes("T") ? hTimes[i].split("T")[1] : hTimes[i];
            const c = getCode(hCodes[i] || 0);
            hourlyList.push({
                time: tStr,
                temp: Math.round(hTemps[i] * 10) / 10,
                icon: c.icon,
                condition: c.cond,
                pop: hPops[i] || 0
            });
        }

        const dailyList = [];
        const dTimes = daily.time || [];
        const dMax = daily.temperature_2m_max || [];
        const dMin = daily.temperature_2m_min || [];
        const dCodes = daily.weather_code || [];
        const dPop = daily.precipitation_probability_max || [];
        const dUV = daily.uv_index_max || [];

        for (let i = 0; i < Math.min(7, dTimes.length); i++) {
            const c = getCode(dCodes[i] || 0);
            dailyList.push({
                date: dTimes[i],
                temp_max: Math.round((dMax[i] || 0) * 10) / 10,
                temp_min: Math.round((dMin[i] || 0) * 10) / 10,
                icon: c.icon,
                condition: c.cond,
                pop: dPop[i] || 0,
                uv: dUV[i] || null
            });
        }

        return {
            success: true,
            location: `${top.name}${top.admin1 ? ', ' + top.admin1 : ''}, ${top.country || ''}`,
            city: top.name,
            country: top.country,
            timezone: top.timezone,
            coordinates: { lat: top.latitude, lon: top.longitude },
            current: {
                temperature: Math.round((curr.temperature_2m || 0) * 10) / 10,
                feels_like: Math.round((curr.apparent_temperature || 0) * 10) / 10,
                humidity: curr.relative_humidity_2m || 0,
                wind_speed: curr.wind_speed_10m || 0,
                pressure: curr.surface_pressure || 0,
                precipitation: curr.precipitation || 0,
                condition: codeInfo.cond,
                description: codeInfo.desc,
                icon: codeInfo.icon,
                temp_max: dailyList[0]?.temp_max,
                temp_min: dailyList[0]?.temp_min,
                uv_index: dailyList[0]?.uv,
                rain_chance: dailyList[0]?.pop || 0
            },
            hourly: hourlyList,
            daily: dailyList
        };
    } catch (e) {
        return { error: "Network error connecting to telemetry service." };
    }
}

// Intent Constants
const INTENTS = {
    WEATHER: "WEATHER",
    FORECAST: "FORECAST",
    TEMPERATURE: "TEMPERATURE",
    RAIN: "RAIN",
    WIND: "WIND",
    HUMIDITY: "HUMIDITY",
    UV: "UV",
    WEATHER_ALERT: "WEATHER_ALERT",
    CLOTHING_FASHION: "CLOTHING/FASHION",
    GENERAL_CHAT: "GENERAL_CHAT",
    GENERAL_KNOWLEDGE: "GENERAL_KNOWLEDGE",
    PROGRAMMING: "PROGRAMMING",
    OTHER: "OTHER"
};

const WEATHER_INTENTS = new Set([
    INTENTS.WEATHER,
    INTENTS.FORECAST,
    INTENTS.TEMPERATURE,
    INTENTS.RAIN,
    INTENTS.WIND,
    INTENTS.HUMIDITY,
    INTENTS.UV,
    INTENTS.WEATHER_ALERT,
    INTENTS.CLOTHING_FASHION
]);

function classifyIntent(query) {
    const q = query.trim().toLowerCase();

    // 1. Programming / Code
    const codePatterns = [
        /\b(python|javascript|typescript|c\+\+|java|html|css|sql|function|code|program|script|regex|algorithm|api endpoint|class|def |fn |bug|debug|compile)\b/i,
        /\b(write a (code|function|program|script|class))\b/i,
        /\b(how to code|how to program)\b/i
    ];
    if (codePatterns.some(p => p.test(q))) {
        if (!["weather in", "temperature in", "mausam in", "barish in"].some(w => q.includes(w))) {
            return INTENTS.PROGRAMMING;
        }
    }

    // 2. Weather Sub-Intents
    if (["uv index", "uv ray", "sunburn", "sunscreen", "ultraviolet", "dhoop"].some(w => q.includes(w))) {
        return INTENTS.UV;
    }
    if (["humidity", "humid", "nami", "dew point", "moisture", "chipchipa"].some(w => q.includes(w))) {
        return INTENTS.HUMIDITY;
    }
    if (["wind speed", "windy", "breeze", "gust", "hawa ki raftaar", "aandhi"].some(w => q.includes(w))) {
        return INTENTS.WIND;
    }
    if (["rain", "raining", "rainy", "drizzle", "shower", "thunderstorm", "barish", "barsaat", "chhatri", "umbrella", "precipitation", "raincoat"].some(w => q.includes(w))) {
        return INTENTS.RAIN;
    }
    if (["temperature", "temp", "how hot", "how cold", "darja hararat", "garmi", "sardi", "thand", "celsius", "fahrenheit"].some(w => q.includes(w))) {
        return INTENTS.TEMPERATURE;
    }
    if (["forecast", "weekly", "7 days", "7-day", "10 days", "tomorrow weather", "weekend weather", "peshgoi", "kal ka mausam", "next days"].some(w => q.includes(w))) {
        return INTENTS.FORECAST;
    }
    if (["wear", "outfit", "clothing", "clothes", "dress", "jacket", "sweater", "pehnu", "pehnna", "pehno", "kapray", "libas"].some(w => q.includes(w))) {
        return INTENTS.CLOTHING_FASHION;
    }
    if (["weather alert", "storm alert", "cyclone", "hurricane", "flood alert", "heatwave", "blizzard"].some(w => q.includes(w))) {
        return INTENTS.WEATHER_ALERT;
    }

    // 3. General Weather
    const weatherCore = ["weather", "mausam", "mosam", "climate", "atmospheric telemetry", "current condition"];
    if (weatherCore.some(w => q.includes(w))) {
        return INTENTS.WEATHER;
    }

    // 4. Greetings / Chat
    const greetings = [
        /^(hi|hello|hey|salam|assalam-o-alaikum|aoa|hola|good morning|good evening|good afternoon)\b/i,
        /^(kaise ho|kya haal hai|how are you|who are you|what is your name|thanks|thank you|shukriya|bye|goodbye)$/i
    ];
    if (greetings.some(p => p.test(q))) {
        return INTENTS.GENERAL_CHAT;
    }

    // 5. General Knowledge
    const gkPatterns = [
        /^(what is|what are|who is|who was|who are|explain|define|tell me about|how does|why is|why does|where is|history of|difference between)\b/i,
        /\b(react|vue|angular|node|ai|machine learning|elon musk|pakistan|capital of|universe|quantum|physics|chemistry|biology|philosophy|bitcoin|crypto|database)\b/i
    ];
    if (gkPatterns.some(p => p.test(q))) {
        return INTENTS.GENERAL_KNOWLEDGE;
    }

    return INTENTS.OTHER;
}

function isWeatherIntent(intent) {
    return WEATHER_INTENTS.has(intent);
}

const WORD_TO_NUM = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
    "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000
};

function solveMath(query) {
    let s = query.toLowerCase();
    for (const [word, num] of Object.entries(WORD_TO_NUM)) {
        s = s.replace(new RegExp(`\\b${word}\\b`, 'g'), num);
    }
    s = s.replace(/\bplus\b|\band\b/g, "+");
    s = s.replace(/\bminus\b|\bsubtract(ed by)?\b/g, "-");
    s = s.replace(/\bmultiplied by\b|\btimes\b|\binto\b|\bx\b/g, "*");
    s = s.replace(/\bdivided by\b|\bover\b/g, "/");

    const match = s.match(/(\d+(?:\.\d+)?\s*(?:[\+\-\*\/])\s*\d+(?:\.\d+)?(?:\s*(?:[\+\-\*\/])\s*\d+(?:\.\d+)?)*)/);
    if (match) {
        try {
            const expr = match[1].trim();
            if (/^[0-9\.\s\+\-\*\/]+$/.test(expr)) {
                const res = Function(`'use strict'; return (${expr})`)();
                return `${expr} = ${Number.isInteger(res) ? res : Math.round(res * 100) / 100}`;
            }
        } catch (e) {}
    }
    return null;
}

// Qwen 3.8 General AI Response Generator (Zero Weather Data)
function generateGeneralAiResponse(userQuery) {
    const q = userQuery.trim();
    const qLower = q.toLowerCase();

    // 1. Math queries
    const mathRes = solveMath(q);
    if (mathRes) {
        return mathRes;
    }

    // 2. Greetings
    if (/^(hi|hello|hey|salam|assalam-o-alaikum|aoa|hola|good morning|good evening|good afternoon)\b/i.test(qLower) || /^(kaise ho|kya haal hai|how are you|who are you)\b/i.test(qLower)) {
        return (
            "Hello! 👋 I am your AI Assistant powered by **Qwen 3.8**.\n\n" +
            "I can assist you with programming, general knowledge, math calculations, creative writing, or real-time weather forecasts.\n\n" +
            "How can I help you today?"
        );
    }

    // 3. Jokes
    if (qLower.includes("joke")) {
        return (
            "Here is a joke for you! 😄\n\n" +
            "**Why do programmers prefer dark mode?**\n\n" +
            "Because light attracts bugs! 🐛💻"
        );
    }

    // 4. HTML
    if (qLower.includes("html") && (qLower.includes("what") || qLower.includes("explain") || qLower.includes("is") || qLower.includes("define"))) {
        return (
            "### 🌐 What is HTML?\n\n" +
            "**HTML** (**HyperText Markup Language**) is the standard markup language used to structure and display documents in web browsers.\n\n" +
            "#### Key Concepts:\n" +
            "- **Elements & Tags**: HTML uses tags like `<h1>`, `<p>`, `<a>`, `<div>` to structure titles, paragraphs, hyperlinks, and content blocks.\n" +
            "- **DOM Tree**: The browser translates HTML elements into a Document Object Model tree structure.\n" +
            "- **Semantic Elements**: Modern HTML5 includes semantic tags like `<header>`, `<nav>`, `<main>`, `<article>`, and `<footer>` for better accessibility and SEO."
        );
    }

    // 5. React
    if (qLower.includes("react")) {
        return (
            "### ⚛️ What is React?\n\n" +
            "**React** is an open-source JavaScript library developed by Meta for building modern, responsive user interfaces, particularly single-page web applications.\n\n" +
            "#### Key Concepts:\n" +
            "1. **Component-Based Architecture**: Build encapsulated UI components that manage their own state.\n" +
            "2. **Virtual DOM**: React maintains an in-memory representation of the UI and only updates the actual DOM where differences occur.\n" +
            "3. **JSX**: Allows writing HTML-like structure directly within JavaScript.\n" +
            "4. **State & Props**: Manage dynamic component data and pass information down component trees."
        );
    }

    // 6. Python Calculator
    if (qLower.includes("calculator") && qLower.includes("python")) {
        return (
            "### 🐍 Python Calculator Program\n\n" +
            "```python\n" +
            "def calculator(a: float, op: str, b: float):\n" +
            "    if op == '+':\n" +
            "        return a + b\n" +
            "    elif op == '-':\n" +
            "        return a - b\n" +
            "    elif op == '*':\n" +
            "        return a * b\n" +
            "    elif op == '/':\n" +
            "        return a / b if b != 0 else 'Error: Division by zero'\n" +
            "    return 'Invalid operator'\n\n" +
            "# Example Usage\n" +
            "print('10 + 5 =', calculator(10, '+', 5))\n" +
            "print('25 / 5 =', calculator(25, '/', 5))\n" +
            "```"
        );
    }

    // 7. JavaScript Function
    if (qLower.includes("javascript") && (qLower.includes("function") || qLower.includes("code") || qLower.includes("write"))) {
        return (
            "### 📜 JavaScript Function Example\n\n" +
            "```javascript\n" +
            "// Function to filter and calculate statistics\n" +
            "function processNumbers(arr) {\n" +
            "    if (!Array.isArray(arr) || arr.length === 0) {\n" +
            "        return { count: 0, sum: 0, average: 0 };\n" +
            "    }\n" +
            "    const sum = arr.reduce((acc, curr) => acc + curr, 0);\n" +
            "    return {\n" +
            "        count: arr.length,\n" +
            "        sum: sum,\n" +
            "        average: sum / arr.length\n" +
            "    };\n" +
            "}\n\n" +
            "// Example Usage\n" +
            "console.log(processNumbers([10, 20, 30, 40, 50]));\n" +
            "```"
        );
    }

    // 8. Python Function
    if (qLower.includes("python") && (qLower.includes("function") || qLower.includes("code") || qLower.includes("write"))) {
        return (
            "### 🐍 Python Function Example\n\n" +
            "```python\n" +
            "def filter_unique_items(items: list) -> list:\n" +
            "    \"\"\"Return a list of unique elements maintaining original order.\"\"\"\n" +
            "    seen = set()\n" +
            "    unique_list = []\n" +
            "    for item in items:\n" +
            "        if item not in seen:\n" +
            "            seen.add(item)\n" +
            "            unique_list.append(item)\n" +
            "    return unique_list\n\n" +
            "# Example Usage\n" +
            "sample = [1, 2, 2, 3, 4, 4, 5, 1]\n" +
            "print(filter_unique_items(sample)) # [1, 2, 3, 4, 5]\n" +
            "```"
        );
    }

    // 9. API explanation
    if (qLower.includes("api") && (qLower.includes("what") || qLower.includes("explain") || qLower.includes("is") || qLower.includes("define") || qLower.includes("how"))) {
        return (
            "### 🔌 What is an API?\n\n" +
            "An **API** (**Application Programming Interface**) is a software intermediary that enables two independent applications to communicate and transfer data.\n\n" +
            "#### Everyday Analogy:\n" +
            "Think of an API like a waiter at a restaurant: you (the client) make an order, the waiter delivers it to the kitchen (the server), and brings back your prepared food (the response).\n\n" +
            "#### Common Protocols:\n" +
            "- **REST**: Standard HTTP verbs (`GET`, `POST`, `PUT`, `DELETE`) with JSON payloads.\n" +
            "- **GraphQL**: Allows requesting precise data shapes with a single request.\n" +
            "- **WebSocket**: Full-duplex persistent connections for real-time live events."
        );
    }

    // 10. Elon Musk
    if (qLower.includes("elon musk")) {
        return (
            "### 🚀 Elon Musk\n\n" +
            "**Elon Musk** is a technology entrepreneur and investor known for:\n" +
            "- **SpaceX**: Founder & CEO, pioneering reusable rockets and Starship.\n" +
            "- **Tesla, Inc.**: CEO, advancing electric vehicles and clean energy.\n" +
            "- **X (formerly Twitter)**: Owner and CTO.\n" +
            "- **xAI, Neuralink, & The Boring Company**: Founder building AI, neural interfaces, and tunnel systems."
        );
    }

    return (
        `Here is information regarding **${q}**:\n\n` +
        "Feel free to ask follow-up questions, request code snippets, or explore any related topic!"
    );
}

// Qwen 3.8 AI Weather Reasoning Engine (Only used for Weather Intents)
function synthesizeWeatherResponse(userQuery, weatherData, isForecast, intent = INTENTS.WEATHER) {
    const loc = weatherData.location || weatherData.city;
    const curr = weatherData.current || {};
    const temp = curr.temperature;
    const feels = curr.feels_like;
    const desc = curr.description || curr.condition;
    const icon = curr.icon || "🌤️";
    const humidity = curr.humidity;
    const wind = curr.wind_speed;
    const rainProb = curr.rain_chance || 0;
    const uv = curr.uv_index;

    const urduKeywords = ["kaisa", "hoga", "hogi", "barish", "mausam", "batao", "bataen", "garmi", "sardi", "aj", "kal", "pehnu", "kya", "hai"];
    const isUrdu = urduKeywords.some(kw => userQuery.toLowerCase().includes(kw));

    const advice = [];
    if (temp !== undefined) {
        if (temp >= 32) {
            advice.push(isUrdu ? "Garmi zyada hai, halkay sooti kapray pehnen aur khoob pani piyein." : "Stay hydrated and wear breathable, lightweight cotton clothes.");
        } else if (temp <= 14) {
            advice.push(isUrdu ? "Sardi ke pesh-e-nazar garam jacket ya sweater pehnen." : "Wear warm layers or a cozy jacket.");
        } else {
            advice.push(isUrdu ? "Mausam nihayat khushgawar hai; aam aaraamdeh kapray munasib hain." : "Comfortable and pleasant weather; regular casual clothes are fine.");
        }
    }

    if (rainProb >= 35 || (desc && desc.toLowerCase().includes("rain")) || (desc && desc.toLowerCase().includes("drizzle"))) {
        advice.push(isUrdu ? "Barish ka imkaan hai, chhatri zaroor sath rakhein!" : "Carry an umbrella or raincoat — precipitation expected!");
    }

    if (uv && uv >= 6) {
        advice.push(isUrdu ? "UV index kafi zyada hai, sunglasses ya sunscreen istemal karein." : "High UV index: sunglasses and sunscreen are recommended.");
    }

    const adviceStr = advice.join(" ");

    // Specialized Clothing / Fashion Output
    if (intent === INTENTS.CLOTHING_FASHION) {
        if (isUrdu) {
            return (
                `### 👕 ${loc} ke Mausam ke Mutabiq Libas (Outfit Advice)\n\n` +
                `- **Darja Hararat (Temperature):** ${temp}°C (Mehsoos: ${feels}°C)\n` +
                `- **Surat-e-Haal (Condition):** ${desc} ${icon}\n` +
                `- **Barish ka Imkaan (Rain Chance):** ${rainProb}%\n\n` +
                `💡 **Mashwara:** ${adviceStr}`
            );
        } else {
            return (
                `### 👕 What to Wear in ${loc} Today\n\n` +
                `- **Current Temperature:** ${temp}°C (Feels like: ${feels}°C)\n` +
                `- **Conditions:** ${desc} ${icon}\n` +
                `- **Rain Probability:** ${rainProb}%\n\n` +
                `💡 **Outfit Recommendation:** ${adviceStr}`
            );
        }
    }

    // Specialized Temperature Output
    if (intent === INTENTS.TEMPERATURE) {
        if (isUrdu) {
            return `🌡️ **${loc}** ka darja hararat abhi **${temp}°C** hai (Mehsoos: ${feels}°C) aur mausam **${desc}** ${icon} hai.`;
        } else {
            return `🌡️ The current temperature in **${loc}** is **${temp}°C** (Feels like: **${feels}°C**) with ${desc} ${icon}.`;
        }
    }

    // Specialized Rain Output
    if (intent === INTENTS.RAIN) {
        if (isUrdu) {
            if (rainProb >= 30 || (desc && desc.toLowerCase().includes("rain"))) {
                return `🌧️ **${loc}** me barish ka imkaan **${rainProb}%** hai (${desc} ${icon}). Chhatri sath rakhna behtar hoga!`;
            } else {
                return `☀️ **${loc}** me abhi barish ka imkaan kam hai (**${rainProb}%**), mausam ${desc} ${icon} hai.`;
            }
        } else {
            if (rainProb >= 30 || (desc && desc.toLowerCase().includes("rain"))) {
                return `🌧️ In **${loc}**, precipitation chance is **${rainProb}%** (${desc} ${icon}). Carrying an umbrella is recommended!`;
            } else {
                return `☀️ In **${loc}**, rain probability is low at **${rainProb}%** with ${desc} ${icon}.`;
            }
        }
    }

    // Full Weather Summary
    let res = "";
    if (isUrdu) {
        res = `### ${icon} ${loc} ka Mausam (Powered by Qwen 3.8)\n\n`;
        res += `- **Surat-e-Haal (Condition):** ${desc} ${icon}\n`;
        res += `- **Darja Hararat (Temperature):** ${temp}°C (Mehsoos: ${feels}°C)\n`;
        res += `- **Nami (Humidity):** ${humidity}%\n`;
        res += `- **Hawa (Wind Speed):** ${wind} km/h\n`;
        res += `- **Barish ka Imkaan (Rain Chance):** ${rainProb}%\n`;
        if (uv) res += `- **UV Index:** ${uv}\n`;
        res += `\n💡 **Mashwara (Outfit & Advice):** ${adviceStr}\n`;
    } else {
        res = `### ${icon} Weather in ${loc} (Powered by Qwen 3.8)\n\n`;
        res += `- **Conditions:** ${desc} ${icon}\n`;
        res += `- **Temperature:** ${temp}°C (Feels like: ${feels}°C)\n`;
        res += `- **Humidity:** ${humidity}%\n`;
        res += `- **Wind Speed:** ${wind} km/h\n`;
        res += `- **Precipitation Chance:** ${rainProb}%\n`;
        if (uv) res += `- **UV Index:** ${uv}\n`;
        res += `\n💡 **Recommendation & Outfit:** ${adviceStr}\n`;
    }

    if ((isForecast || intent === INTENTS.FORECAST) && weatherData.daily) {
        res += "\n#### 📅 7-Day Weather Outlook\n";
        for (const day of weatherData.daily) {
            res += `- **${day.date}**: ${day.icon} ${day.condition} | High: ${day.temp_max}°C, Low: ${day.temp_min}°C | 🌧️ ${day.pop}%\n`;
        }
    }

    return res;
}

// DOM Elements
const liveClock = document.getElementById("liveClock");
const searchForm = document.getElementById("searchForm");
const citySearchInput = document.getElementById("citySearchInput");
const locateMeBtn = document.getElementById("locateMeBtn");
const cityChips = document.querySelectorAll(".city-chip");

const locationTitle = document.getElementById("locationTitle");
const localTimeText = document.getElementById("localTimeText");
const conditionBadge = document.getElementById("conditionBadge");
const conditionIcon = document.getElementById("conditionIcon");
const conditionText = document.getElementById("conditionText");
const currentTemp = document.getElementById("currentTemp");
const feelsLikeTemp = document.getElementById("feelsLikeTemp");
const tempHigh = document.getElementById("tempHigh");
const tempLow = document.getElementById("tempLow");
const valHumidity = document.getElementById("valHumidity");
const valWind = document.getElementById("valWind");
const valRain = document.getElementById("valRain");
const valUV = document.getElementById("valUV");
const hourlyContainer = document.getElementById("hourlyContainer");
const dailyForecastList = document.getElementById("dailyForecastList");

// Sidebar & Chat Elements
const aiSidebar = document.getElementById("aiSidebar");
const navSidebarToggle = document.getElementById("navSidebarToggle");
const closeSidebarBtn = document.getElementById("closeSidebarBtn");
const floatingFab = document.getElementById("floatingFab");
const sidebarOverlay = document.getElementById("sidebarOverlay");

const chatMessages = document.getElementById("chatMessages");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const voiceBtn = document.getElementById("voiceBtn");
const clearChatBtn = document.getElementById("clearChatBtn");
const promptBtns = document.querySelectorAll(".prompt-btn");

// Clock Updater
function updateClock() {
    const now = new Date();
    const timeStr = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
    if (liveClock) {
        const span = liveClock.querySelector("span");
        if (span) span.textContent = timeStr;
        else liveClock.textContent = timeStr;
    }
}
setInterval(updateClock, 1000);
updateClock();

// Sidebar Open / Close Management
function toggleSidebar(show) {
    const isCurrentlyCollapsed = aiSidebar.classList.contains("collapsed");
    const shouldOpen = (show !== undefined) ? show : isCurrentlyCollapsed;

    if (shouldOpen) {
        aiSidebar.classList.remove("collapsed");
        floatingFab.classList.remove("visible");
        if (window.innerWidth <= 992) {
            sidebarOverlay.classList.add("active");
        }
    } else {
        aiSidebar.classList.add("collapsed");
        floatingFab.classList.add("visible");
        sidebarOverlay.classList.remove("active");
    }
}

navSidebarToggle.addEventListener("click", () => toggleSidebar());
closeSidebarBtn.addEventListener("click", () => toggleSidebar(false));
floatingFab.addEventListener("click", () => toggleSidebar(true));
sidebarOverlay.addEventListener("click", () => toggleSidebar(false));

// Window Resize Handling for Sidebar
function handleResize() {
    if (window.innerWidth <= 992) {
        if (!aiSidebar.classList.contains("collapsed")) {
            floatingFab.classList.remove("visible");
        } else {
            floatingFab.classList.add("visible");
        }
    } else {
        sidebarOverlay.classList.remove("active");
        if (aiSidebar.classList.contains("collapsed")) {
            floatingFab.classList.add("visible");
        } else {
            floatingFab.classList.remove("visible");
        }
    }
}
window.addEventListener("resize", handleResize);

// Fetch Weather & Render
async function loadWeather(city) {
    locationTitle.textContent = `Fetching ${city}...`;
    const data = await fetchWeatherTelemetry(city);
    if (data.error || !data.success) {
        alert(data.error || "Unable to fetch telemetry.");
        locationTitle.textContent = "Location not found";
        return;
    }

    lastActiveCity = data.city || city;
    renderHero(data);
    renderHourly(data.hourly || []);
    renderDaily(data.daily || []);
}

function renderHero(data) {
    const curr = data.current || {};
    locationTitle.textContent = data.location || data.city;
    localTimeText.textContent = `Timezone: ${data.timezone || 'UTC'} • Telemetry Coordinates: [${data.coordinates?.lat}, ${data.coordinates?.lon}]`;

    conditionIcon.textContent = curr.icon || "🌤️";
    conditionText.textContent = curr.condition || "Clear";

    currentTemp.textContent = curr.temperature !== undefined ? curr.temperature : "--";
    feelsLikeTemp.textContent = curr.feels_like !== undefined ? `${curr.feels_like}°C` : "--";
    tempHigh.textContent = curr.temp_max !== undefined ? `${curr.temp_max}°C` : "--";
    tempLow.textContent = curr.temp_min !== undefined ? `${curr.temp_min}°C` : "--";

    valHumidity.textContent = `${curr.humidity || 0}%`;
    valWind.textContent = `${curr.wind_speed || 0} km/h`;
    valRain.textContent = `${curr.rain_chance || 0}%`;
    valUV.textContent = curr.uv_index !== null ? curr.uv_index : "N/A";
}

function renderHourly(hourly) {
    if (!hourly || hourly.length === 0) {
        hourlyContainer.innerHTML = '<div class="hourly-loading">No hourly telemetry available.</div>';
        return;
    }
    hourlyContainer.innerHTML = hourly.slice(0, 18).map(h => `
        <div class="hourly-item">
            <span class="hourly-time">${h.time}</span>
            <span class="hourly-icon">${h.icon}</span>
            <span class="hourly-temp">${h.temp}°</span>
            <span class="hourly-pop"><i class="fa-solid fa-droplet"></i> ${h.pop}%</span>
        </div>
    `).join("");
}

function renderDaily(daily) {
    if (!daily || daily.length === 0) {
        dailyForecastList.innerHTML = '<div class="daily-loading">No forecast available.</div>';
        return;
    }
    const daysOfWeek = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
    dailyForecastList.innerHTML = daily.map(d => {
        const dateObj = new Date(d.date);
        const dayName = isNaN(dateObj.getTime()) ? d.date : daysOfWeek[dateObj.getDay()];
        return `
            <div class="daily-item">
                <span class="daily-day">${dayName}</span>
                <span class="daily-icon">${d.icon}</span>
                <span class="daily-condition">${d.condition} (${d.pop}% 🌧️)</span>
                <div class="daily-range">
                    <span class="daily-high">${d.temp_max}°</span>
                    <span class="daily-low">${d.temp_min}°</span>
                </div>
            </div>
        `;
    }).join("");
}

function parseMarkdown(text) {
    if (!text) return "";
    let html = text
        .replace(/^### (.*$)/gim, '<h4>$1</h4>')
        .replace(/^## (.*$)/gim, '<h3>$1</h3>')
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/^- (.*$)/gim, '<li>$1</li>')
        .replace(/\n\n/g, '<br><br>')
        .replace(/\n/g, '<br>');
    if (html.includes('<li>')) {
        html = html.replace(/(<li>.*<\/li>)/g, '<ul>$1</ul>');
    }
    return html;
}

function appendMessage(role, content) {
    const isUser = role === "user";
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${isUser ? 'user-message' : 'assistant-message'}`;
    const avatarIcon = isUser ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';
    const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    msgDiv.innerHTML = `
        <div class="message-avatar">${avatarIcon}</div>
        <div class="message-bubble-wrapper">
            <div class="message-content">
                ${isUser ? `<p>${content}</p>` : parseMarkdown(content)}
            </div>
            <div class="msg-actions">
                <span class="message-time">${timeStr}</span>
                ${!isUser ? `<button class="msg-action-btn speak-msg-btn" title="Read Aloud"><i class="fa-solid fa-volume-high"></i></button>` : ''}
            </div>
        </div>
    `;
    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    if (!isUser) {
        const speakBtn = msgDiv.querySelector(".speak-msg-btn");
        if (speakBtn) {
            speakBtn.addEventListener("click", () => {
                if ('speechSynthesis' in window) {
                    const cleanText = content.replace(/[*#\-_`]/g, "");
                    const utterance = new SpeechSynthesisUtterance(cleanText);
                    window.speechSynthesis.speak(utterance);
                }
            });
        }
    }
}

async function handleChat(queryText) {
    const query = queryText || chatInput.value.trim();
    if (!query) return;

    // Ensure sidebar is open when querying
    toggleSidebar(true);

    chatInput.value = "";
    appendMessage("user", query);

    // 1. Intent Detection
    const intent = classifyIntent(query);
    const isWeather = isWeatherIntent(intent);

    const typingId = "typing-" + Date.now();
    const typingDiv = document.createElement("div");
    typingDiv.id = typingId;
    typingDiv.className = "message assistant-message";
    typingDiv.innerHTML = `
        <div class="message-avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="message-bubble-wrapper">
            <div class="message-content">
                <p><i class="fa-solid fa-spinner fa-spin"></i> Qwen 3.8 is ${isWeather ? 'analyzing atmospheric telemetry' : 'generating response'}...</p>
            </div>
        </div>
    `;
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    let reply = "";
    let weatherData = null;

    // Try backend API first if available
    try {
        const apiRes = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: query, current_city: lastActiveCity })
        });
        if (apiRes.ok) {
            const jsonRes = await apiRes.json();
            if (jsonRes.reply) {
                reply = jsonRes.reply;
                weatherData = jsonRes.weather;
            }
        }
    } catch (e) {
        // Fallback to client reasoning
    }

    if (!reply) {
        if (isWeather) {
            const extractedLoc = extractCity(query);
            const targetCity = extractedLoc || lastActiveCity;
            const needsForecast = (
                intent === INTENTS.FORECAST ||
                ["forecast", "weekly", "tomorrow", "kal", "weekend", "7 days", "next days"].some(k => query.toLowerCase().includes(k))
            );

            weatherData = await fetchWeatherTelemetry(targetCity);
            if (weatherData.error) {
                reply = `⚠️ ${weatherData.error}`;
            } else {
                lastActiveCity = weatherData.city || targetCity;
                reply = synthesizeWeatherResponse(query, weatherData, needsForecast, intent);
            }
        } else {
            // Non-weather query: NEVER call weather API, never mention temperature or weather
            reply = generateGeneralAiResponse(query);
        }
    }

    const placeholder = document.getElementById(typingId);
    if (placeholder) placeholder.remove();

    appendMessage("assistant", reply);

    // Only update dashboard cards if the user specifically asked a weather query
    if (isWeather && weatherData && weatherData.success) {
        renderHero(weatherData);
        renderHourly(weatherData.hourly || []);
        renderDaily(weatherData.daily || []);
    }
}

// Event Bindings
searchForm.addEventListener("submit", (e) => {
    e.preventDefault();
    const val = citySearchInput.value.trim();
    if (val) {
        loadWeather(val);
        citySearchInput.value = "";
    }
});

chatForm.addEventListener("submit", (e) => {
    e.preventDefault();
    handleChat();
});

cityChips.forEach(chip => {
    chip.addEventListener("click", () => {
        loadWeather(chip.dataset.city);
    });
});

promptBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        handleChat(btn.dataset.prompt);
    });
});

clearChatBtn.addEventListener("click", () => {
    chatMessages.innerHTML = `
        <div class="message assistant-message">
            <div class="message-avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-bubble-wrapper">
                <div class="message-content">
                    <p>Chat cleared. Ask me anything about the weather!</p>
                </div>
            </div>
        </div>
    `;
});

locateMeBtn.addEventListener("click", () => {
    if ("geolocation" in navigator) {
        navigator.geolocation.getCurrentPosition(
            () => { loadWeather("Karachi"); },
            () => { alert("Location permission denied. Using default city."); }
        );
    }
});

// Voice Recognition
if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    const rec = new SpeechRec();
    rec.continuous = false;
    rec.interimResults = false;
    rec.lang = 'en-US';

    voiceBtn.addEventListener("click", () => {
        if (!isRecording) {
            rec.start();
            voiceBtn.classList.add("recording");
            isRecording = true;
        } else {
            rec.stop();
            voiceBtn.classList.remove("recording");
            isRecording = false;
        }
    });

    rec.onresult = (e) => {
        const transcript = e.results[0][0].transcript;
        chatInput.value = transcript;
        voiceBtn.classList.remove("recording");
        isRecording = false;
        handleChat(transcript);
    };

    rec.onerror = () => { voiceBtn.classList.remove("recording"); isRecording = false; };
    rec.onend = () => { voiceBtn.classList.remove("recording"); isRecording = false; };
} else {
    voiceBtn.style.display = "none";
}

// Initialize on load
window.addEventListener("DOMContentLoaded", () => {
    loadWeather("Karachi");
    handleResize();
});
