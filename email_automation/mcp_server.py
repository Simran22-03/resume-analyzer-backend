import os
import smtplib
from email.message import EmailMessage
from pathlib import Path

from dotenv import load_dotenv
from mcp.server import MCPServer


# ============================================================
# ENVIRONMENT
# ============================================================

load_dotenv()


# ============================================================
# MCP SERVER
# ============================================================

mcp = MCPServer(
    name="AI Resume Analyzer Email Server",
    title="AI Resume Analyzer Email Automation",
    description=(
        "MCP server responsible for sending automated "
        "emails for the AI Resume Analyzer platform."
    ),
    instructions=(
        "Use the send_email tool to send email notifications "
        "to registered users after successful completion "
        "of supported platform actions."
    ),
    version="1.0.0",
)


# ============================================================
# EMAIL CONFIGURATION
# ============================================================

EMAIL_HOST = os.getenv(
    "EMAIL_HOST",
    "smtp.gmail.com",
)

EMAIL_PORT = int(
    os.getenv(
        "EMAIL_PORT",
        "587",
    )
)

EMAIL_USE_TLS = os.getenv(
    "EMAIL_USE_TLS",
    "True",
).lower() == "true"

EMAIL_HOST_USER = os.getenv(
    "EMAIL_HOST_USER",
)

EMAIL_HOST_PASSWORD = os.getenv(
    "EMAIL_HOST_PASSWORD",
)

DEFAULT_FROM_EMAIL = os.getenv(
    "DEFAULT_FROM_EMAIL",
    EMAIL_HOST_USER,
)


# ============================================================
# EMAIL TOOL
# ============================================================

@mcp.tool()
def send_email(
    recipient_email: str,
    subject: str,
    message: str,
    attachment_path: str = "",
) -> str:
    """
    Send an email notification to a registered user.

    An optional PDF or ODT report can be attached.

    Args:
        recipient_email:
            Registered user's email address.

        subject:
            Email subject.

        message:
            Email body.

        attachment_path:
            Optional local path to a PDF or ODT file.

    Returns:
        Status message describing whether the email was sent.
    """

    # --------------------------------------------------------
    # Validate configuration
    # --------------------------------------------------------

    if not EMAIL_HOST_USER:
        return (
            "EMAIL_HOST_USER is not configured."
        )

    if not EMAIL_HOST_PASSWORD:
        return (
            "EMAIL_HOST_PASSWORD is not configured."
        )

    # --------------------------------------------------------
    # Validate request
    # --------------------------------------------------------

    if not recipient_email:
        return (
            "Recipient email is required."
        )

    if not subject:
        return (
            "Email subject is required."
        )

    if not message:
        return (
            "Email message is required."
        )

    # --------------------------------------------------------
    # Create email
    # --------------------------------------------------------

    email = EmailMessage()

    email["From"] = DEFAULT_FROM_EMAIL
    email["To"] = recipient_email
    email["Subject"] = subject

    email.set_content(message)

    # --------------------------------------------------------
    # Add attachment if provided
    # --------------------------------------------------------

    if attachment_path:

        file_path = Path(
            attachment_path
        )

        if not file_path.exists():
            return (
                f"Attachment file not found: "
                f"{attachment_path}"
            )

        if not file_path.is_file():
            return (
                f"Attachment path is not a file: "
                f"{attachment_path}"
            )

        # Only allow PDF and ODT reports
        allowed_extensions = {
            ".pdf",
            ".odt",
        }

        if file_path.suffix.lower() not in allowed_extensions:
            return (
                "Only PDF and ODT attachments "
                "are supported."
            )

        try:

            with open(
                file_path,
                "rb",
            ) as attachment_file:

                attachment_data = (
                    attachment_file.read()
                )

            if file_path.suffix.lower() == ".pdf":

                email.add_attachment(
                    attachment_data,
                    maintype="application",
                    subtype="pdf",
                    filename=file_path.name,
                )

            elif file_path.suffix.lower() == ".odt":

                email.add_attachment(
                    attachment_data,
                    maintype="application",
                    subtype="vnd.oasis.opendocument.text",
                    filename=file_path.name,
                )

        except Exception as error:

            return (
                f"Failed to attach report: "
                f"{str(error)}"
            )

    # --------------------------------------------------------
    # Send email
    # --------------------------------------------------------

    try:

        with smtplib.SMTP(
            EMAIL_HOST,
            EMAIL_PORT,
            timeout=30,
        ) as smtp:

            if EMAIL_USE_TLS:
                smtp.starttls()

            smtp.login(
                EMAIL_HOST_USER,
                EMAIL_HOST_PASSWORD,
            )

            smtp.send_message(email)

        if attachment_path:

            return (
                f"Email with attachment sent successfully "
                f"to {recipient_email}."
            )

        return (
            f"Email sent successfully to "
            f"{recipient_email}."
        )

    except smtplib.SMTPAuthenticationError:

        return (
            "Email authentication failed. "
            "Check the website Gmail address and "
            "Google App Password."
        )

    except smtplib.SMTPException as error:

        return (
            f"SMTP email error: {str(error)}"
        )

    except Exception as error:

        return (
            f"Unexpected email error: {str(error)}"
        )


# ============================================================
# SERVER START
# ============================================================

if __name__ == "__main__":
    mcp.run()