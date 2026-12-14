import json
from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.http import HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .permissions import IsHR
from .services import (
    PERIOD_DAYS,
    build_report_data,
)


class HRReportsBaseView(APIView):
    permission_classes = [IsAuthenticated, IsHR]

    def get_period(self, request):
        period = request.query_params.get(
            "period",
            "30 days",
        )

        if period not in PERIOD_DAYS:
            return "30 days"

        return period


class ReportsAnalyticsView(HRReportsBaseView):

    def get(self, request):
        period = self.get_period(request)

        data = build_report_data(
            user=request.user,
            period=period,
        )

        return Response(data)


class ReportsInsightsView(HRReportsBaseView):

    def get(self, request):
        period = self.get_period(request)

        data = build_report_data(
            user=request.user,
            period=period,
        )

        api_key = getattr(
            settings,
            "GROQ_API_KEY",
            None,
        )

        if not api_key:
            return Response(
                {
                    "detail": (
                        "GROQ_API_KEY is not configured "
                        "in the backend environment."
                    )
                },
                status=503,
            )

        try:
            from langchain_groq import ChatGroq

            llm = ChatGroq(
                model="openai/gpt-oss-120b",
                temperature=0.3,
                api_key=api_key,
            )

            prompt = f"""
You are an expert recruitment analytics assistant.

Analyze the following recruitment data for the selected period.

DATA:
{json.dumps(data, indent=2)}

Provide a concise report with:

1. Overall recruitment performance.
2. Important application and hiring trends.
3. ATS screening observations.
4. Recruitment funnel observations.
5. Job-wise performance observations.
6. Interview performance observations.
7. Three practical recommendations for the HR team.

Rules:
- Use only the supplied data.
- Do not invent numbers or statistics.
- If a section has no data, clearly mention that.
- Do not assume that a low number is automatically negative.
- Keep the response professional and easy to understand.
- Use headings and bullet points.
"""

            result = llm.invoke(prompt)

            content = result.content

            if isinstance(content, list):
                content = "".join(
                    item.get("text", "")
                    if isinstance(item, dict)
                    else str(item)
                    for item in content
                )

            return Response({
                "period": period,
                "insights": str(content).strip(),
            })

        except ImportError:
            return Response(
                {
                    "detail": (
                        "langchain-groq is not installed. "
                        "Run: pip install langchain-groq"
                    )
                },
                status=503,
            )

        except Exception as exc:
            return Response(
                {
                    "detail": (
                        "Unable to generate recruitment insights: "
                        f"{str(exc)}"
                    )
                },
                status=503,
            )


