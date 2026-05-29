import numpy as np
from collections import Counter


def compute_stats(values):
    """Compute basic statistics for a list of values."""
    if not values:
        return {'avg': 0, 'min': 0, 'max': 0, 'median': 0, 'count': 0}
    arr = np.array(values, dtype=float)
    return {
        'avg': round(float(np.mean(arr)), 2),
        'min': round(float(np.min(arr)), 2),
        'max': round(float(np.max(arr)), 2),
        'median': round(float(np.median(arr)), 2),
        'count': len(values),
    }


def determine_warning_level(stress_index):
    """Determine warning level from stress index."""
    if stress_index < 30:
        return 'green'
    elif stress_index < 50:
        return 'yellow'
    elif stress_index < 70:
        return 'orange'
    else:
        return 'red'


def moving_average(values, window=7):
    """Calculate moving average for trend smoothing."""
    if len(values) < window:
        return values
    arr = np.array(values, dtype=float)
    return list(np.convolve(arr, np.ones(window)/window, mode='valid'))


def distribution_summary(values, bins=4):
    """Summarize distribution of values across warning levels."""
    if not values:
        return {'green': 0, 'yellow': 0, 'orange': 0, 'red': 0}
    levels = [determine_warning_level(v) for v in values]
    counter = Counter(levels)
    return {
        'green': counter.get('green', 0),
        'yellow': counter.get('yellow', 0),
        'orange': counter.get('orange', 0),
        'red': counter.get('red', 0),
    }
