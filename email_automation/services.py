import asyncio

from .mcp_agent import send_email_via_mcp


# ============================================================
# EMAIL AUTOMATION SERVICE
# ============================================================

def send_automated_email(
    recipient_email: str,
    subject: str,
    message: str,
    attachment_path: str = "",
):
    """
    Send an automated email through the MCP email agent.

    This function acts as the integration point between
    Django features and the MCP email automation system.
    """

    if not recipient_email:

        raise ValueError(
            "Recipient email is required."
        )

    if not subject:

        raise ValueError(
            "Email subject is required."
        )

    if not message:

        raise ValueError(
            "Email message is required."
        )

    return asyncio.run(
        send_email_via_mcp(
            recipient_email=recipient_email,
            subject=subject,
            message=message,
            attachment_path=attachment_path,
        )
    )