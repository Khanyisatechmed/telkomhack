"""
Smart Troubleshooting Service
Provides intelligent suggestions before escalating to human agents
"""

from typing import Optional, Dict, List, Any

def get_troubleshooting_suggestions(text: str, classification: dict, profile: Any) -> Optional[dict]:
    """
    Generate intelligent troubleshooting suggestions based on user input

    Args:
        text: User's complaint text
        classification: LLM classification result
        profile: Customer profile

    Returns:
        Dict with suggestions and metadata, or None if no suggestions available
    """

    text_lower = text.lower()
    intent = classification.get("intent", "").lower()
    suggestions = []
    issue_category = ""
    confidence = classification.get("confidence", 0.7)

    # Network/Connectivity Issues
    if intent in ["network", "connectivity", "technical_support"] or any(keyword in text_lower for keyword in ["internet", "connection", "network", "wifi", "slow", "speed", "down", "offline"]):

        if any(keyword in text_lower for keyword in ["slow", "speed", "buffering", "loading"]):
            issue_category = "Slow Connection"
            suggestions = [
                "Check if other devices are using bandwidth (streaming, downloads, gaming)",
                "Restart your router by unplugging it for 30 seconds, then plug back in",
                "Move closer to your router to test if signal strength improves",
                "Run a speed test at speedtest.net and note the results",
                "Close unnecessary browser tabs and applications"
            ]

        elif any(keyword in text_lower for keyword in ["wifi", "wireless", "signal"]):
            issue_category = "WiFi Issues"
            suggestions = [
                "Restart your Wi-Fi router and wait 2-3 minutes for full startup",
                "Check if the issue affects all devices or just one device",
                "Try connecting via ethernet cable to test if it's a WiFi-specific issue",
                "Move to different locations to test signal strength",
                "Check for interference from microwaves, baby monitors, or other devices"
            ]

        elif any(keyword in text_lower for keyword in ["down", "offline", "not working", "no internet"]):
            issue_category = "Connection Down"
            suggestions = [
                "Check all cable connections to your modem and router",
                "Look for service outage notifications on our website or social media",
                "Restart both your modem and router in sequence",
                "Check if power and internet indicator lights are showing correctly",
                "Try connecting a device directly via ethernet to isolate the issue"
            ]

        elif any(keyword in text_lower for keyword in ["red light", "orange light", "los", "power"]):
            issue_category = "Equipment Status Lights"
            suggestions = [
                "Check if all cables are securely connected to your modem/router",
                "Unplug the power cable for 30 seconds, then reconnect",
                "Check if any cables appear damaged or loose",
                "Try using a different ethernet cable if available",
                "Note which specific lights are red/orange and their patterns (solid/flashing)"
            ]

    # Billing Issues
    elif intent == "billing" or any(keyword in text_lower for keyword in ["bill", "charge", "payment", "invoice", "cost"]):

        if any(keyword in text_lower for keyword in ["double", "twice", "overcharge", "extra"]):
            issue_category = "Billing Discrepancies"
            suggestions = [
                "Check your latest invoice for any new services, upgrades, or one-time fees",
                "Verify if you exceeded your data allowance, which may incur additional charges",
                "Review any recent plan changes or service additions",
                "Check for installation fees, equipment rentals, or activation charges",
                "Compare this month's bill with previous months to identify differences"
            ]

        elif any(keyword in text_lower for keyword in ["payment", "declined", "failed"]):
            issue_category = "Payment Issues"
            suggestions = [
                "Check if your payment method (card/bank account) has sufficient funds",
                "Verify that your payment details are up to date",
                "Contact your bank to ensure the payment wasn't blocked",
                "Try using an alternative payment method",
                "Check if there are any holds or restrictions on your account"
            ]

    # Mobile/SIM Issues
    elif intent == "provisioning" or any(keyword in text_lower for keyword in ["sim", "mobile", "phone", "activation"]):

        if any(keyword in text_lower for keyword in ["sim", "card"]):
            issue_category = "SIM Card Issues"
            suggestions = [
                "Remove the SIM card and reinsert it, ensuring it's properly seated",
                "Restart your phone after reinserting the SIM card",
                "Check if your phone is unlocked and compatible with our network",
                "Try the SIM card in another compatible device to test functionality",
                "Ensure the SIM card isn't damaged or scratched"
            ]

        elif any(keyword in text_lower for keyword in ["activation", "new", "setup"]):
            issue_category = "Service Activation"
            suggestions = [
                "Allow up to 24 hours for full service activation",
                "Restart your device to refresh network settings",
                "Check if you've completed all required activation steps",
                "Ensure your device software is up to date",
                "Try manually selecting our network in your phone's settings"
            ]

    # Email/App Issues
    elif intent == "technical_support" or any(keyword in text_lower for keyword in ["email", "app", "website", "login"]):

        if any(keyword in text_lower for keyword in ["email", "webmail"]):
            issue_category = "Email Issues"
            suggestions = [
                "Check your email settings against our configuration guide",
                "Try accessing email through our webmail portal instead",
                "Clear your email app's cache and data",
                "Remove and re-add your email account",
                "Check if the issue occurs on both mobile and desktop"
            ]

        elif any(keyword in text_lower for keyword in ["app", "website", "portal"]):
            issue_category = "App/Website Issues"
            suggestions = [
                "Clear your browser cache and cookies",
                "Try using an incognito/private browsing window",
                "Update your browser or mobile app to the latest version",
                "Disable browser extensions temporarily",
                "Try accessing from a different device or browser"
            ]

    # Return suggestions if found
    if suggestions:
        return {
            "suggestions": suggestions,
            "issue_category": issue_category,
            "confidence": min(confidence + 0.1, 1.0),  # Slight confidence boost for having suggestions
            "suggestion_count": len(suggestions),
            "customer_type": _get_customer_type(profile)
        }

    return None

