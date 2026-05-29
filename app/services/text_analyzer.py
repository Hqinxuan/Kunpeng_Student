"""
Text analysis service using Jieba segmentation + stress keyword matching.
Identifies stress-related keywords in Chinese text extracted from campus images.
"""

import json
import os
import jieba

# Load stress keywords
_keywords = []
_keyword_dict = {}

_base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_keywords_path = os.path.join(_base_dir, '..', 'data', 'stress_keywords.json')
_keywords_path = os.path.abspath(_keywords_path)


def _load_keywords():
    """Load stress keyword dictionary from JSON file."""
    global _keywords, _keyword_dict
    if _keywords:
        return

    try:
        with open(_keywords_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        _keywords = data.get('keywords', [])
        _keyword_dict = {k['word']: k['severity'] for k in _keywords}
        # Add keywords to jieba dictionary for better segmentation
        for word in _keyword_dict:
            jieba.add_word(word, freq=10, tag='stress')
    except Exception as e:
        print(f"Failed to load stress keywords: {e}")
        _keywords = []
        _keyword_dict = {}


def analyze_text(text):
    """
    Analyze text for stress-related keywords.
    Returns dict with keywords_found, keyword_count, stress_score.
    """
    if not text or not text.strip():
        return {
            'keywords_found': [],
            'keyword_count': 0,
            'stress_score': 0,
        }

    _load_keywords()
    if not _keyword_dict:
        return {
            'keywords_found': [],
            'keyword_count': 0,
            'stress_score': 0,
        }

    # Jieba segmentation
    words = jieba.lcut(text)

    # Match keywords (exact word match + substring match for multi-char keywords)
    found = []
    seen_words = set()
    total_chars = len(text)

    for word in words:
        word_lower = word.strip()
        if not word_lower or len(word_lower) < 2:
            continue
        if word_lower in _keyword_dict and word_lower not in seen_words:
            found.append({
                'word': word_lower,
                'severity': _keyword_dict[word_lower],
            })
            seen_words.add(word_lower)

    # Also check for multi-character keyword substrings
    for keyword, severity in _keyword_dict.items():
        if keyword not in seen_words and len(keyword) >= 2 and keyword in text:
            found.append({
                'word': keyword,
                'severity': severity,
                'matched_as': 'substring',
            })
            seen_words.add(keyword)

    keyword_count = len(found)

    # Calculate stress score
    if keyword_count > 0:
        avg_severity = sum(f['severity'] for f in found) / keyword_count
        text_amount_factor = min(1.0, total_chars / 50)
        raw_score = avg_severity * text_amount_factor
        if total_chars < 5:
            raw_score *= 0.3
        stress_score = round(min(100, raw_score), 1)
    else:
        stress_score = 0

    return {
        'keywords_found': found,
        'keyword_count': keyword_count,
        'stress_score': stress_score,
    }
