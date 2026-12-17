import io
from datetime import datetime
from typing import Dict, Any, List
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

class NumberedCanvas(canvas.Canvas):
    """Custom canvas to compute total page count and add professional running headers & footers."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748B"))
        
        # Header (pages > 1)
        if self._pageNumber > 1:
            self.drawString(54, 750, "ICT AI Meeting Assistant — Official Meeting Summary")
            self.setStrokeColor(colors.HexColor("#CBD5E1"))
            self.setLineWidth(0.5)
            self.line(54, 744, 558, 744)

        # Footer
        footer_text = f"Confidential — Infiniti Code Tech | Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, footer_text)
        self.drawString(54, 36, f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
        self.setStrokeColor(colors.HexColor("#CBD5E1"))
        self.setLineWidth(0.5)
        self.line(54, 48, 558, 48)
        
        self.restoreState()

class PDFExportService:
    @staticmethod
    def generate_meeting_report(meeting: Dict[str, Any], summary: Dict[str, Any]) -> bytes:
        """Generates a professional corporate PDF meeting report."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=54,
            rightMargin=54,
            topMargin=54,
            bottomMargin=54
        )

        styles = getSampleStyleSheet()
        
        # Custom palette
        brand_primary = colors.HexColor("#1E3A8A")  # ICT Deep Blue
        brand_secondary = colors.HexColor("#0284C7")
        text_dark = colors.HexColor("#0F172A")
        text_muted = colors.HexColor("#475569")
        border_color = colors.HexColor("#E2E8F0")
        bg_subtle = colors.HexColor("#F8FAFC")
        status_approved = colors.HexColor("#059669")

        # Custom typography styles
        title_style = ParagraphStyle(
            "DocTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=brand_primary,
            spaceAfter=6
        )

        subtitle_style = ParagraphStyle(
            "DocSubtitle",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=text_muted,
            spaceAfter=14
        )

        h2_style = ParagraphStyle(
            "SectionH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=brand_primary,
            spaceBefore=14,
            spaceAfter=6
        )

        body_style = ParagraphStyle(
            "Body",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            leading=14,
            textColor=text_dark
        )

        quote_style = ParagraphStyle(
            "Quote",
            parent=styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#334155")
        )

        story = []

        # Header Badge & Title
        story.append(Paragraph("<b>INFINITI CODE TECH</b> &bull; AI MEETING PLATFORM", subtitle_style))
        story.append(Paragraph(meeting.get("title", "Meeting Report"), title_style))
        
        status_text = summary.get("status", "Approved").upper()
        version_num = summary.get("version_number", 1)
        approved_at_str = summary.get("approved_at", "")
        if isinstance(approved_at_str, datetime):
            approved_at_str = approved_at_str.strftime("%b %d, %Y %H:%M")
        elif not approved_at_str:
            approved_at_str = datetime.utcnow().strftime("%b %d, %Y")

        meta_info = (
            f"<b>Date:</b> {meeting.get('scheduled_date', 'N/A')} &nbsp;|&nbsp; "
            f"<b>Time:</b> {meeting.get('scheduled_time', 'N/A')} &nbsp;|&nbsp; "
            f"<b>Status:</b> <font color='#059669'><b>{status_text} (v{version_num})</b></font> &nbsp;|&nbsp; "
            f"<b>Approved Date:</b> {approved_at_str}"
        )
        story.append(Paragraph(meta_info, subtitle_style))
        story.append(HRFlowable(width="100%", thickness=1.5, color=brand_primary, spaceBefore=4, spaceAfter=14))

        # Participants & Metadata Box
        participants = meeting.get("participants", [])
        part_names = ", ".join([p.get("name", "") for p in participants if p.get("name")]) or "None listed"
        agenda_text = meeting.get("agenda") or "General sync and action items review."
        
        info_data = [
            [Paragraph("<b>Meeting Agenda:</b>", body_style), Paragraph(agenda_text, body_style)],
            [Paragraph("<b>Participants:</b>", body_style), Paragraph(part_names, body_style)],
            [Paragraph("<b>Location:</b>", body_style), Paragraph(meeting.get("location", "Virtual"), body_style)]
        ]
        info_table = Table(info_data, colWidths=[110, 394])
        info_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), bg_subtle),
            ('BOX', (0,0), (-1,-1), 1, border_color),
            ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
            ('TOPPADDING', (0,0), (-1,-1), 6),
            ('BOTTOMPADDING', (0,0), (-1,-1), 6),
            ('LEFTPADDING', (0,0), (-1,-1), 8),
            ('RIGHTPADDING', (0,0), (-1,-1), 8),
        ]))
        story.append(info_table)
        story.append(Spacer(1, 14))

        # 1. Meeting Overview
        story.append(Paragraph("1. Executive Overview", h2_style))
        overview_text = summary.get("overview") or "No overview recorded."
        story.append(Paragraph(overview_text, body_style))
        story.append(Spacer(1, 10))

        # 2. Key Discussion Points
        discussion_points = summary.get("discussion_points", [])
        if discussion_points:
            story.append(Paragraph("2. Key Discussion Points", h2_style))
            for i, dp in enumerate(discussion_points, 1):
                topic = dp.get("topic", f"Point {i}")
                details = dp.get("details", "")
                spk = dp.get("speaker")
                spk_str = f" <i>(Speaker: {spk})</i>" if spk else ""
                story.append(Paragraph(f"&bull; <b>{topic}</b>{spk_str}: {details}", body_style))
                story.append(Spacer(1, 3))
            story.append(Spacer(1, 8))

        # 3. Decisions Made
        decisions = summary.get("decisions", [])
        if decisions:
            story.append(Paragraph("3. Confirmed Decisions", h2_style))
            dec_rows = [
                [
                    Paragraph("<b>#</b>", body_style),
                    Paragraph("<b>Decision</b>", body_style),
                    Paragraph("<b>Agreed By</b>", body_style),
                    Paragraph("<b>Transcript Reference</b>", body_style)
                ]
            ]
            for idx, d in enumerate(decisions, 1):
                made_by = d.get("made_by") or "Consensus"
                evidence = d.get("transcript_evidence") or "Direct consensus"
                time_str = f" [{d.get('timestamp_str')}]" if d.get('timestamp_str') else ""
                dec_rows.append([
                    Paragraph(str(idx), body_style),
                    Paragraph(d.get("decision_text", ""), body_style),
                    Paragraph(made_by, body_style),
                    Paragraph(f'"{evidence}"{time_str}', quote_style)
                ])
            dec_table = Table(dec_rows, colWidths=[24, 180, 100, 200])
            dec_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#EFF6FF")),
                ('BOX', (0,0), (-1,-1), 1, border_color),
                ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ]))
            story.append(dec_table)
            story.append(Spacer(1, 10))

        # 4. Action Items (Approved)
        action_items = summary.get("action_items", [])
        story.append(Paragraph("4. Action Items & Assignments", h2_style))
        if action_items:
            act_rows = [
                [
                    Paragraph("<b>Task</b>", body_style),
                    Paragraph("<b>Assignee</b>", body_style),
                    Paragraph("<b>Due Date</b>", body_style),
                    Paragraph("<b>Priority</b>", body_style),
                    Paragraph("<b>Evidence & Timestamp</b>", body_style)
                ]
            ]
            for a in action_items:
                assignee = a.get("assigned_to_name") or "Unassigned"
                due = str(a.get("due_date")) if a.get("due_date") else "No deadline"
                priority = a.get("priority", "medium").upper()
                evidence = a.get("source_evidence") or ""
                time_str = f" ({a.get('timestamp_str')})" if a.get('timestamp_str') else ""
                
                act_rows.append([
                    Paragraph(a.get("task", ""), body_style),
                    Paragraph(assignee, body_style),
                    Paragraph(due, body_style),
                    Paragraph(priority, body_style),
                    Paragraph(f'"{evidence}"{time_str}', quote_style)
                ])
            act_table = Table(act_rows, colWidths=[160, 80, 74, 50, 140])
            act_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#F0FDF4")),
                ('BOX', (0,0), (-1,-1), 1, border_color),
                ('INNERGRID', (0,0), (-1,-1), 0.5, border_color),
                ('TOPPADDING', (0,0), (-1,-1), 5),
                ('BOTTOMPADDING', (0,0), (-1,-1), 5),
                ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ]))
            story.append(act_table)
        else:
            story.append(Paragraph("No action items assigned.", body_style))
        story.append(Spacer(1, 10))

        # 5. Unresolved Questions & Risks
        unresolved = summary.get("unresolved_questions", [])
        risks = summary.get("risks", [])

        if unresolved or risks:
            story.append(Paragraph("5. Unresolved Inquiries & Project Risks", h2_style))
            if unresolved:
                story.append(Paragraph("<b>Open Questions:</b>", body_style))
                for q in unresolved:
                    q_text = q.get("question", "")
                    raised_by = f" (Raised by: {q.get('raised_by')})" if q.get("raised_by") else ""
                    story.append(Paragraph(f"&bull; {q_text}{raised_by}", body_style))
                story.append(Spacer(1, 6))

            if risks:
                story.append(Paragraph("<b>Identified Risks & Dependencies:</b>", body_style))
                for r in risks:
                    risk_text = r.get("risk", "")
                    sev = r.get("severity", "medium").upper()
                    mit = f" &mdash; <i>Mitigation: {r.get('mitigation')}</i>" if r.get("mitigation") else ""
                    story.append(Paragraph(f"&bull; <b>[{sev}]</b> {risk_text}{mit}", body_style))
                story.append(Spacer(1, 6))

        doc.build(story, canvasmaker=NumberedCanvas)
        return buffer.getvalue()
