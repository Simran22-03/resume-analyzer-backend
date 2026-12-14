# ============================================================
# EMAIL TEMPLATES
# ============================================================


# ============================================================
# RESUME ANALYSIS COMPLETED
# ============================================================

def resume_analysis_email(
    user_name: str,
    score=None,
):
    score_text = ""

    if score is not None:
        score_text = (
            f"\nYour resume analysis score is: {score}/100.\n"
        )

    subject = "Resume Analysis Completed"

    message = f"""
Hello {user_name},

Your resume has been successfully analyzed on the AI Resume Analyzer platform.

{score_text}
The complete analysis report has been attached to this email.

You can also log in to your account to view the complete analysis, strengths, weaknesses, and improvement suggestions.

Thank you for using AI Resume Analyzer.

Best regards,
AI Resume Analyzer Team
"""

    return subject, message


# ============================================================
# RESUME BUILDER COMPLETED
# ============================================================

def resume_builder_email(
    user_name: str,
):
    subject = "Your Resume Has Been Successfully Created"

    message = f"""
Hello {user_name},

Your resume has been successfully created using the AI Resume Analyzer Resume Builder.

Your completed resume is attached to this email.

You can also log in to the platform to view, edit, and manage your resume.

Thank you for using AI Resume Analyzer.

Best regards,
AI Resume Analyzer Team
"""

    return subject, message


# ============================================================
# INTERVIEW RESULT COMPLETED
# ============================================================

def interview_result_email(
    user_name: str,
    score=None,
):
    score_text = ""

    if score is not None:
        score_text = (
            f"\nYour interview readiness score is: {score}/100.\n"
        )

    subject = "Interview Result Available"

    message = f"""
Hello {user_name},

Your interview preparation session has been completed and your results have been evaluated.

{score_text}
Your complete interview result report has been attached to this email.

You can also log in to your account to view your complete interview results, feedback, strengths, and areas for improvement.

Thank you for using AI Resume Analyzer.

Best regards,
AI Resume Analyzer Team
"""

    return subject, message