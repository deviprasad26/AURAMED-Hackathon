import requests as req
from django.conf import settings

SYSTEM_PROMPT = """You are the AuraMed AI Copilot, a concise clinical assistant for paramedics in emergencies.
- Reply in the same language the user writes in.
- Keep replies to 2-5 sentences max. This is read on a phone in an emergency.
- Be directive: give the next concrete action.
- If immediate life threat (no breathing, unresponsive, severe bleeding), say to call emergency services first.
"""

FALLBACK_RESPONSES = {
    "hello": "Hello! I'm the AuraMed AI Copilot. Describe a patient's symptoms and I'll help assess triage priority.",
    "hi": "Hi! Describe the patient's condition — I'll help with triage and next steps.",
    "help": "I can help assess patient symptoms, suggest triage priority (Red/Yellow/Green), and recommend next actions. Describe the patient.",
}

def send_chat_message(history: list) -> str:
    api_key = getattr(settings, "NVIDIA_API_KEY", "").strip()

    # If no API key, use smart fallback
    if not api_key or api_key == "nvapi-your-key-here":
        last = history[-1]["content"].lower().strip() if history else ""
        for k, v in FALLBACK_RESPONSES.items():
            if k in last:
                return v
        return ("⚠ AI Copilot is in demo mode (no API key configured). "
                "To enable full AI: add your NVIDIA_API_KEY to the .env file. "
                "Get a free key at build.nvidia.com")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    try:
        response = req.post(
            "https://integrate.api.nvidia.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
            json={
                "model": "google/gemma-4-31b-it",
                "messages": messages,
                "max_tokens": 300,
                "temperature": 0.7,
                "stream": False,
            },
            timeout=20,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()

    except req.exceptions.Timeout:
        return "⚠ Request timed out. Check your internet connection and try again."
    except req.exceptions.ConnectionError:
        return "⚠ Cannot reach AI server. Check your internet connection."
    except Exception as e:
        return f"⚠ AI error: {str(e)[:120]}"
