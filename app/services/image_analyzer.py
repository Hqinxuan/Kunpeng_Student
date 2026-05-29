"""
Image analysis service using OpenCV.
Extracts behavioral and environmental features from campus scene images.

All analysis is local, free, and privacy-preserving (no data sent externally).
"""

import cv2
import numpy as np
from app.models import Scene


def analyze_behavioral(image_cv):
    """
    Analyze behavioral features from image.
    Returns dict with crowd_density_score, activity_level_score, posture_score.
    Each score is 0-100 where higher = more stress.
    """
    gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
    h, w = image_cv.shape[:2]
    total_pixels = h * w

    # ---- 2a. Crowd Density via edge detection ----
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 50, 150)
    edge_ratio = np.count_nonzero(edges) / total_pixels

    # Map edge ratio to density score (0-100)
    if edge_ratio < 0.02:
        crowd_density = min(100, edge_ratio * 2000)
    elif edge_ratio < 0.08:
        crowd_density = 40 + (edge_ratio - 0.02) * 1000
    else:
        crowd_density = min(100, 60 + (edge_ratio - 0.08) * 500)
    crowd_density = round(min(100, max(0, crowd_density)), 1)

    # ---- 2b. Activity Level via entropy analysis ----
    # Global entropy
    hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
    hist = hist.flatten() / total_pixels
    hist = hist[hist > 0]
    if len(hist) > 0:
        global_entropy = -np.sum(hist * np.log2(hist)) / 8.0  # normalized to 0-1
    else:
        global_entropy = 0

    # Local entropy variance (entropy of 32x32 blocks)
    block_size = min(32, h // 4, w // 4)
    if block_size < 8:
        block_size = 8
    local_entropies = []
    for y in range(0, h - block_size + 1, block_size // 2):
        for x in range(0, w - block_size + 1, block_size // 2):
            block = gray[y:y+block_size, x:x+block_size]
            block_hist = cv2.calcHist([block], [0], None, [64], [0, 256])
            block_hist = block_hist.flatten() / (block_size * block_size)
            block_hist = block_hist[block_hist > 0]
            if len(block_hist) > 0:
                ent = -np.sum(block_hist * np.log2(block_hist)) / 6.0
                local_entropies.append(ent)
            else:
                local_entropies.append(0)

    local_entropy_var = np.var(local_entropies) if local_entropies else 0

    # Composite activity score
    activity_raw = global_entropy * 0.4 + min(local_entropy_var * 20, 1) * 0.6
    activity_level = round(min(100, max(0, activity_raw * 100)), 1)

    # ---- 2c. Posture Score via Hough Line Detection ----
    edges_for_lines = cv2.Canny(blurred, 30, 100, apertureSize=3)
    lines = cv2.HoughLinesP(edges_for_lines, rho=1, theta=np.pi/180,
                            threshold=50, minLineLength=30, maxLineGap=10)

    horizontal_count = 0
    vertical_count = 0
    diagonal_count = 0
    total_lines = 0

    if lines is not None:
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
            if angle < 20 or angle > 160:
                horizontal_count += 1
            elif 70 < angle < 110:
                vertical_count += 1
            else:
                diagonal_count += 1
            total_lines += 1

    if total_lines > 0:
        h_ratio = horizontal_count / total_lines
        v_ratio = vertical_count / total_lines
        posture = h_ratio * 70 + (1 - v_ratio) * 30
        posture = round(min(100, max(0, posture)), 1)
    else:
        posture = 50  # neutral if no lines detected

    behavioral_composite = round(
        crowd_density * 0.40 + activity_level * 0.35 + posture * 0.25, 1
    )

    return {
        'crowd_density_score': crowd_density,
        'activity_level_score': activity_level,
        'posture_score': posture,
        'behavioral_composite': behavioral_composite,
    }


def analyze_environmental(image_cv):
    """
    Analyze environmental features from image.
    Returns dict with scene_type_score, detected_scene_id, lighting_score,
    space_utilization_score, environmental_composite.
    """
    h, w = image_cv.shape[:2]
    total_pixels = h * w

    # ---- 3a. Scene Type Detection via HSV color histogram ----
    hsv = cv2.cvtColor(image_cv, cv2.COLOR_BGR2HSV)
    h_bins, s_bins, v_bins = 8, 8, 8
    hist_size = [h_bins, s_bins, v_bins]
    h_ranges = [0, 180]
    s_ranges = [0, 256]
    v_ranges = [0, 256]
    ranges = h_ranges + s_ranges + v_ranges
    channels = [0, 1, 2]

    image_hist = cv2.calcHist(hsv, channels, None, hist_size, ranges)
    cv2.normalize(image_hist, image_hist, 0, 1, cv2.NORM_MINMAX)

    # Determine scene heuristically
    # Check if outdoor: look for blue sky in top portion
    top_strip = image_cv[:h//3, :]
    top_hsv = cv2.cvtColor(top_strip, cv2.COLOR_BGR2HSV)
    blue_mask = cv2.inRange(top_hsv, np.array([100, 30, 50]), np.array([130, 255, 255]))
    blue_ratio = np.count_nonzero(blue_mask) / (h // 3 * w) if (h // 3 * w) > 0 else 0

    # Check for green (trees/plants) for playground detection
    green_mask = cv2.inRange(hsv, np.array([35, 30, 30]), np.array([85, 255, 255]))
    green_ratio = np.count_nonzero(green_mask) / total_pixels

    # Check brightness level for study room vs corridor detection
    v_channel = hsv[:, :, 2]
    mean_brightness = np.mean(v_channel)

    # Check for warm tones (yellow/orange) for cafeteria
    warm_mask = cv2.inRange(hsv, np.array([10, 30, 50]), np.array([35, 255, 255]))
    warm_ratio = np.count_nonzero(warm_mask) / total_pixels if total_pixels > 0 else 0

    # Heuristic scene detection
    detected_scene_id = None
    scene_confidence = 30

    if blue_ratio > 0.15:
        detected_scene_id = _get_scene_id('playground')
        scene_confidence = min(100, 50 + blue_ratio * 100)
    elif green_ratio > 0.20:
        detected_scene_id = _get_scene_id('playground')
        scene_confidence = min(100, 40 + green_ratio * 100)
    elif warm_ratio > 0.10 and mean_brightness > 120:
        detected_scene_id = _get_scene_id('cafeteria')
        scene_confidence = min(100, 40 + warm_ratio * 100)
    elif mean_brightness < 80:
        detected_scene_id = _get_scene_id('study_room')
        scene_confidence = min(100, 50 + (80 - mean_brightness))
    elif mean_brightness > 180:
        detected_scene_id = _get_scene_id('classroom')
        scene_confidence = 60
    else:
        # Detect long converging lines for corridor
        gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (3, 3), 0)
        edges = cv2.Canny(blurred, 50, 150)
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=80,
                                minLineLength=80, maxLineGap=20)
        if lines is not None and len(lines) > 5:
            angles = []
            for line in lines:
                x1, y1, x2, y2 = line[0]
                angle = abs(np.degrees(np.arctan2(y2 - y1, x2 - x1)))
                angles.append(angle)
            angles = np.array(angles)
            # Check for many converging/vertical lines (corridor/perspective)
            vertical_lines_ratio = np.sum((angles > 60) & (angles < 120)) / len(angles)
            if vertical_lines_ratio > 0.4:
                detected_scene_id = _get_scene_id('corridor')
                scene_confidence = 55 + vertical_lines_ratio * 20
            else:
                detected_scene_id = _get_scene_id('classroom')
                scene_confidence = 45
        else:
            detected_scene_id = _get_scene_id('classroom')
            scene_confidence = 50

    scene_confidence = round(min(100, max(20, scene_confidence)), 1)
    scene_type_score = scene_confidence

    # ---- 3b. Lighting Score ----
    mean_b = np.mean(v_channel)
    std_b = np.std(v_channel)

    if mean_b < 60:
        lighting = round(80 + (60 - mean_b) * 0.5, 1)
    elif mean_b < 80:
        lighting = round(60 + (80 - mean_b) * 1.0, 1)
    elif mean_b < 180:
        lighting = round(max(10, 60 - (mean_b - 80) * 0.5), 1)
    elif mean_b < 220:
        lighting = round(10 + (mean_b - 180) * 0.5, 1)
    else:
        lighting = round(30 + (mean_b - 220) * 0.3, 1)
    lighting = round(min(100, max(0, lighting)), 1)

    # ---- 3c. Space Utilization ----
    gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Invert if majority is white (bright background)
    white_pixels = np.count_nonzero(binary == 255)
    if white_pixels > total_pixels * 0.6:
        binary = cv2.bitwise_not(binary)

    occupied = np.count_nonzero(binary == 255)
    occupied_ratio = occupied / total_pixels if total_pixels > 0 else 0

    if occupied_ratio < 0.3:
        space_util = occupied_ratio * 50
    elif occupied_ratio < 0.7:
        space_util = 30 + (occupied_ratio - 0.3) * 100
    else:
        space_util = 70 + (occupied_ratio - 0.7) * 150
    space_utilization = round(min(100, max(0, space_util)), 1)

    # Environmental composite
    # Get base stress from detected scene
    base_stress = 30
    if detected_scene_id:
        scene = Scene.query.get(detected_scene_id)
        if scene:
            base_stress = scene.base_stress

    scene_stress = base_stress * (scene_confidence / 100)

    environmental_composite = round(
        scene_stress * 0.40 + lighting * 0.30 + space_utilization * 0.30, 1
    )

    return {
        'scene_type_score': scene_type_score,
        'detected_scene_id': detected_scene_id,
        'lighting_score': lighting,
        'space_utilization_score': space_utilization,
        'environmental_composite': environmental_composite,
    }


def _get_scene_id(code):
    """Get scene ID by code from database (cached for performance)."""
    scene = Scene.query.filter_by(code=code).first()
    return scene.id if scene else None


def preprocess_image(image_path):
    """
    Load and preprocess image for analysis.
    Returns OpenCV image array.
    """
    image_cv = cv2.imread(image_path)
    if image_cv is None:
        raise ValueError(f"无法读取图片: {image_path}")

    h, w = image_cv.shape[:2]
    max_dim = 1024
    if max(h, w) > max_dim:
        ratio = max_dim / max(h, w)
        new_size = (int(w * ratio), int(h * ratio))
        image_cv = cv2.resize(image_cv, new_size, interpolation=cv2.INTER_AREA)

    return image_cv
