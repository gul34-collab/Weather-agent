import sys
import os

# Ensure UTF-8 output in Windows terminal
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from agent import weather_agent
from config import config

def print_banner():
    banner = f"""
================================================================
   🌦️  QWEN 3.8 AI WEATHER AGENT
   Model: {config.MODEL_NAME}
   Live Meteorological Intelligence & Multi-lingual Advisor
================================================================
 Type your question below (e.g., 'Weather in Karachi', 'London 7-day forecast')
 Type 'exit' or 'quit' to close.
----------------------------------------------------------------"""
    print(banner)

def main():
    print_banner()
    while True:
        try:
            user_input = input("\n👤 You: ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "q"]:
                print("\n👋 Stay safe and enjoy the weather! Goodbye.")
                break

            print("\n🤖 Qwen Weather Agent is analyzing...")
            result = weather_agent.chat(user_input)
            print("\n" + result["reply"])
        except (KeyboardInterrupt, EOFError):
            print("\n👋 Goodbye!")
            break

if __name__ == "__main__":
    main()
