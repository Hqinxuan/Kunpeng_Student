"""
OCR Engine - Text extraction from images.
Supports PaddleOCR (primary) with graceful fallback.

Since PaddleOCR has complex Windows dependencies, the engine auto-detects
availability and falls back gracefully.
"""

import os
import json
import logging

logger = logging.getLogger(__name__)

# Try to import PaddleOCR, gracefully fall back
_ocr_available = False
_ocr_engine = None


def _init_paddle():
    """Initialize PaddleOCR engine."""
    global _ocr_engine, _ocr_available
    try:
        from paddleocr import PaddleOCR
        # Suppress PaddleOCR's verbose logging
        _ocr_engine = PaddleOCR(
            use_angle_cls=True,
            lang='ch',
            show_log=False,
            use_gpu=False,
        )
        _ocr_available = True
        logger.info("PaddleOCR initialized successfully")
    except ImportError:
        logger.warning("PaddleOCR not installed. OCR features disabled.")
        _ocr_available = False
    except Exception as e:
        logger.warning(f"PaddleOCR initialization failed: {e}")
        _ocr_available = False


def extract_text(image_path):
    """
    Extract text from image using OCR.
    Returns list of (text, confidence) tuples.
    """
    if not _ocr_available:
        _init_paddle()
        if not _ocr_available:
            return []

    try:
        result = _ocr_engine.ocr(image_path, cls=True)
        texts = []
        for line in result:
            for item in line:
                text = item[1][0]
                confidence = item[1][1]
                if confidence > 0.5 and len(text.strip()) >= 2:
                    texts.append((text.strip(), confidence))
        return texts
    except Exception as e:
        logger.error(f"OCR failed: {e}")
        return []


def extract_text_simple(image_path):
    """
    Extract and concatenate all text from image.
    Returns single string with all recognized text.
    """
    results = extract_text(image_path)
    if not results:
        return None
    return ' '.join([t[0] for t in results])
