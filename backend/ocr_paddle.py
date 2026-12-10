"""
PaddleOCR document reader — in-memory images/PDFs, no durable raw file store.

Recommended install (project venv — avoids Windows long-path issues):
  cd backend
  python -m venv .venv
  .venv\\Scripts\\pip install -r requirements.txt paddlepaddle paddleocr
"""

from __future__ import annotations

import io
import logging
import os
import tempfile
from typing import Any, Optional

import numpy as np
from PIL import Image

# Mitigate Windows oneDNN / PIR issues before paddle imports
os.environ.setdefault("FLAGS_use_mkldnn", "0")
os.environ.setdefault("FLAGS_onednn", "0")
os.environ.setdefault("PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK", "True")

logger = logging.getLogger("ocr_paddle")

_OCR = None
_OCR_ERROR: Optional[str] = None


def paddle_status() -> dict[str, Any]:
    available, detail = _ensure_engine()
    return {
        "engine": "paddleocr",
        "available": available,
        "detail": detail,
        "lang": os.getenv("VS_OCR_LANG", "en"),
    }


def _ensure_engine() -> tuple[bool, str]:
    global _OCR, _OCR_ERROR
    if _OCR is not None:
        return True, "ready"
    if _OCR_ERROR:
        return False, _OCR_ERROR
    try:
        from paddleocr import PaddleOCR
    except ImportError as exc:
        _OCR_ERROR = (
            "PaddleOCR not installed. From backend/: "
            ".venv\\Scripts\\pip install paddlepaddle paddleocr pypdfium2"
        )
        logger.warning("%s (%s)", _OCR_ERROR, exc)
        return False, _OCR_ERROR

    lang = os.getenv("VS_OCR_LANG", "en")
    try:
        # PaddleOCR 3.x — disable oneDNN on Windows
        try:
            _OCR = PaddleOCR(lang=lang, enable_mkldnn=False, device="cpu")
        except TypeError:
            try:
                _OCR = PaddleOCR(lang=lang, enable_mkldnn=False)
            except TypeError:
                _OCR = PaddleOCR(lang=lang, use_textline_orientation=True)
        return True, f"ready (lang={lang})"
    except Exception as exc:
        _OCR_ERROR = f"PaddleOCR init failed: {exc}"
        logger.exception("PaddleOCR init failed")
        return False, _OCR_ERROR


def _pdf_to_images(data: bytes, max_pages: int = 3) -> list[np.ndarray]:
    try:
        import pypdfium2 as pdfium
    except ImportError as exc:
        raise RuntimeError("pypdfium2 required for PDF OCR") from exc

    images: list[np.ndarray] = []
    pdf = pdfium.PdfDocument(data)
    try:
        n = min(len(pdf), max_pages)
        for i in range(n):
            page = pdf[i]
            bitmap = page.render(scale=2.0)
            pil = bitmap.to_pil()
            if pil.mode != "RGB":
                pil = pil.convert("RGB")
            images.append(np.array(pil))
    finally:
        pdf.close()
    return images


def _bytes_to_images(data: bytes, filename: str = "", mime_type: str = "") -> list[np.ndarray]:
    name = (filename or "").lower()
    mime = (mime_type or "").lower()
    is_pdf = mime == "application/pdf" or name.endswith(".pdf") or data[:4] == b"%PDF"
    if is_pdf:
        return _pdf_to_images(data)

    img = Image.open(io.BytesIO(data))
    if img.mode != "RGB":
        img = img.convert("RGB")
    return [np.array(img)]


def _parse_ocr_result(result: Any) -> str:
    """Normalize PaddleOCR 2.x / 3.x outputs to plain text."""
    lines: list[str] = []
    if result is None:
        return ""

    # PaddleOCR 3.x predict() → list of dict-like / Result objects
    if isinstance(result, list) and result and not isinstance(result[0], (list, tuple)):
        for page in result:
            texts = None
            if isinstance(page, dict):
                texts = page.get("rec_texts") or page.get("texts")
            else:
                texts = getattr(page, "rec_texts", None) or getattr(page, "get", lambda *_: None)("rec_texts")
                if texts is None and hasattr(page, "keys"):
                    try:
                        texts = page["rec_texts"]  # type: ignore[index]
                    except Exception:
                        texts = None
            if texts:
                lines.extend(str(t) for t in texts if t)
            elif isinstance(page, str):
                lines.append(page)
        if lines:
            return "\n".join(lines)

    # Classic 2.x: result[page][line] = [box, (text, conf)]
    if isinstance(result, list):
        for page in result:
            if not page:
                continue
            for line in page:
                try:
                    if isinstance(line, (list, tuple)) and len(line) >= 2:
                        payload = line[1]
                        if isinstance(payload, (list, tuple)) and payload:
                            lines.append(str(payload[0]))
                        elif isinstance(payload, str):
                            lines.append(payload)
                except Exception:
                    continue
    return "\n".join(lines)


def _run_on_path(path: str) -> Any:
    assert _OCR is not None
    if hasattr(_OCR, "predict"):
        try:
            return list(_OCR.predict(path))
        except Exception:
            pass
    try:
        return _OCR.ocr(path, cls=True)
    except TypeError:
        return _OCR.ocr(path)


def run_paddle_ocr(
    data: bytes,
    filename: str = "",
    mime_type: str = "",
) -> tuple[str, list[str]]:
    """OCR bytes in memory. Returns (text, warnings). Temp files deleted immediately."""
    ok, detail = _ensure_engine()
    if not ok:
        return "", [detail]

    warnings: list[str] = []
    try:
        images = _bytes_to_images(data, filename, mime_type)
    except Exception as exc:
        return "", [f"Could not decode image/PDF for OCR: {exc}"]

    if not images:
        return "", ["No pages/images found in upload"]

    chunks: list[str] = []
    for idx, arr in enumerate(images):
        path = None
        try:
            fd, path = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            Image.fromarray(arr).save(path)
            raw = _run_on_path(path)
            text = _parse_ocr_result(raw)
            if text.strip():
                chunks.append(text)
            else:
                warnings.append(f"No text detected on page/image {idx + 1}")
        except Exception as exc:
            warnings.append(f"OCR failed on page/image {idx + 1}: {exc}")
            logger.exception("PaddleOCR page failed")
        finally:
            if path:
                try:
                    os.unlink(path)
                except OSError:
                    pass

    return "\n".join(chunks), warnings
