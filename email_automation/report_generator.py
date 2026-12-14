from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)


# ============================================================
# PDF REPORT GENERATOR
# ============================================================

def generate_resume_analysis_pdf(
    user_name: str,
    resume_name: str,
    job_description: str,
    ats_score: int,
    strengths: list,
    missing_skills: list,
    weaknesses: list,
    suggestions: list,
    output_path: str,
):
    """
    Generate a complete Resume Analysis Report PDF.

    This function only creates the report file.
    It does not modify the database or existing
    resume analysis functionality.
    """

    output_file = Path(output_path)

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # ========================================================
    # DOCUMENT
    # ========================================================

    document = SimpleDocTemplate(
        str(output_file),
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="Resume Analysis Report",
        author="AI Resume Analyzer",
    )

    # ========================================================
    # STYLES
    # ========================================================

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

    # ========================================================
    # STORY
    # ========================================================

    story = []

    # ========================================================
    # TITLE
    # ========================================================

    story.append(
        Paragraph(
            "Resume Analysis Report",
            title_style,
        )
    )

    story.append(
        Paragraph(
            "AI Resume Analyzer",
            subtitle_style,
        )
    )

    # ========================================================
    # CANDIDATE INFORMATION
    # ========================================================

    story.append(
        Paragraph(
            "Candidate Information",
            heading_style,
        )
    )

    candidate_data = [
        [
            Paragraph(
                "<b>Candidate</b>",
                body_style,
            ),
            Paragraph(
                str(user_name or "User"),
                body_style,
            ),
        ],
        [
            Paragraph(
                "<b>Resume</b>",
                body_style,
            ),
            Paragraph(
                str(resume_name or "Resume"),
                body_style,
            ),
        ],
    ]

    candidate_table = Table(
        candidate_data,
        colWidths=[
            45 * mm,
            125 * mm,
        ],
    )

    candidate_table.setStyle(
        TableStyle(
            [
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.5,
                    colors.grey,
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP",
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    7,
                ),
                (
                    "TOPPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
                (
                    "BOTTOMPADDING",
                    (0, 0),
                    (-1, -1),
                    5,
                ),
            ]
        )
    )

    story.append(candidate_table)

    story.append(
        Spacer(
            1,
            8,
        )
    )

    # ========================================================
    # ATS SCORE
    # ========================================================

    story.append(
        Paragraph(
            "ATS Score",
            heading_style,
        )
    )

    story.append(
        Paragraph(
            f"{ats_score}/100",
            score_style,
        )
    )

    # ========================================================
    # JOB DESCRIPTION
    # ========================================================

    story.append(
        Paragraph(
            "Job Description",
            heading_style,
        )
    )

    job_description_text = (
        job_description
        or "No job description provided."
    )

    story.append(
        Paragraph(
            str(job_description_text).replace(
                "\n",
                "<br/>",
            ),
            body_style,
        )
    )

    # ========================================================
    # HELPER FOR LIST SECTIONS
    # ========================================================

    def add_list_section(
        title,
        items,
    ):

        story.append(
            Paragraph(
                title,
                heading_style,
            )
        )

        if not items:

            story.append(
                Paragraph(
                    "No information available.",
                    body_style,
                )
            )

            return

        for item in items:

            safe_item = str(item).replace(
                "\n",
                "<br/>",
            )

            story.append(
                Paragraph(
                    f"• {safe_item}",
                    bullet_style,
                )
            )

    # ========================================================
    # STRENGTHS
    # ========================================================

    add_list_section(
        "Strengths",
        strengths,
    )

    # ========================================================
    # MISSING SKILLS
    # ========================================================

    add_list_section(
        "Missing Skills",
        missing_skills,
    )

    # ========================================================
    # WEAKNESSES
    # ========================================================

    add_list_section(
        "Weaknesses",
        weaknesses,
    )

    # ========================================================
    # SUGGESTIONS
    # ========================================================

    add_list_section(
        "Suggestions for Improvement",
        suggestions,
    )

    # ========================================================
    # FOOTER
    # ========================================================

    story.append(
        Spacer(
            1,
            15,
        )
    )

    story.append(
        Paragraph(
            "Generated by AI Resume Analyzer",
            subtitle_style,
        )
    )

    # ========================================================
    # BUILD PDF
    # ========================================================

    document.build(
        story
    )

    return str(output_file)