class ReportsPDFExportView(HRReportsBaseView):

    def get(self, request):
        period = self.get_period(request)

        data = build_report_data(
            user=request.user,
            period=period,
        )

        try:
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
            )

            buffer = BytesIO()

            document = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=16 * mm,
                leftMargin=16 * mm,
                topMargin=16 * mm,
                bottomMargin=16 * mm,
                title="Recruitment Analytics Report",
            )

            styles = getSampleStyleSheet()

            title_style = ParagraphStyle(
                "ReportTitle",
                parent=styles["Title"],
                alignment=TA_CENTER,
                fontSize=18,
                spaceAfter=8,
            )

            section_style = ParagraphStyle(
                "SectionTitle",
                parent=styles["Heading2"],
                fontSize=12,
                spaceBefore=12,
                spaceAfter=7,
            )

            body_style = styles["BodyText"]

            story = [
                Paragraph(
                    "Recruitment Analytics Report",
                    title_style,
                ),
                Paragraph(
                    f"Reporting period: {escape(period)}",
                    body_style,
                ),
                Spacer(1, 12),
            ]

            # Overview
            story.append(
                Paragraph(
                    "Recruitment Overview",
                    section_style,
                )
            )

            kpis = data["kpis"]

            overview_rows = [
                ["Metric", "Value"],
                ["Total Applications", str(kpis["total_applications"])],
                ["Resumes Screened", str(kpis["resumes_screened"])],
                ["Shortlisted", str(kpis["shortlisted"])],
                ["Selected Candidates", str(kpis["selected_candidates"])],
            ]

            story.append(
                Table(
                    overview_rows,
                    colWidths=[100 * mm, 60 * mm],
                    style=TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF0F7")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 7),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]),
                )
            )

            # Funnel
            story.append(
                Paragraph(
                    "Recruitment Funnel",
                    section_style,
                )
            )

            funnel_rows = [
                ["Stage", "Candidates"],
            ]

            for item in data["recruitment_funnel"]:
                funnel_rows.append([
                    item["label"],
                    str(item["count"]),
                ])

            story.append(
                Table(
                    funnel_rows,
                    colWidths=[100 * mm, 60 * mm],
                    style=TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF0F7")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 7),
                    ]),
                )
            )

            # ATS
            story.append(
                Paragraph(
                    "ATS Score Distribution",
                    section_style,
                )
            )

            ats_rows = [
                ["ATS Score Range", "Candidates"],
            ]

            for item in data["ats_distribution"]:
                ats_rows.append([
                    item["range"],
                    str(item["count"]),
                ])

            story.append(
                Table(
                    ats_rows,
                    colWidths=[100 * mm, 60 * mm],
                    style=TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF0F7")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 7),
                    ]),
                )
            )

            # Job performance
            story.append(
                Paragraph(
                    "Job-wise Recruitment Performance",
                    section_style,
                )
            )

            job_rows = [[
                "Job",
                "Applications",
                "Shortlisted",
                "Selected",
            ]]

            for job in data["job_performance"]:
                job_rows.append([
                    Paragraph(
                        escape(job["job_title"]),
                        body_style,
                    ),
                    str(job["total_applications"]),
                    str(job["shortlisted"]),
                    str(job["selected"]),
                ])

            if len(job_rows) == 1:
                job_rows.append([
                    "No data",
                    "0",
                    "0",
                    "0",
                ])

            story.append(
                Table(
                    job_rows,
                    colWidths=[
                        75 * mm,
                        30 * mm,
                        30 * mm,
                        30 * mm,
                    ],
                    repeatRows=1,
                    style=TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF0F7")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 6),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]),
                )
            )

            # Interviews
            story.append(
                Paragraph(
                    "HR Interview Statistics",
                    section_style,
                )
            )

            interview_stats = data["interview_statistics"]

            interview_rows = [
                ["Metric", "Value"],
                ["Total Interviews", str(interview_stats["total"])],
                ["Scheduled", str(interview_stats["scheduled"])],
                ["Completed", str(interview_stats["completed"])],
                ["Cancelled", str(interview_stats["cancelled"])],
                ["No Show", str(interview_stats["no_show"])],
                [
                    "Average Interview Score",
                    (
                        str(interview_stats["average_score"])
                        if interview_stats["average_score"] is not None
                        else "N/A"
                    ),
                ],
            ]

            story.append(
                Table(
                    interview_rows,
                    colWidths=[100 * mm, 60 * mm],
                    style=TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EAF0F7")),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("PADDING", (0, 0), (-1, -1), 7),
                    ]),
                )
            )

            document.build(story)

            pdf = buffer.getvalue()
            buffer.close()

            response = HttpResponse(
                pdf,
                content_type="application/pdf",
            )

            response["Content-Disposition"] = (
                'attachment; filename="recruitment_report.pdf"'
            )

            return response

        except ImportError:
            return Response(
                {
                    "detail": (
                        "ReportLab is not installed. "
                        "Run: pip install reportlab"
                    )
                },
                status=503,
            )


