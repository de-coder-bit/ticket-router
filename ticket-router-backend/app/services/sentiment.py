"""
Sentiment analysis service
Analyzes customer sentiment from ticket content
"""
from typing import Dict, List, Tuple
import re

# Sentiment keywords and weights
SENTIMENT_LEXICON = {
    "positive": {
        "happy": 2, "great": 2, "good": 1, "awesome": 2, "excellent": 2,
        "love": 2, "perfect": 2, "satisfied": 2, "thank": 1, "appreciate": 1,
        "works": 1, "fixed": 1, "resolved": 1, "helpful": 1, "amazing": 2,
        "wonderful": 2, "fantastic": 2, "brilliant": 2, "pleased": 1
    },
    "negative": {
        "bad": -2, "terrible": -3, "awful": -3, "horrible": -3, "frustrated": -2,
        "angry": -2, "upset": -2, "disappointed": -2, "useless": -2, "broken": -2,
        "not working": -2, "issue": -1, "problem": -1, "error": -1, "fail": -2,
        "hate": -3, "worst": -3, "annoying": -2, "unacceptable": -3, "waste": -2
    },
    "urgent_indicators": {
        "urgent": -3, "asap": -2, "immediately": -2, "emergency": -3,
        "critical": -3, "blocking": -2, "stop work": -2, "deadline": -1
    }
}

def analyze_sentiment(text: str) -> Dict[str, any]:
    """
    Analyze sentiment of ticket text
    
    Args:
        text: Ticket description text
    
    Returns:
        Dictionary with sentiment analysis results
    """
    text_lower = text.lower()
    
    # Calculate sentiment score
    total_score = 0
    matched_words = {
        "positive": [],
        "negative": [],
        "urgent": []
    }
    
    # Check for sentiment matches
    for word, score in SENTIMENT_LEXICON["positive"].items():
        if word in text_lower:
            total_score += score
            matched_words["positive"].append(word)
    
    for word, score in SENTIMENT_LEXICON["negative"].items():
        if word in text_lower:
            total_score += score
            matched_words["negative"].append(word)
    
    for word, score in SENTIMENT_LEXICON["urgent_indicators"].items():
        if word in text_lower:
            total_score += score
            matched_words["urgent"].append(word)
    
    # Determine sentiment label
    if total_score > 2:
        sentiment = "very_positive"
        emotion = "satisfied"
    elif total_score > 0:
        sentiment = "positive"
        emotion = "happy"
    elif total_score == 0:
        sentiment = "neutral"
        emotion = "neutral"
    elif total_score > -3:
        sentiment = "negative"
        emotion = "frustrated"
    else:
        sentiment = "very_negative"
        emotion = "angry"
    
    # Calculate confidence based on number of matches
    total_matches = len(matched_words["positive"]) + len(matched_words["negative"]) + len(matched_words["urgent"])
    confidence = min(0.95, 0.5 + (total_matches * 0.1)) if total_matches > 0 else 0.5
    
    # Detect if urgent action needed
    is_urgent = total_score <= -3 or len(matched_words["urgent"]) >= 2
    
    return {
        "sentiment": sentiment,
        "emotion": emotion,
        "score": total_score,
        "confidence": round(confidence, 2),
        "is_urgent": is_urgent,
        "matched_keywords": matched_words,
        "requires_escalation": sentiment in ["very_negative", "negative"] or is_urgent
    }

def get_sentiment_summary(tickets: List[str]) -> Dict[str, float]:
    """Get sentiment summary for multiple tickets"""
    if not tickets:
        return {"average_score": 0, "positive_ratio": 0, "negative_ratio": 0}
    
    scores = []
    sentiments = []
    
    for ticket in tickets:
        result = analyze_sentiment(ticket)
        scores.append(result["score"])
        sentiments.append(result["sentiment"])
    
    positive_count = sum(1 for s in sentiments if s in ["positive", "very_positive"])
    negative_count = sum(1 for s in sentiments if s in ["negative", "very_negative"])
    
    return {
        "average_score": round(sum(scores) / len(scores), 2),
        "positive_ratio": round(positive_count / len(tickets), 2),
        "negative_ratio": round(negative_count / len(tickets), 2),
        "neutral_ratio": round(1 - (positive_count + negative_count) / len(tickets), 2),
        "total_analyzed": len(tickets)
    }

def suggest_response_tone(sentiment_result: Dict[str, any]) -> str:
    """Suggest appropriate response tone based on sentiment"""
    sentiment = sentiment_result["sentiment"]
    
    tone_map = {
        "very_positive": "Enthusiastic and grateful",
        "positive": "Friendly and appreciative",
        "neutral": "Professional and informative",
        "negative": "Empathetic and solution-focused",
        "very_negative": "Apologetic and urgent priority"
    }
    
    if sentiment_result["is_urgent"]:
        return "URGENT: Immediate attention required with priority handling"
    
    return tone_map.get(sentiment, "Professional and courteous")