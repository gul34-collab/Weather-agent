import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen3.8-2.4T-A95B-FP8")
    API_KEY = os.getenv("API_KEY", "0c5e9ca0f9dee21483c96fc97b484284")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.novita.ai/v3/openai")
    WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "0c5e9ca0f9dee21483c96fc97b484284")
    PORT = int(os.getenv("PORT", 5000))
    HOST = os.getenv("HOST", "127.0.0.1")

config = Config()
