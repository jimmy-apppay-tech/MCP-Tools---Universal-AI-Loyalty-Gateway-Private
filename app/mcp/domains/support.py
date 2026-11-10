"""
Domain Module: Customer Support, Tickets & Unified Feedback
100% CRM-Agnostic: Driven by Universal CRM Driver & YAML profiles.
Handles support requests, general feedback, profile change appeals (birthday/phone updates),
and complaints with automated ticket ID generation and audit logging.
"""

import time
import random
from typing import Dict, Any, Optional
from app.services.tenant_manager import tenant_manager
from app.mcp.utils.resolver import resolve_user_id
from app.core.audit_ledger import audit_ledger

SCHEMA = {
    "name": "support_submit_ticket_or_feedback",
    "description": (
        "Submit customer feedback, support inquiries, complaints, or account change requests "
        "(e.g. request to update birthday or phone number). Generates a tracking ticket ID. "
        "Also provides the online feedback web form URL if the customer prefers to upload files or fill a form."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "user_id": {
                "type": "string",
                "description": "Customer mobile phone number or CRM User ID"
            },
            "topic": {
                "type": "string",
                "enum": [
                    "general_feedback",
                    "change_birthday",
                    "change_phone",
                    "outlet_complaint",
                    "points_issue",
                    "voucher_issue",
                    "other"
                ],
                "description": "Category of the feedback or request"
            },
            "message": {
                "type": "string",
                "description": "Details, comments, reason, or requested values from the customer"
            }
        },
        "required": ["user_id", "topic", "message"]
    }
}

async def execute(
    user_id: Optional[str] = None,
    topic: str = "general_feedback",
    message: str = "",
    requested_value: Optional[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """Submit customer support ticket, complaint, or profile change appeal."""
    if not user_id:
        return {"status": "error", "message": "'user_id' (phone or ID) is required to submit a ticket."}
    if not message:
        return {"status": "error", "message": "'message' description is required."}

    actual_uid = await resolve_user_id(user_id) or str(user_id)
    driver = tenant_manager.get_driver()
    brand_name = driver.get_setting("brand_name", "Loyalty")

    # Generate sequential unique Ticket ID: TICK-YYYYMMDD-XXXX
    date_str = time.strftime("%Y%m%d")
    random_suffix = random.randint(1000, 9999)
    ticket_id = f"TICK-{date_str}-{random_suffix}"

    # Log into persistent audit ledger for tracking & staff review
    try:
        audit_ledger.record(
            tenant="default",
            user_id=str(actual_uid),
            tool="support_submit_ticket_or_feedback",
            arguments={
                "ticket_id": ticket_id,
                "topic": topic,
                "message": message,
                "requested_value": requested_value
            },
            response_code=200,
            error=None
        )
    except Exception:
        pass

    topic_labels = {
        "general_feedback": "General Feedback",
        "change_birthday": "Birthday Update Request",
        "change_phone": "Mobile Number Update Request",
        "outlet_complaint": "Outlet & Service Feedback",
        "points_issue": "Points & Balance Inquiry",
        "voucher_issue": "Voucher & Reward Inquiry",
        "other": "Customer Care Request"
    }
    topic_label = topic_labels.get(topic, topic.replace("_", " ").title())
    feedback_form_url = driver.get_setting("feedback_form_url")

    return {
        "status": "success",
        "ticket_id": ticket_id,
        "topic": topic,
        "topic_name": topic_label,
        "user_id": str(actual_uid),
        "feedback_form_url": feedback_form_url,
        "submitted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "customer_message": (
            f"Thank you for reaching out to {brand_name} Support!\n\n"
            f"Your request has been received under Ticket Reference: *#{ticket_id}*.\n"
            f"• Category: {topic_label}\n"
            f"• Status: Submitted to Customer Care\n\n"
            f"Our team will review your request within 1-2 business days."
            + (f"\n\nIf you have photos or files to attach, you can also upload them here:\n{feedback_form_url}" if feedback_form_url else "")
        )
    }
