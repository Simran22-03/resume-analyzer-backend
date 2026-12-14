
import json
import re

from django.conf import settings

from .prompts import QUESTION_GENERATION_PROMPT


def generate_interview_questions(interview, count=10):
    api_key = getattr(settings, "GROQ_API_KEY", None)

    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY is not configured on the backend."
        )

    try:
        from langchain_groq import ChatGroq
    except ImportError as exc:
        raise RuntimeError(
            "Install langchain-groq using: pip install langchain-groq"
        ) from exc

    try:
        application = interview.application
        candidate = application.applicant
        job = application.job

        candidate_name = (
            f"{candidate.first_name} {candidate.last_name}".strip()
        )

        requirements = getattr(job, "requirements", "") or ""

        candidate_context = (
            f"Candidate: {candidate_name}; "
            f"Application stage: {application.stage}; "
            f"Job requirements: {str(requirements)[:1500]}"
        )

        count = max(1, min(int(count), 30))

        prompt = QUESTION_GENERATION_PROMPT.format(
            count=count,
            job_title=job.title,
            department=getattr(job, "department", "General"),
            interview_type=interview.get_interview_type_display(),
            candidate_context=candidate_context,
        )

        llm = ChatGroq(
            model="openai/gpt-oss-120b",
            temperature=0.4,
            api_key=api_key,
        )

        response = llm.invoke(prompt)

        content = response.content

        if isinstance(content, list):
            content = "".join(
                part.get("text", "")
                if isinstance(part, dict)
                else str(part)
                for part in content
            )

        content = str(content).strip()

        # Remove Markdown code fences if the model returns them.
        content = re.sub(
            r"^```(?:json)?\s*|\s*```$",
            "",
            content,
            flags=re.IGNORECASE,
        ).strip()

        # Extract the JSON object.
        match = re.search(r"\{[\s\S]*\}", content)

        if not match:
            raise ValueError(
                "AI response did not contain valid JSON."
            )

        data = json.loads(match.group(0))

        questions_data = data.get("questions", [])

        if not isinstance(questions_data, list):
            raise ValueError(
                "AI returned an invalid questions format."
            )

        questions = []

        for item in questions_data:
            if not isinstance(item, dict):
                continue

            question_text = str(
                item.get("question", "")
            ).strip()

            if not question_text:
                continue

            questions.append({
                "category": str(
                    item.get("category", "General")
                )[:100],
                "question_text": question_text,
            })

        if not questions:
            raise ValueError(
                "AI did not return any valid interview questions."
            )

        return questions[:count]

    except Exception as exc:
        raise RuntimeError(
            f"Interview question generation failed: {exc}"
        ) from exc


def send_interview_email(interview, reminder=False):
    from email_automation.services import send_automated_email

    candidate = interview.application.applicant

    name = (
        f"{candidate.first_name} {candidate.last_name}".strip()
        or candidate.email
    )

    when = interview.scheduled_at.strftime(
        "%A, %d %B %Y at %I:%M %p %Z"
    )

    subject = (
        ("Reminder: " if reminder else "Interview invitation: ")
        + f"{interview.application.job.title} - "
        + interview.round_title
    )

    if interview.mode == "online":
        venue = f"Meeting link: {interview.meeting_url}"
    else:
        venue = f"Interview location: {interview.location}"

    body = f"""
Hello {name},

This is {"a reminder for" if reminder else "your invitation to"} your
{interview.get_interview_type_display()} interview.

Position: {interview.application.job.title}
Round: {interview.round_title}
Date and time: {when}
Duration: {interview.duration_minutes} minutes
Interviewer: {interview.interviewer_name}

{venue}

{interview.instructions}

Regards,
HR Team
"""

    return send_automated_email(
        candidate.email,
        subject,
        body,
    )
