"""
EthiScout Analyzer — Sentiment + Ethics Scoring Engine
"""
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
import re

analyzer = SentimentIntensityAnalyzer()

TOXIC_PATTERNS = [
    r"\b(idiot|stupid|moron|dumb|fool|hate|kill|useless|trash|garbage|awful|terrible|scam)\b",
    r"\b(f+u+c+k|sh[i1]t|b[i1]tch|a[s$][s$]hole|wtf|stfu)\b",
    r"\b(racist|sexist|discrimination|harassment|abuse|toxic|offensive)\b",
]
POSITIVE_PATTERNS = [
    r"\b(thank|appreciate|helpful|great|excellent|brilliant|insightful|well done|amazing|kudos)\b",
    r"\b(contribute|open.?source|collaborate|fix|improve|document|review|mentor)\b",
    r"\b(learn|educate|share|explain|support|community|constructive)\b",
]

def score_text(text: str) -> dict:
    if not text or not text.strip():
        return {"compound": 0, "flags": [], "label": "Neutral"}
    vs = analyzer.polarity_scores(text)
    compound = vs["compound"]
    flags = []
    lower = text.lower()
    for p in TOXIC_PATTERNS:
        if re.search(p, lower):
            flags.append({"type": "red", "reason": f"Toxic language detected: `{p}`"})
    for p in POSITIVE_PATTERNS:
        if re.search(p, lower):
            flags.append({"type": "green", "reason": "Constructive/positive engagement"})
    if compound >= 0.35:
        label = "Positive"
    elif compound <= -0.35:
        label = "Negative"
    else:
        label = "Neutral"
    return {"compound": round(compound, 3), "flags": flags, "label": label}

def compute_platform_score(texts: list[str]) -> dict:
    if not texts:
        return {"score": 50, "green_flags": [], "red_flags": [], "avg_sentiment": 0}
    results = [score_text(t) for t in texts]
    avg = sum(r["compound"] for r in results) / len(results)
    green = [f["reason"] for r in results for f in r["flags"] if f["type"] == "green"]
    red   = [f["reason"] for r in results for f in r["flags"] if f["type"] == "red"]
    # Ethics score: 0-100 normalised from [-1,1] with red-flag penalty
    base = (avg + 1) / 2 * 100
    penalty = min(len(red) * 8, 40)
    bonus   = min(len(green) * 3, 20)
    score = max(0, min(100, base - penalty + bonus))
    return {
        "score": round(score, 1),
        "green_flags": list(set(green))[:5],
        "red_flags": list(set(red))[:5],
        "avg_sentiment": round(avg, 3),
    }
