import os
import json
from typing import Dict, Any, Optional
from app.models import Queue, Sentiment, Profile360, LegacyPattern

# OpenAI client setup (optional)
try:
    import openai
    OPENAI_AVAILABLE = bool(os.getenv("OPENAI_API_KEY"))
    if OPENAI_AVAILABLE:
        openai.api_key = os.getenv("OPENAI_API_KEY")
except ImportError:
    OPENAI_AVAILABLE = False


def classify(text: str) -> Dict[str, Any]:
    """
    Classify user text for intent and sentiment.
    Uses OpenAI if available, falls back to rule-based classification.
    """
    if OPENAI_AVAILABLE:
        try:
            return _classify_with_openai(text)
        except Exception as e:
            print(f"OpenAI classification failed: {e}")
            # Fall through to rule-based

    return _classify_rule_based(text)


def _classify_with_openai(text: str) -> Dict[str, Any]:
    """Classify using OpenAI API"""
    prompt = f"""Analyze this customer support message and classify it.

    Message: "{text}"

    Respond with a JSON object containing:
    - intent: one of "Billing", "Network", "Provisioning", "General"
    - sentiment: one of "negative", "neutral", "positive"
    - confidence: float between 0.0 and 1.0

    Consider:
    - Billing: payments, invoices, charges, refunds, billing errors
    - Network: connectivity, outages, slow speeds, signal issues
    - Provisioning: new services, SIM cards, activation, setup
    - General: account info, general inquiries, other requests
    """

    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        max_tokens=200,
        temperature=0.1
    )

    result = json.loads(response.choices[0].message.content)
    return {
        "intent": result.get("intent", "General"),
        "sentiment": result.get("sentiment", "neutral"),
        "confidence": float(result.get("confidence", 0.5))
    }


def _classify_rule_based(text: str) -> Dict[str, Any]:
    """Rule-based classification fallback"""
    text_lower = text.lower()

    # Intent classification
    intent = "General"
    intent_confidence = 0.5

    billing_keywords = ["bill", "charge", "payment", "invoice", "refund", "money", "cost", "double bill", "overcharge"]
    network_keywords = ["slow", "down", "outage", "connection", "signal", "speed", "red light", "los", "offline"]
    provisioning_keywords = ["sim", "activate", "setup", "new service", "provision", "install", "not working"]

    billing_matches = sum(1 for kw in billing_keywords if kw in text_lower)
    network_matches = sum(1 for kw in network_keywords if kw in text_lower)
    provisioning_matches = sum(1 for kw in provisioning_keywords if kw in text_lower)

    max_matches = max(billing_matches, network_matches, provisioning_matches)

    if max_matches > 0:
        intent_confidence = min(0.9, 0.4 + (max_matches * 0.2))

        if billing_matches == max_matches:
            intent = "Billing"
        elif network_matches == max_matches:
            intent = "Network"
        elif provisioning_matches == max_matches:
            intent = "Provisioning"

    # Sentiment classification
    sentiment = "neutral"
    negative_words = ["angry", "frustrated", "terrible", "awful", "worst", "hate", "useless", "horrible"]
    positive_words = ["great", "excellent", "good", "thank", "happy", "satisfied", "perfect"]

    negative_count = sum(1 for word in negative_words if word in text_lower)
    positive_count = sum(1 for word in positive_words if word in text_lower)

    if negative_count > positive_count and negative_count > 0:
        sentiment = "negative"
    elif positive_count > negative_count and positive_count > 0:
        sentiment = "positive"

    return {
        "intent": intent,
        "sentiment": sentiment,
        "confidence": intent_confidence
    }


def compose_reply(issue_text: str, profile: Optional[Profile360] = None,
                  pattern: Optional[LegacyPattern] = None) -> str:
    """
    Compose a bot reply based on the issue and context.
    """
    if pattern:
        # Use pattern's customer-friendly copy
        return pattern.customer_copy

    # Generic helpful response
    customer_name = profile.name.split()[0] if profile else "Customer"

    return f"Hi {customer_name}, I understand your concern. Let me help you with this issue. I'm creating a support ticket for you and our team will get back to you shortly."