class ReportsExcelExportView(HRReportsBaseView):

    def get(self, request):
        period = self.get_period(request)

        data = build_report_data(
            user=request.user,
            period=period,
        )

        try:
            from openpyxl import Workbook
            from openpyxl.styles import (
                Font,
                PatternFill,
                Alignment,
            )
            from openpyxl.utils import get_column_letter

            workbook = Workbook()

            # -------------------------------------------------
            # OVERVIEW SHEET
            # -------------------------------------------------

            overview = workbook.active
            overview.title = "Overview"

            overview.append([
                "Recruitment Analytics Report"
            ])

            overview.append([
                "Reporting Period",
                period,
            ])

            overview.append([])
            overview.append([
                "Metric",
                "Value",
            ])

            kpis = data["kpis"]

            overview.append([
                "Total Applications",
                kpis["total_applications"],
            ])

            overview.append([
                "Resumes Screened",
                kpis["resumes_screened"],
            ])

            overview.append([
                "Shortlisted",
                kpis["shortlisted"],
            ])

            overview.append([
                "Selected Candidates",
                kpis["selected_candidates"],
            ])

            # -------------------------------------------------
            # APPLICATION TRENDS
            # -------------------------------------------------

            trends = workbook.create_sheet(
                "Application Trends"
            )

            trends.append([
                "Date",
                "Applications",
            ])

            for item in data["application_trends"]:
                trends.append([
                    item["date"],
                    item["applications"],
                ])

            # -------------------------------------------------
            # ATS DISTRIBUTION
            # -------------------------------------------------

            ats = workbook.create_sheet(
                "ATS Distribution"
            )

            ats.append([
                "ATS Score Range",
                "Candidates",
            ])

            for item in data["ats_distribution"]:
                ats.append([
                    item["range"],
                    item["count"],
                ])

            # -------------------------------------------------
            # RECRUITMENT FUNNEL
            # -------------------------------------------------

            funnel = workbook.create_sheet(
                "Recruitment Funnel"
            )

            funnel.append([
                "Stage",
                "Candidates",
            ])

            for item in data["recruitment_funnel"]:
                funnel.append([
                    item["label"],
                    item["count"],
                ])

            # -------------------------------------------------
            # JOB PERFORMANCE
            # -------------------------------------------------

            jobs = workbook.create_sheet(
                "Job Performance"
            )

            jobs.append([
                "Job",
                "Department",
                "Applications",
                "Shortlisted",
                "Selected",
                "Rejected",
            ])

            for item in data["job_performance"]:
                jobs.append([
                    item["job_title"],
                    item["department"],
                    item["total_applications"],
                    item["shortlisted"],
                    item["selected"],
                    item["rejected"],
                ])

            # -------------------------------------------------
            # INTERVIEW STATISTICS
            # -------------------------------------------------

            interviews = workbook.create_sheet(
                "Interviews"
            )

            interviews.append([
                "Metric",
                "Value",
            ])

            for key, value in data["interview_statistics"].items():
                interviews.append([
                    key.replace("_", " ").title(),
                    value if value is not None else "N/A",
                ])

            # -------------------------------------------------
            # FORMATTING
            # -------------------------------------------------

            header_fill = PatternFill(
                fill_type="solid",
                fgColor="EAF0F7",
            )

            for sheet in workbook.worksheets:
                sheet.freeze_panes = "A2"

                for cell in sheet[1]:
                    cell.font = Font(
                        bold=True,
                        color="284365",
                    )

                    cell.fill = header_fill

                    cell.alignment = Alignment(
                        vertical="center",
                    )

                for column_cells in sheet.columns:
                    max_length = 0

                    column_letter = get_column_letter(
                        column_cells[0].column
                    )

                    for cell in column_cells:
                        if cell.value is not None:
                            max_length = max(
                                max_length,
                                len(str(cell.value)),
                            )

                    sheet.column_dimensions[
                        column_letter
                    ].width = min(
                        max(max_length + 3, 14),
                        45,
                    )

            buffer = BytesIO()
            workbook.save(buffer)
            buffer.seek(0)

            response = HttpResponse(
                buffer.getvalue(),
                content_type=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
            )

            response["Content-Disposition"] = (
                'attachment; filename="recruitment_report.xlsx"'
            )

            return response

        except ImportError:
            return Response(
                {
                    "detail": (
                        "openpyxl is not installed. "
                        "Run: pip install openpyxl"
                    )
                },
                status=503,
            )