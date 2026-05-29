"""
Stress Calculator - Orchestrates the full analysis pipeline.
Computes multi-dimensional stress index from image analysis data.

Pipeline:
  Image -> Preprocess -> Behavioral Analysis (OpenCV)
                      -> Environmental Analysis (OpenCV)
                      -> OCR Text Extraction (PaddleOCR)
                      -> Text Keyword Analysis (Jieba)
                      -> Weighted Stress Index
"""

import json
import os
import logging

from flask import current_app

from .image_analyzer import preprocess_image, analyze_behavioral, analyze_environmental
from .ocr_engine import extract_text_simple
from .text_analyzer import analyze_text
from app.utils.stats import determine_warning_level

logger = logging.getLogger(__name__)


def analyze_image_pipeline(image_or_path):
    """
    Run the full analysis pipeline on an image.

    Args:
        image_or_path: Image SQLAlchemy model object or file path string.

    Returns:
        dict with all analysis scores.
    """
    # Resolve image path
    if hasattr(image_or_path, 'file_path'):
        file_path = os.path.join(
            current_app.config['UPLOAD_FOLDER'],
            image_or_path.file_path
        )
    else:
        file_path = str(image_or_path)

    if not os.path.exists(file_path):
        raise FileNotFoundError(f"图片文件不存在: {file_path}")

    # Step 1: Preprocess
    image_cv = preprocess_image(file_path)

    # Step 2: Behavioral analysis (40% weight)
    behavioral = analyze_behavioral(image_cv)

    # Step 3: Environmental analysis (30% weight)
    environmental = analyze_environmental(image_cv)

    # Step 4: OCR text extraction
    ocr_text = extract_text_simple(file_path)

    # Step 5: Text analysis (30% weight)
    if ocr_text and len(ocr_text.strip()) >= 2:
        text_result = analyze_text(ocr_text)
        text_composite = text_result['stress_score']
        stress_keywords_found = json.dumps(text_result['keywords_found'], ensure_ascii=False)
        keyword_count = text_result['keyword_count']
        text_stress_score = text_result['stress_score']
        has_text = True
    else:
        text_result = None
        text_composite = 0
        stress_keywords_found = None
        keyword_count = 0
        text_stress_score = 0
        has_text = False
        ocr_text = None

    # Step 6: Final stress index calculation
    if has_text and text_stress_score > 0:
        # Text dimension active: use standard weights
        stress_index = (
            behavioral['behavioral_composite'] * 0.40 +
            environmental['environmental_composite'] * 0.30 +
            text_composite * 0.30
        )
    else:
        # No text: redistribute weights proportionally
        # 0.40 / 0.70 = 0.57, 0.30 / 0.70 = 0.43
        stress_index = (
            behavioral['behavioral_composite'] * 0.57 +
            environmental['environmental_composite'] * 0.43
        )

    stress_index = round(min(100, max(0, stress_index)), 1)
    warning_level = determine_warning_level(stress_index)

    # Compile result
    result = {
        **behavioral,
        **environmental,
        'ocr_text': ocr_text,
        'stress_keywords_found': stress_keywords_found,
        'keyword_count': keyword_count,
        'text_stress_score': text_stress_score,
        'text_composite': text_composite,
        'stress_index': stress_index,
        'warning_level': warning_level,
    }

    logger.info(
        f"Analysis complete: stress_index={stress_index}, "
        f"level={warning_level}, "
        f"behavioral={behavioral['behavioral_composite']}, "
        f"environmental={environmental['environmental_composite']}, "
        f"text={text_composite}"
    )

    return result
