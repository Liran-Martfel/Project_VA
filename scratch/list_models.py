from google import genai
import os
import sys

# Add current directory to path to find vault
sys.path.append(os.getcwd())
import vault as secrets

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", getattr(secrets, 'GEMINI_API_KEY', ""))
client = genai.Client(api_key=GEMINI_KEY)

print("Listing available models...")
for model in client.models.list():
    if 'flash' in model.name:
        print(f"Model ID: {model.name}")
