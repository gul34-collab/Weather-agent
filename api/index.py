import sys
import os

# Add parent directory to path so relative imports work seamlessly in Vercel serverless environment
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from server import app

# Vercel WSGI entry point
handler = app
