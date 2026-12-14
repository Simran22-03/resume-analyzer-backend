from pathlib import Path

from django.conf import settings
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_interview_result_pdf(
    user_name,
    interview_type,
    target_role,
    experience_level,
    total_questions,
    attempted_questions,
    readiness_score,
    questions,
    output_path,
):
    output_file = Path(output_path)
    output_file.parent.mkdir(parents=True, exist_ok=True)

    document = SimpleDocTemplate(
        str(output_file),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Interview Result Report",
        author="AI Resume Analyzer",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        alignment=TA_CENTER,
        fontSize=20,
        leading=24,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        fontSize=10,
        leading=14,
        spaceAfter=18,
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=13,
        leading=17,
        spaceBefore=12,
        spaceAfter=7,
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=10,
        leading=15,
        spaceAfter=6,
    )

    bullet_style = ParagraphStyle(
        "Bullet",
        parent=styles["BodyText"],
        fontSize=10,
        leading=14,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=5,
    )

    score_style = ParagraphStyle(
        "Score",
        parent=styles["Heading1"],
        alignment=TA_CENTER,
        fontSize=24,
        leading=30,
        spaceBefore=5,
        spaceAfter=5,
    )

    story = []

    story.append(
        Paragraph(
            "Interview Result Report",
            title_style,
        )
    )

    story.append(
        Paragraph(
            "AI Resume Analyzer",
            subtitle_style,
        )
    )

    # Candidate Information
    story.append(
        Paragraph(
            "Candidate Information",
            heading_style,
        )
    )

    candidate_data = [
        [
            Paragraph("<b>Candidate</b>", body_style),
            Paragraph(str(user_name or "User"), body_style),
        ],
        [
            Paragraph("<b>Interview Type</b>", body_style),
            Paragraph(str(interview_type or "N/A"), body_style),
        ],
        [
            Paragraph("<b>Target Role</b>", body_style),
            Paragraph(str(target_role or "N/A"), body_style),
        ],
        [
            Paragraph("<b>Experience Level</b>", body_style),
            Paragraph(str(experience_level or "N/A"), body_style),
        ],
        [
            Paragraph("<b>Total Questions</b>", body_style),
            Paragraph(str(total_questions or 0), body_style),
        ],
        [
            Paragraph("<b>Attempted Questions</b>", body_style),
            Paragraph(str(attempted_questions or 0), body_style),
        ],
    ]

    candidate_table = Table(
        candidate_data,
        colWidths=[45 * mm, 125 * mm],
    )

    candidate_table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )

    story.append(candidate_table)
    story.append(Spacer(1, 8))

    # Readiness Score
    story.append(
        Paragraph(
            "Interview Readiness Score",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            f"{readiness_score or 0}/100",
            score_style,
        )
    )

    # Questions and Results
    story.append(
        Paragraph(
            "Interview Questions & Evaluation",
            heading_style,
        )
    )

    if not questions:
        story.append(
            Paragraph(
                "No interview questions were available.",
                body_style,
            )
        )
    else:
        for question in questions:
            question_number = question.get(
                "question_number",
                "",
            )

            question_text = question.get(
                "question_text",
                "",
            )

            answer = question.get(
                "answer",
                "",
            )

            score = question.get(
                "score",
                0,
            )

            feedback = question.get(
                "feedback",
                "",
            )

            strengths = question.get(
                "strengths",
                [],
            )

            improvements = question.get(
                "improvements",
                [],
            )

            story.append(
                Paragraph(
                    f"Question {question_number}",
                    heading_style,
                )
            )

            story.append(
                Paragraph(
                    f"<b>Question:</b> {question_text or 'N/A'}",
                    body_style,
                )
            )

            story.append(
                Paragraph(
                    f"<b>Candidate Answer:</b> "
                    f"{answer or 'Not attempted'}",
                    body_style,
                )
            )

            story.append(
                Paragraph(
                    f"<b>Score:</b> {score or 0}/100",
                    body_style,
                )
            )

            if feedback:
                story.append(
                    Paragraph(
                        f"<b>Feedback:</b> {feedback}",
                        body_style,
                    )
                )

            if strengths:
                story.append(
                    Paragraph(
                        "<b>Strengths:</b>",
                        body_style,
                    )
                )

                for item in strengths:
                    story.append(
                        Paragraph(
                            f"• {item}",
                            bullet_style,
                        )
                    )

            if improvements:
                story.append(
                    Paragraph(
                        "<b>Areas for Improvement:</b>",
                        body_style,
                    )
                )

                for item in improvements:
                    story.append(
                        Paragraph(
                            f"• {item}",
                            bullet_style,
                        )
                    )

            story.append(Spacer(1, 8))

    story.append(Spacer(1, 15))

    story.append(
        Paragraph(
            "Generated by AI Resume Analyzer",
            subtitle_style,
        )
    )

    document.build(story)

    return str(output_file)