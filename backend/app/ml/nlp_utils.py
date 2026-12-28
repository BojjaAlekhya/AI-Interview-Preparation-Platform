import re
from typing import Dict, List, Set

STOPWORDS: Set[str] = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can",
    "could", "did", "do", "does", "doing", "done", "for", "from", "had", "has",
    "have", "having", "he", "her", "here", "hers", "him", "his", "how", "i",
    "if", "in", "into", "is", "it", "its", "just", "me", "more", "most", "my",
    "no", "not", "of", "on", "or", "other", "our", "out", "over", "own", "same",
    "she", "should", "so", "some", "such", "than", "that", "the", "their",
    "them", "then", "there", "these", "they", "this", "those", "through", "to",
    "too", "under", "up", "very", "was", "we", "were", "what", "when", "where",
    "which", "while", "who", "why", "will", "with", "would", "you", "your",
}

STAR_INDICATORS: Dict[str, List[str]] = {
    "situation": [
        "situation", "context", "background", "when i was", "during my",
        "at my previous", "in a project", "on a team", "faced a", "challenge",
    ],
    "task": [
        "task", "responsible", "assigned", "goal", "objective", "needed to",
        "my role", "expected to", "aimed to", "requirement",
    ],
    "action": [
        "action", "implemented", "built", "designed", "refactored", "analyzed",
        "created", "collaborated", "led", "optimized", "debugged", "resolved",
        "tested", "proposed", "automated",
    ],
    "result": [
        "result", "outcome", "impact", "improved", "reduced", "increased",
        "achieved", "delivered", "learned", "successfully", "percent", "%",
        "faster", "saved",
    ],
}


def normalize_text(text: str) -> str:
    """Lowercase and normalize whitespace and punctuation while preserving tech tokens."""
    if not text:
        return ""
    cleaned = text.lower()
    cleaned = re.sub(r"[^a-z0-9\+\#\.\-\s%/]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def simple_stem(token: str) -> str:
    """Lightweight deterministic suffix normalization for English technical tokens."""
    if len(token) <= 4:
        return token
    for suffix in ("izations", "ization", "ations", "ation", "ments", "ment", "ities", "ity", "ingly", "edly", "ing", "ies", "ied", "ers", "es", "ed", "ly", "s"):
        if token.endswith(suffix) and len(token) - len(suffix) >= 3:
            if suffix == "ies" or suffix == "ied":
                return token[:-3] + "y"
            return token[: -len(suffix)]
    return token


def tokenize(text: str, remove_stopwords: bool = True, stem: bool = False) -> List[str]:
    """Tokenize text into clean words."""
    normalized = normalize_text(text)
    raw_tokens = re.findall(r"[a-z0-9\+\#]+(?:[\.\-][a-z0-9]+)*", normalized)
    tokens: List[str] = []
    for tok in raw_tokens:
        if remove_stopwords and tok in STOPWORDS:
            continue
        if len(tok) == 1 and tok not in ("c", "r"):
            continue
        tokens.append(simple_stem(tok) if stem else tok)
    return tokens


def split_sentences(text: str) -> List[str]:
    """Split text into non-empty sentences."""
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 3]


def analyze_star_structure(text: str) -> Dict[str, bool]:
    """Detect presence of Situation, Task, Action, and Result signals in HR answers."""
    lowered = text.lower()
    return {
        component: any(marker in lowered for marker in markers)
        for component, markers in STAR_INDICATORS.items()
    }


def compute_clarity_and_structure(text: str, is_hr: bool = False) -> float:
    """Score answer clarity, completeness, and structure on a 0-100 scale."""
    words = tokenize(text, remove_stopwords=False, stem=False)
    content_words = tokenize(text, remove_stopwords=True, stem=False)
    word_count = len(words)
    sentences = split_sentences(text)

    if word_count == 0:
        return 0.0

    # Length adequacy: concise yet thorough (sweet spot ~40-180 words)
    if word_count < 8:
        length_score = word_count * 4.0
    elif word_count < 25:
        length_score = 32.0 + (word_count - 8) * 2.2
    elif word_count <= 220:
        length_score = 70.0 + min(30.0, (word_count - 25) * 0.4)
    else:
        length_score = 95.0

    # Lexical diversity penalizes repetitive spam
    unique_ratio = len(set(content_words)) / max(1, len(content_words))
    diversity_score = min(100.0, unique_ratio * 125.0)

    # Multi-sentence organization bonus
    structure_score = min(100.0, 45.0 + len(sentences) * 14.0)

    base_clarity = 0.45 * length_score + 0.30 * diversity_score + 0.25 * structure_score

    if is_hr:
        star = analyze_star_structure(text)
        star_hits = sum(1 for found in star.values() if found)
        star_bonus = (star_hits / 4.0) * 100.0
        base_clarity = 0.65 * base_clarity + 0.35 * star_bonus

    return round(min(100.0, max(0.0, base_clarity)), 2)


REASONING_CONNECTORS: List[str] = [
    "because", "since", "therefore", "thus", "for example", "for instance",
    "such as", "however", "whereas", "while", "although", "trade-off",
    "tradeoff", "advantage", "disadvantage", "in contrast", "on the other hand",
    "first", "second", "finally", "consequently", "which means", "so that",
    "in order to", "as a result",
]


def compute_logic_score(text: str) -> float:
    """Measure logical flow via causal/comparative discourse markers and multi-sentence structure."""
    if not text or not text.strip():
        return 0.0
    lowered = text.lower()
    sentences = split_sentences(text)
    words = tokenize(text, remove_stopwords=False, stem=False)
    if len(words) < 5:
        return 10.0

    connector_hits = sum(1 for marker in REASONING_CONNECTORS if marker in lowered)
    connector_score = min(100.0, 25.0 + connector_hits * 22.0)
    sentence_flow = min(100.0, 35.0 + len(sentences) * 18.0)
    return round(min(100.0, 0.55 * connector_score + 0.45 * sentence_flow), 2)

