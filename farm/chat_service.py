import json
from urllib import request

from django.conf import settings


FARMING_KEYWORDS = (
    "farm", "animal", "cattle", "pig", "chicken", "duck", "goat", "fish",
    "crop", "vegetable", "plant", "soil", "seed", "harvest", "feed",
    "watering", "water", "fertilizer", "disease", "symptom", "vaccine",
    "vaccination", "ពូជ", "សត្វ", "ដំណាំ", "បន្លែ", "ពូជសត្វ", "ជំងឺ",
)


def is_farming_question(text):
    normalized = text.lower()
    return any(keyword in normalized for keyword in FARMING_KEYWORDS)


def local_fallback(text, language):
    if language == "km":
        if "ជំងឺ" in text or "disease" in text.lower():
            return (
                "សូមផ្តល់រូបថត និងសញ្ញាដែលសង្កេតឃើញ។ "
                "SmartFarm មិនអាចធានាការធ្វើរោគវិនិច្ឆ័យបានទេ។ "
                "សម្រាប់ករណីធ្ងន់ធ្ងរ សូមពិគ្រោះជាមួយអ្នកជំនាញកសិកម្ម ឬសត្វពេទ្យ។"
            )
        return (
            "សូមប្រាប់ពីប្រភេទសត្វ ឬដំណាំ ចំនួនអាយុ ឬដំណាក់កាល និងបញ្ហាដែលអ្នកកំពុងជួប។ "
            "ព័ត៌មានទូទៅនេះមិនជាការណែនាំថ្នាំពិសេសទេ។"
        )
    if "disease" in text.lower() or "symptom" in text.lower():
        return (
            "Please upload a clear photo and describe the symptoms. "
            "SmartFarm provides possible guidance, not a guaranteed diagnosis. "
            "Consult a qualified veterinarian or agricultural adviser for severe or uncertain cases."
        )
    return (
        "Tell me the animal or crop type, stage, quantity, and problem you are seeing. "
        "I can provide general feeding, watering, planting, and prevention guidance."
    )


def call_chat_service(messages, language):
    endpoint = getattr(settings, "AI_CHAT_ENDPOINT", "")
    if not endpoint:
        return None

    system_prompt = (
        "You are a SmartFarm farming assistant. Answer only animal and crop care "
        "questions. Do not guarantee diagnoses or prescribe medicine names or doses. "
        "Redirect non-farming questions and recommend professionals for severe or "
        "uncertain medical concerns. Keep answers short and simple."
    )
    payload = {
        "language": language,
        "messages": [
            {"role": "system", "content": system_prompt},
            *messages,
        ],
    }
    http_request = request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(http_request, timeout=12) as response:
            data = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("The AI chat service is temporarily unavailable.") from exc
    return data.get("answer") or data.get("message") or data.get("response")
