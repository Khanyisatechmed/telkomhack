from typing import Dict, List, Any
from app.models import Queue, Priority, Routing


def route(intake: Dict[str, Any], context: Dict[str, Any]) -> Routing:
    """
    Route ticket to appropriate queue and set priority.
    No ping-pong routing - one-time decisive routing.

    Args:
        intake: Ticket intake data with intent, sentiment, product, region
        context: Additional context like outage_flag, vip status

    Returns:
        Routing object with queue, priority, rules_hit, confidence
    """
    intent = intake.get("intent", "General")
    sentiment = intake.get("sentiment", "neutral")
    product = intake.get("product", "")
    region = intake.get("region", "")

    outage_flag = context.get("outage_flag", False)
    vip = context.get("vip", False)

    rules_hit = []
    confidence = 0.5

    # Default queue mapping by intent
    queue_map = {
        "Billing": Queue.BILLING,
        "Network": Queue.NETWORK,
        "Provisioning": Queue.PROVISIONING,
        "General": Queue.GENERAL
    }

    queue = queue_map.get(intent, Queue.GENERAL)
    priority = Priority.P3  # Default

    # Rule 1: Critical outage handling
    if outage_flag and intent == "Network":
        queue = Queue.NETWORK
        priority = Priority.P0
        rules_hit.append("outage_escalation")
        confidence = 0.95
        reason = f"Regional outage detected in {region} with network complaint"

    # Rule 2: Service down scenarios
    elif _is_service_down(intake):
        if intent == "Billing" and _is_billing_fraud(intake):
            priority = Priority.P1
            rules_hit.append("billing_fraud")
        elif intent == "Network":
            priority = Priority.P1
            rules_hit.append("service_down")
        else:
            priority = Priority.P2
            rules_hit.append("service_degraded")
        confidence = 0.8

    # Rule 3: Sentiment-based priority adjustment
    elif sentiment == "negative":
        if priority == Priority.P3:
            priority = Priority.P2
        elif priority == Priority.P2:
            priority = Priority.P1
        rules_hit.append("negative_sentiment_escalation")
        confidence += 0.1

    # Rule 4: VIP customer handling
    if vip:
        if priority == Priority.P3:
            priority = Priority.P2
        elif priority == Priority.P2:
            priority = Priority.P1
        rules_hit.append("vip_escalation")
        confidence += 0.1

    # Rule 5: Product-specific routing adjustments
    if "Fibre" in product and intent == "Network":
        # Fibre issues often need specialized handling
        rules_hit.append("fibre_specialized")
        confidence += 0.1

    # Generate routing reason
    if not rules_hit:
        reason = f"Standard routing: {intent} → {queue.value}"
        rules_hit.append("standard_routing")
    else:
        reason = f"Applied rules: {', '.join(rules_hit)}"

    return Routing(
        queue=queue,
        reason=reason,
        rules_hit=rules_hit,
        confidence=min(1.0, confidence)
    )


def _is_service_down(intake: Dict[str, Any]) -> bool:
    """Check if the issue indicates service is completely down"""
    message = intake.get("message", "").lower()

    down_indicators = [
        "not working", "completely down", "no service", "totally offline",
        "can't connect", "no internet", "service down", "offline", "dead"
    ]

    return any(indicator in message for indicator in down_indicators)


def _is_billing_fraud(intake: Dict[str, Any]) -> bool:
    """Check if billing issue might be fraud-related"""
    message = intake.get("message", "").lower()

    fraud_indicators = [
        "unauthorized", "fraud", "didn't authorize", "charged without permission",
        "suspicious charge", "identity theft", "account hacked"
    ]

    return any(indicator in message for indicator in fraud_indicators)


def get_priority_sla_config(priority: Priority) -> Dict[str, int]:
    """Get SLA configuration for priority level (in minutes)"""
    sla_config = {
        Priority.P0: {"tta": 5, "ttr": 240},      # 5min TTA, 4h TTR
        Priority.P1: {"tta": 30, "ttr": 1440},    # 30min TTA, 24h TTR
        Priority.P2: {"tta": 240, "ttr": 2880},   # 4h TTA, 48h TTR
        Priority.P3: {"tta": 480, "ttr": 4320}    # 8h TTA, 72h TTR
    }

    return sla_config.get(priority, sla_config[Priority.P3])
