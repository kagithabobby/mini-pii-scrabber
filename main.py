
from fastapi import FastAPI
import re
import requests

app = FastAPI()

# ------------------------
# CONFIG
# ------------------------

OPENROUTER_API_KEY = "YOUR_API_KEY"

------------------------
PII Detection + Mapping
------------------------

def mask_pii_with_mapping(text):
    mapping = {}
    email_count = 1
    phone_count = 1

    email_pattern = r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+'
    
    def replace_email(match):
        nonlocal email_count
        placeholder = f"[EMAIL_{email_count}]"
        mapping[placeholder] = match.group()
        email_count += 1
        return placeholder

    text = re.sub(email_pattern, replace_email, text)

    phone_pattern = r'\b\d{10}\b'

    def replace_phone(match):
        nonlocal phone_count
        placeholder = f"[PHONE_{phone_count}]"
        mapping[placeholder] = match.group()
        phone_count += 1
        return placeholder

    text = re.sub(phone_pattern, replace_phone, text)

    return text, mapping

# ------------------------
# REAL LLM CALL
# ------------------------

def call_llm(prompt):
    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json"
    }

    data = {
        "model": "nvidia/nemotron-3-super-120b-a12b:free",  # safer model
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }

    response = requests.post(url, headers=headers, json=data)

    print("STATUS:", response.status_code)
    print("RAW RESPONSE:", response.text)

    try:
        result = response.json()
        return result["choices"][0]["message"]["content"]
    except Exception as e:
        return f"LLM Error: {response.text}"

# ------------------------
# REHYDRATION
# ------------------------

def rehydrate(text, mapping):
    for placeholder, real_value in mapping.items():
        text = text.replace(placeholder, real_value)
    return text

# ------------------------
# API Endpoint
# ------------------------

@app.post("/chat")
def chat(data: dict):
    input_text = data.get("text", "")

    # Step 1: Mask
    masked_text, mapping = mask_pii_with_mapping(input_text)

    # Step 2: Call real AI
    llm_response = call_llm(masked_text)

    # Step 3: Rehydrate
    final_response = rehydrate(llm_response, mapping)

    return {
        "original": input_text,
        "masked": masked_text,
        "llm_response": llm_response,
        "final_response": final_response
    }
