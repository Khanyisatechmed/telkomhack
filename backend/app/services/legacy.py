from typing import Optional
from app.models import LegacyPattern
from app.services.store import get_legacy_patterns


def match_legacy(text: str) -> Optional[LegacyPattern]:
    """
    Match user text against legacy patterns using keyword matching.
    Returns the best matching pattern with highest confidence, or None.
    """
    if not text:
        return None

    text_lower = text.lower()
    patterns = get_legacy_patterns()

    best_match = None
    best_score = 0.0

    for pattern in patterns.values():
        # Count keyword matches
        matches = 0
        for keyword in pattern.match_keywords:
            if keyword.lower() in text_lower:
                matches += 1

        # Calculate match score (percentage of keywords found)
        if matches > 0:
            score = (matches / len(pattern.match_keywords)) * pattern.confidence
            if score > best_score:
                best_score = score
                best_match = pattern

    # Only return patterns with significant confidence
    if best_match and best_score >= 0.3:  # Minimum threshold
        return best_match

    return None


def load_patterns():
    """
    Load patterns from data source (already handled by store.seed())
    This is a stub for potential future dynamic loading.
    """
    patterns = get_legacy_patterns()
    print(f"Legacy patterns loaded: {len(patterns)}")
    return patterns
