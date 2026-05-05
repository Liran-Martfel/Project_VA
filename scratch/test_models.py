from google import genai
import vault
import time

client = genai.Client(api_key=vault.GEMINI_API_KEY)

models_to_try = [
    'gemini-1.5-flash',
    'gemini-1.5-flash-latest',
    'gemini-1.5-flash-002',
    'gemini-1.5-pro',
    'gemini-1.5-pro-latest',
    'gemini-1.0-pro',
    'gemini-pro-latest'
]

with open('scratch/model_test_results.txt', 'w') as f:
    for m in models_to_try:
        try:
            print(f"Testing {m}...")
            response = client.models.generate_content(model=m, contents="hi")
            f.write(f"SUCCESS: {m}\n")
            print(f"-> SUCCESS: {m}")
        except Exception as e:
            f.write(f"FAIL: {m} - {e}\n")
            print(f"-> FAIL: {m}")
        time.sleep(1)
