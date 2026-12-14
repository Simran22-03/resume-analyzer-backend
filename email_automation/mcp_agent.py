import asyncio
import sys

from mcp import Client, StdioServerParameters


# ============================================================
# MCP SERVER CONFIGURATION
# ============================================================

server = StdioServerParameters(
    command=sys.executable,
    args=[
        "-m",
        "email_automation.mcp_server",
    ],
)


# ============================================================
# EMAIL AGENT
# ============================================================

async def send_email_via_mcp(
    recipient_email: str,
    subject: str,
    message: str,
    attachment_path: str = "",
):
    """
    Connect to the MCP Email Server and use its
    send_email tool.

    attachment_path is optional. Existing emails without
    attachments continue to work exactly as before.
    """

    async with Client(server) as client:

        # Discover available tools
        tools_result = await client.list_tools()

        available_tools = [
            tool.name
            for tool in tools_result.tools
        ]

        if "send_email" not in available_tools:

            raise RuntimeError(
                "send_email tool was not found "
                "on the MCP Email Server."
            )

        # ----------------------------------------------------
        # Prepare MCP tool arguments
        # ----------------------------------------------------

        tool_arguments = {
            "recipient_email": recipient_email,
            "subject": subject,
            "message": message,
        }

        # Add attachment only when provided
        if attachment_path:

            tool_arguments[
                "attachment_path"
            ] = attachment_path

        # ----------------------------------------------------
        # Call MCP tool
        # ----------------------------------------------------

        result = await client.call_tool(
            "send_email",
            tool_arguments,
        )

        return result


# ============================================================
# TEST
# ============================================================

async def main():

    print(
        "MCP Email Agent started."
    )

    recipient = input(
        "Enter recipient email: "
    ).strip()

    if not recipient:

        print(
            "Recipient email is required."
        )

        return

    result = await send_email_via_mcp(

        recipient_email=recipient,

        subject=(
            "AI Resume Analyzer - "
            "Test Email"
        ),

        message=(
            "Hello,\n\n"
            "This is a test email from the "
            "AI Resume Analyzer email automation "
            "system.\n\n"
            "Regards,\n"
            "AI Resume Analyzer"
        ),
    )

    print(
        "\nMCP response:"
    )

    for content in result.content:

        if hasattr(
            content,
            "text",
        ):

            print(
                content.text
            )

        else:

            print(
                content
            )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    asyncio.run(main())