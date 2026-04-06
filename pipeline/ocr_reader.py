"""
OCR reader module — extracts text from screenshot images.

Designed for manual-paste mode where users drop in LinkedIn / Facebook
screenshots.  Uses OpenCV for pre-processing and pytesseract for OCR.

Both cv2 and pytesseract are optional dependencies.  If either is
unavailable, the functions log a warning and return an empty string so
the rest of the pipeline continues unaffected.

Public API
----------
preprocess_image(image_path)   -> np.ndarray   Pre-processed grayscale array
extract_text_from_image(image_path) -> str      Full OCR from a file path
extract_text_from_bytes(image_bytes) -> str     Full OCR from raw bytes
"""

from __future__ import annotations

import io
from typing import Optional

import numpy as np
from loguru import logger

# ---------------------------------------------------------------------------
# Optional dependency guards
# ---------------------------------------------------------------------------

try:
    import cv2  # type: ignore
    _CV2_AVAILABLE = True
except ImportError:
    logger.warning(
        "OpenCV (cv2) is not installed — OCR preprocessing unavailable. "
        "Install with: pip install opencv-python-headless"
    )
    _CV2_AVAILABLE = False

try:
    import pytesseract  # type: ignore
    _TESS_AVAILABLE = True
except ImportError:
    logger.warning(
        "pytesseract is not installed — OCR text extraction unavailable. "
        "Install with: pip install pytesseract  (also requires Tesseract binary)"
    )
    _TESS_AVAILABLE = False

try:
    from PIL import Image  # type: ignore
    _PIL_AVAILABLE = True
except ImportError:
    logger.warning(
        "Pillow is not installed — byte-based image loading unavailable. "
        "Install with: pip install Pillow"
    )
    _PIL_AVAILABLE = False

# ---------------------------------------------------------------------------
# Tesseract config
# ---------------------------------------------------------------------------

_TESS_CONFIG = "--psm 6"          # Assume a single uniform block of text.
_BLOCK_SIZE = 11                  # Adaptive threshold block size (must be odd).
_C_CONSTANT = 2                   # Constant subtracted from weighted mean.


# ---------------------------------------------------------------------------
# Core functions
# ---------------------------------------------------------------------------

def preprocess_image(image_path: str) -> Optional[np.ndarray]:
    """
    Load an image from *image_path*, convert to grayscale, apply adaptive
    thresholding, and apply light denoising.

    Parameters
    ----------
    image_path:
        Absolute or relative path to the image file (PNG, JPG, WEBP, etc.).

    Returns
    -------
    np.ndarray or None
        A pre-processed single-channel (grayscale) uint8 array ready for
        OCR, or None if cv2 is unavailable or the image cannot be read.
    """
    if not _CV2_AVAILABLE:
        logger.warning("[ocr] cv2 not available — skipping preprocessing")
        return None

    img = cv2.imread(image_path)
    if img is None:
        logger.error(f"[ocr] could not read image at path: {image_path}")
        return None

    # Convert to grayscale.
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Adaptive Gaussian thresholding — handles uneven lighting in screenshots.
    thresholded = cv2.adaptiveThreshold(
        gray,
        maxValue=255,
        adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        thresholdType=cv2.THRESH_BINARY,
        blockSize=_BLOCK_SIZE,
        C=_C_CONSTANT,
    )

    # Fast Non-Local Means denoising on the binary image.
    denoised = cv2.fastNlMeansDenoising(
        thresholded,
        h=10,
        templateWindowSize=7,
        searchWindowSize=21,
    )

    return denoised


def extract_text_from_image(image_path: str) -> str:
    """
    Extract all readable text from the image at *image_path*.

    The image is first pre-processed by :func:`preprocess_image` to improve
    OCR accuracy.  Falls back to reading without preprocessing if cv2 is
    unavailable.

    Parameters
    ----------
    image_path:
        Path to the screenshot image file.

    Returns
    -------
    str
        Extracted text, or "" if OCR is unavailable or the image cannot be
        processed.
    """
    if not _TESS_AVAILABLE:
        logger.warning("[ocr] pytesseract not available — returning empty string")
        return ""

    try:
        preprocessed = preprocess_image(image_path)

        if preprocessed is not None:
            text = pytesseract.image_to_string(preprocessed, config=_TESS_CONFIG)
        else:
            # cv2 unavailable — let pytesseract open the file directly.
            logger.debug("[ocr] falling back to direct pytesseract read (no preprocessing)")
            text = pytesseract.image_to_string(image_path, config=_TESS_CONFIG)

        cleaned = text.strip()
        logger.info(f"[ocr] extracted {len(cleaned)} chars from {image_path}")
        return cleaned

    except Exception as exc:
        logger.error(f"[ocr] extraction failed for {image_path}: {exc}")
        return ""


def extract_text_from_bytes(image_bytes: bytes) -> str:
    """
    Extract text from a raw image provided as *image_bytes*.

    The bytes are decoded via PIL (Pillow) and then converted to a NumPy
    array for cv2-based preprocessing before OCR.

    Parameters
    ----------
    image_bytes:
        Raw binary content of an image file (e.g. read from an upload or
        in-memory buffer).

    Returns
    -------
    str
        Extracted text, or "" if the required libraries are unavailable or
        processing fails.
    """
    if not _TESS_AVAILABLE:
        logger.warning("[ocr] pytesseract not available — returning empty string")
        return ""

    if not _PIL_AVAILABLE:
        logger.warning("[ocr] Pillow not available — cannot decode image bytes")
        return ""

    try:
        pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")

        if _CV2_AVAILABLE:
            # Convert PIL RGB image → NumPy BGR array for cv2.
            img_array = np.array(pil_image)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

            # Grayscale.
            gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)

            # Adaptive threshold.
            thresholded = cv2.adaptiveThreshold(
                gray,
                maxValue=255,
                adaptiveMethod=cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                thresholdType=cv2.THRESH_BINARY,
                blockSize=_BLOCK_SIZE,
                C=_C_CONSTANT,
            )

            # Denoise.
            denoised = cv2.fastNlMeansDenoising(
                thresholded,
                h=10,
                templateWindowSize=7,
                searchWindowSize=21,
            )

            text = pytesseract.image_to_string(denoised, config=_TESS_CONFIG)
        else:
            # No cv2 — pass PIL image directly to pytesseract.
            logger.debug("[ocr] cv2 not available — using PIL image directly")
            text = pytesseract.image_to_string(pil_image, config=_TESS_CONFIG)

        cleaned = text.strip()
        logger.info(f"[ocr] extracted {len(cleaned)} chars from bytes input")
        return cleaned

    except Exception as exc:
        logger.error(f"[ocr] extraction from bytes failed: {exc}")
        return ""
