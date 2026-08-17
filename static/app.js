// State Management
let currentCity = "Karachi";
let isRecording = false;

// DOM Elements
const liveClock = document.getElementById("liveClock");
const searchForm = document.getElementById("searchForm");
const citySearchInput = document.getElementById("citySearchInput");
const locateMeBtn = document.getElementById("locateMeBtn");
const cityChips = document.querySelectorAll(".city-chip");

// Weather Card Elements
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

// Chat Elements
const chatMessages = document.getElementById("chatMessages");
const chatForm = document.getElementById("chatForm");
const chatInput = document.getElementById("chatInput");
const voiceBtn = document.getElementById("voiceBtn");
const clearChatBtn = document.getElementById("clearChatBtn");
const promptBtns = document.querySelectorAll(".prompt-btn");

// Clock Updater
function updateClock() {
    const now = new Date();
    liveClock.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}
setInterval(updateClock, 1000);
updateClock();

// Fetch Forecast & Render Dashboard
async function loadWeather(city) {
    try {
        locationTitle.textContent = `Fetching ${city}...`;
        const res = await fetch(`/api/forecast?city=${encodeURIComponent(city)}`);
        const data = await res.json();

        if (data.error || !data.success) {
            alert(data.error || "Unable to fetch weather for this location.");
            locationTitle.textContent = "Location not found";
            return;
        }

        currentCity = data.city || city;
        renderHero(data);
        renderHourly(data.hourly || []);
        renderDaily(data.daily || []);
    } catch (err) {
        console.error("Error fetching weather:", err);
        locationTitle.textContent = "Network Error";
    }
}

function renderHero(data) {
    const curr = data.current || {};
    locationTitle.textContent = data.location || data.city;
    localTimeText.textContent = `Timezone: ${data.timezone || 'UTC'} • Coordinates: [${data.coordinates?.lat}, ${data.coordinates?.lon}]`;
    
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

// Simple Markdown Formatter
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

// Append Chat Message
function appendMessage(role, content) {
    const isUser = role === "user";
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${isUser ? 'user-message' : 'assistant-message'}`;

    const avatarIcon = isUser ? '<i class="fa-solid fa-user"></i>' : '<i class="fa-solid fa-robot"></i>';
    
    msgDiv.innerHTML = `
        <div class="message-avatar">${avatarIcon}</div>
        <div class="message-content">
            ${isUser ? `<p>${content}</p>` : parseMarkdown(content)}
        </div>
    `;

    chatMessages.appendChild(msgDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Send Message to Agent
async function handleChatSubmit(text) {
    const query = text || chatInput.value.trim();
    if (!query) return;

    chatInput.value = "";
    appendMessage("user", query);

    // Typing placeholder
    const typingId = "typing-" + Date.now();
    const typingDiv = document.createElement("div");
    typingDiv.id = typingId;
    typingDiv.className = "message assistant-message";
    typingDiv.innerHTML = `
        <div class="message-avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="message-content">
            <p><i class="fa-solid fa-spinner fa-spin"></i> Qwen 3.8 is analyzing atmospheric telemetry...</p>
        </div>
    `;
    chatMessages.appendChild(typingDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const res = await fetch("/api/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: query })
        });
        const data = await res.json();

        // Remove placeholder
        const placeholder = document.getElementById(typingId);
        if (placeholder) placeholder.remove();

        appendMessage("assistant", data.reply || "No reply received.");

        // If location in query, also refresh main cards
        if (data.location) {
            loadWeather(data.location);
        }
    } catch (err) {
        console.error("Chat error:", err);
        const placeholder = document.getElementById(typingId);
        if (placeholder) placeholder.remove();
        appendMessage("assistant", "⚠️ Error communicating with the Weather Agent.");
    }
}

// Event Listeners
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
    handleChatSubmit();
});

cityChips.forEach(chip => {
    chip.addEventListener("click", () => {
        const city = chip.dataset.city;
        loadWeather(city);
    });
});

promptBtns.forEach(btn => {
    btn.addEventListener("click", () => {
        const prompt = btn.dataset.prompt;
        handleChatSubmit(prompt);
    });
});

clearChatBtn.addEventListener("click", () => {
    chatMessages.innerHTML = `
        <div class="message assistant-message">
            <div class="message-avatar"><i class="fa-solid fa-robot"></i></div>
            <div class="message-content">
                <p>Chat cleared. Ask me anything about the weather!</p>
            </div>
        </div>
    `;
});

// Geolocation Support
locateMeBtn.addEventListener("click", () => {
    if ("geolocation" in navigator) {
        navigator.geolocation.getCurrentPosition(
            async (pos) => {
                const lat = pos.coords.latitude;
                const lon = pos.coords.longitude;
                try {
                    const res = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${lat},${lon}&count=1`);
                    loadWeather("Karachi"); // Default fallback or coordinate lookup
                } catch {
                    loadWeather("Karachi");
                }
            },
            () => {
                alert("Location access denied or unavailable.");
            }
        );
    }
});

// Voice Input (Web Speech Recognition)
if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    voiceBtn.addEventListener("click", () => {
        if (!isRecording) {
            recognition.start();
            voiceBtn.classList.add("recording");
            isRecording = true;
        } else {
            recognition.stop();
            voiceBtn.classList.remove("recording");
            isRecording = false;
        }
    });

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        chatInput.value = transcript;
        voiceBtn.classList.remove("recording");
        isRecording = false;
        handleChatSubmit(transcript);
    };

    recognition.onerror = () => {
        voiceBtn.classList.remove("recording");
        isRecording = false;
    };

    recognition.onend = () => {
        voiceBtn.classList.remove("recording");
        isRecording = false;
    };
} else {
    voiceBtn.style.display = "none";
}

// Initial Load
window.addEventListener("DOMContentLoaded", () => {
    loadWeather("Karachi");
});
