from decimal import Decimal
import json
from urllib import request

from django.conf import settings
from PIL import Image, ImageStat


MAX_IMAGE_BYTES = 10 * 1024 * 1024


def validate_image(upload):
    if upload.size > MAX_IMAGE_BYTES:
        raise ValueError("Image size must be 10 MB or less.")
    if upload.content_type not in ("image/jpeg", "image/png"):
        raise ValueError("Only JPG and PNG images are accepted.")

    try:
        upload.seek(0)
        image = Image.open(upload)
        image.verify()
        upload.seek(0)
        image = Image.open(upload)
        image.load()
    except Exception as exc:
        raise ValueError("The uploaded file is not a valid image.") from exc

    width, height = image.size
    if width < 224 or height < 224:
        raise ValueError("Please upload a larger photo at least 224 pixels wide and tall.")

    grayscale = image.convert("L")
    luminance = ImageStat.Stat(grayscale).mean[0]
    extrema = grayscale.getextrema()
    contrast = extrema[1] - extrema[0]
    if luminance < 35:
        raise ValueError("The photo is too dark. Please upload a clearer photo.")
    if contrast < 20:
        raise ValueError("The photo has too little contrast. Please upload a clearer photo.")


def build_ai_result(target_type, disease=None, confidence=None):
    threshold = Decimal(str(settings.AI_CONFIDENCE_THRESHOLD))
    confident = confidence is not None and Decimal(str(confidence)) >= threshold
    top_confidence = (
        Decimal(str(confidence)) if confidence is not None else Decimal("0")
    )
    expert_warning = (
        bool(disease and disease.needs_expert)
        or not confident
        or bool(disease and disease.severity == "high")
    )
    if not confident:
        return {
            "uncertain": True,
            "confidence": top_confidence,
            "expert_warning": expert_warning,
            "top_results": [],
        }
    top_results = [
        {
            "disease_id": disease.pk,
            "name": disease.name_km or disease.name_en,
            "confidence": float(top_confidence),
        }
    ] if disease else []
    return {
        "uncertain": False,
        "confidence": top_confidence,
        "expert_warning": expert_warning,
        "top_results": top_results,
    }


def call_model_service(upload):
    endpoint = getattr(settings, "AI_MODEL_ENDPOINT", None)
    if not endpoint:
        raise RuntimeError(
            "AI model service is not configured. Please try again after setup."
        )
    upload.seek(0)
    boundary = "smartfarmboundary"
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(
        (
            f'Content-Disposition: form-data; name="image"; '
            f'filename="{upload.name}"\r\n'
        ).encode()
    )
    body.extend(f"Content-Type: {upload.content_type}\r\n\r\n".encode())
    body.extend(upload.read())
    body.extend(f"\r\n--{boundary}--\r\n".encode())

    http_request = request.Request(
        endpoint,
        data=bytes(body),
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        method="POST",
    )
    try:
        with request.urlopen(http_request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("The AI service is temporarily unavailable.") from exc
    if not isinstance(payload, dict):
        raise RuntimeError("The AI service returned an invalid response.")
    return payload
