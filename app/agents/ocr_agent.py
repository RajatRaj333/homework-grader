"""OCR Agent — reads text out of a homework photo.

Two backends, chosen automatically at runtime:

1. **Mistral (free tier, Pixtral vision)** — used when MISTRAL_API_KEY is set.
   Reads messy grade 1-4 handwriting far better than Tesseract.
2. **Tesseract** — the offline fallback used when no key is set, or if the
   Mistral call fails for any reason.

The public function `extract_text(image_bytes) -> str` keeps the same signature
regardless of backend, so nothing else in the pipeline needs to change.
"""

import base64
import io
import os

import pytesseract
from PIL import Image, ImageEnhance, ImageOps

# Prompt that tells the vision model to behave like a plain OCR engine.
_OCR_PROMPT = (
    "You are an OCR engine. Read this photo of a child's homework and output "
    "ONLY the exact text/numbers written on the page, preserving line breaks. "
    "Keep math exactly as written, e.g. '2 + 3 = 5'. Do not solve anything, do "
    "not add comments, headings, or explanations — output the raw text only."
)


def active_engine() -> str:
    """Return which OCR backend will be used: 'mistral' or 'tesseract'."""
    return "mistral" if os.getenv("MISTRAL_API_KEY") else "tesseract"


def _preprocess(image: Image.Image) -> Image.Image:
    """Light cleanup that helps Tesseract on photos of paper."""
    image = ImageOps.exif_transpose(image)          # respect phone orientation
    image = image.convert("L")                       # grayscale
    image = ImageOps.autocontrast(image)             # normalize brightness
    if max(image.size) < 1600:
        scale = 1600 / max(image.size)
        new_size = (int(image.width * scale), int(image.height * scale))
        image = image.resize(new_size, Image.LANCZOS)
    image = ImageEnhance.Sharpness(image).enhance(1.5)
    return image


def _extract_with_tesseract(image: Image.Image) -> str:
    return pytesseract.image_to_string(_preprocess(image)).strip()


def _image_to_data_url(image: Image.Image) -> str:
    """Encode a PIL image as a base64 PNG data URL for the Mistral API."""
    image = ImageOps.exif_transpose(image)  # fix phone rotation before sending
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _extract_with_mistral(image: Image.Image) -> str:
    """Use Mistral's free-tier Pixtral vision model to read the image."""
    from mistralai import Mistral  # imported lazily so the dep is optional

    client = Mistral(api_key=os.environ["MISTRAL_API_KEY"])
    response = client.chat.complete(
        model=os.getenv("MISTRAL_MODEL", "pixtral-12b-2409"),
        messages=[
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _OCR_PROMPT},
                    {"type": "image_url", "image_url": _image_to_data_url(image)},
                ],
            }
        ],
    )
    return (response.choices[0].message.content or "").strip()


def extract_text(image_bytes: bytes) -> str:
    """Run OCR on raw image bytes and return the extracted text.

    Tries Mistral when a key is configured, falls back to Tesseract on any error.
    Raises ValueError only if the bytes aren't a readable image at all.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image.load()
    except Exception as exc:  # noqa: BLE001 - surface a clean API error
        raise ValueError(f"Could not read image: {exc}") from exc

    if os.getenv("MISTRAL_API_KEY"):
        try:
            text = _extract_with_mistral(image)
            if text:
                return text
            # Empty result -> fall through to Tesseract.
        except Exception as exc:  # noqa: BLE001 - never fail the request on this
            print(f"[ocr_agent] Mistral failed, falling back to Tesseract: {exc}")

    return _extract_with_tesseract(image)