def _get_customer_type(profile: Any) -> str:
    """Determine customer type for personalized suggestions"""

    if not profile or not profile.products:
        return "standard"

    # Check for business customers
    if any(product.type == "Business" for product in profile.products):
        return "business"

    # Check for premium customers
    premium_plans = ["Fibre 200Mbps", "Fibre 1Gbps", "Mobile Unlimited Pro"]
    if any(product.plan in premium_plans for product in profile.products):
        return "premium"

    return "standard"

def should_offer_troubleshooting(classification: dict, text: str) -> bool:
    """
    Determine if troubleshooting should be offered before escalation

    Args:
        classification: LLM classification result
        text: User input text

    Returns:
        Boolean indicating if troubleshooting should be offered
    """

    intent = classification.get("intent", "").lower()
    sentiment = classification.get("sentiment", "").lower()
    text_lower = text.lower()

    # Don't offer troubleshooting for these scenarios
    skip_troubleshooting = [
        # Very negative sentiment - customer is already frustrated
        sentiment in ["very_negative", "angry"],

        # Billing/account issues typically need human intervention
        intent in ["billing", "account", "complaint"],

        # Customer explicitly asks for human
        any(phrase in text_lower for phrase in [
            "speak to", "talk to", "human", "agent", "representative",
            "supervisor", "manager", "escalate"
        ]),

        # Emergency/critical issues
        any(phrase in text_lower for phrase in [
            "emergency", "urgent", "critical", "security", "fraud",
            "unauthorized", "hacked"
        ]),

        # Complex issues that clearly need human intervention
        any(phrase in text_lower for phrase in [
            "contract", "cancellation", "terminate", "disconnect",
            "legal", "dispute", "complaint", "refund"
        ])
    ]

    if any(skip_troubleshooting):
        return False

    # Offer troubleshooting for technical issues
    offer_troubleshooting = [
        # Technical intents
        intent in ["network", "connectivity", "technical_support", "provisioning"],

        # Technical keywords
        any(keyword in text_lower for keyword in [
            "internet", "wifi", "connection", "slow", "speed", "down",
            "router", "modem", "sim", "email", "app", "website"
        ])
    ]

    return any(offer_troubleshooting)

def get_escalation_context(attempted_steps: List[str], original_issue: str) -> dict:
    """
    Generate context for escalation after troubleshooting attempts

    Args:
        attempted_steps: List of troubleshooting steps the customer tried
        original_issue: The customer's original complaint

    Returns:
        Context dict for agent handoff
    """

    return {
        "troubleshooting_attempted": True,
        "steps_tried": attempted_steps,
        "original_issue": original_issue,
        "escalation_reason": "Customer attempted self-service troubleshooting but issue persists",
        "agent_notes": f"Customer has already tried {len(attempted_steps)} troubleshooting steps. " +
                      "Issue requires technical investigation.",
        "priority_boost": True  # Increase priority since customer attempted self-service
    }
