import io
from datetime import datetime
from typing import Dict, Any, List
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, fill_hex):
    """Sets background color of a Word table cell."""
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill_hex)
    tcPr.append(shd)

class DocxExportService:
    @staticmethod
    def generate_meeting_report(meeting: Dict[str, Any], summary: Dict[str, Any]) -> bytes:
        """Generates a professional corporate Microsoft Word (.docx) report."""
        doc = docx.Document()

        # Adjust margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(0.8)
            section.bottom_margin = Inches(0.8)
            section.left_margin = Inches(0.8)
            section.right_margin = Inches(0.8)

        # Title
        p_brand = doc.add_paragraph("INFINITI CODE TECH • AI MEETING PLATFORM")
        p_brand.runs[0].font.size = Pt(9)
        p_brand.runs[0].font.color.rgb = RGBColor(100, 116, 139)
        p_brand.runs[0].font.bold = True

        p_title = doc.add_paragraph(meeting.get("title", "Meeting Report"))
        p_title.runs[0].font.size = Pt(20)
        p_title.runs[0].font.bold = True
        p_title.runs[0].font.color.rgb = RGBColor(30, 58, 138)

        # Meta summary line
        status_text = summary.get("status", "Approved").upper()
        version_num = summary.get("version_number", 1)
        p_meta = doc.add_paragraph(
            f"Date: {meeting.get('scheduled_date', 'N/A')} | "
            f"Time: {meeting.get('scheduled_time', 'N/A')} | "
            f"Status: {status_text} (v{version_num}) | "
            f"Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
        )
        p_meta.runs[0].font.size = Pt(9.5)
        p_meta.runs[0].font.color.rgb = RGBColor(71, 85, 105)

        doc.add_paragraph().paragraph_format.space_after = Pt(12)

        # Metadata Table
        meta_table = doc.add_table(rows=3, cols=2)
        meta_table.alignment = WD_TABLE_ALIGNMENT.CENTER
        meta_table.autofit = False

        participants = meeting.get("participants", [])
        part_names = ", ".join([p.get("name", "") for p in participants if p.get("name")]) or "None listed"

        meta_rows_data = [
            ("Agenda", meeting.get("agenda") or "General sync"),
            ("Participants", part_names),
            ("Location", meeting.get("location", "Virtual"))
        ]

        for i, (k, v) in enumerate(meta_rows_data):
            cell_lbl = meta_table.cell(i, 0)
            cell_val = meta_table.cell(i, 1)
            cell_lbl.text = k
            cell_val.text = v
            cell_lbl.paragraphs[0].runs[0].font.bold = True
            cell_lbl.paragraphs[0].runs[0].font.size = Pt(9.5)
            cell_val.paragraphs[0].runs[0].font.size = Pt(9.5)
            set_cell_background(cell_lbl, "F1F5F9")
            set_cell_background(cell_val, "F8FAFC")

        doc.add_paragraph().paragraph_format.space_after = Pt(14)

        # 1. Executive Overview
        h1 = doc.add_heading("1. Executive Overview", level=1)
        h1.runs[0].font.color.rgb = RGBColor(30, 58, 138)
        p_over = doc.add_paragraph(summary.get("overview") or "No overview recorded.")
        p_over.runs[0].font.size = Pt(10)

        # 2. Discussion Points
        discussion_points = summary.get("discussion_points", [])
        if discussion_points:
            h2 = doc.add_heading("2. Key Discussion Points", level=1)
            h2.runs[0].font.color.rgb = RGBColor(30, 58, 138)
            for dp in discussion_points:
                topic = dp.get("topic", "Topic")
                details = dp.get("details", "")
                spk = f" ({dp.get('speaker')})" if dp.get("speaker") else ""
                p_item = doc.add_paragraph(style='List Bullet')
                r_title = p_item.add_run(f"{topic}{spk}: ")
                r_title.bold = True
                p_item.add_run(details)

        # 3. Decisions Made
        decisions = summary.get("decisions", [])
        if decisions:
            h3 = doc.add_heading("3. Confirmed Decisions", level=1)
            h3.runs[0].font.color.rgb = RGBColor(30, 58, 138)
            dec_table = doc.add_table(rows=1, cols=4)
            dec_table.alignment = WD_TABLE_ALIGNMENT.CENTER
            hdr_cells = dec_table.rows[0].cells
            headers = ["#", "Decision", "Agreed By", "Transcript Evidence"]
            for idx, h in enumerate(headers):
                hdr_cells[idx].text = h
                hdr_cells[idx].paragraphs[0].runs[0].font.bold = True
                set_cell_background(hdr_cells[idx], "EFF6FF")

            for i, d in enumerate(decisions, 1):
                row_cells = dec_table.add_row().cells
                row_cells[0].text = str(i)
                row_cells[1].text = d.get("decision_text", "")
                row_cells[2].text = d.get("made_by") or "Consensus"
                ev = d.get("transcript_evidence") or ""
                t_str = f" [{d.get('timestamp_str')}]" if d.get('timestamp_str') else ""
                row_cells[3].text = f'"{ev}"{t_str}'
                row_cells[3].paragraphs[0].runs[0].font.italic = True

        # 4. Action Items
        action_items = summary.get("action_items", [])
        h4 = doc.add_heading("4. Action Items & Assignments", level=1)
        h4.runs[0].font.color.rgb = RGBColor(30, 58, 138)
        if action_items:
            act_table = doc.add_table(rows=1, cols=5)
            act_table.alignment = WD_TABLE_ALIGNMENT.CENTER
            act_hdrs = act_table.rows[0].cells
            for idx, h in enumerate(["Task", "Assignee", "Due Date", "Priority", "Transcript Evidence"]):
                act_hdrs[idx].text = h
                act_hdrs[idx].paragraphs[0].runs[0].font.bold = True
                set_cell_background(act_hdrs[idx], "F0FDF4")

            for a in action_items:
                row_cells = act_table.add_row().cells
                row_cells[0].text = a.get("task", "")
                row_cells[1].text = a.get("assigned_to_name") or "Unassigned"
                row_cells[2].text = str(a.get("due_date")) if a.get("due_date") else "No deadline"
                row_cells[3].text = a.get("priority", "medium").upper()
                ev = a.get("source_evidence") or ""
                t_str = f" [{a.get('timestamp_str')}]" if a.get('timestamp_str') else ""
                row_cells[4].text = f'"{ev}"{t_str}'
                row_cells[4].paragraphs[0].runs[0].font.italic = True

        # 5. Questions & Risks
        unresolved = summary.get("unresolved_questions", [])
        risks = summary.get("risks", [])
        if unresolved or risks:
            h5 = doc.add_heading("5. Unresolved Questions & Risks", level=1)
            h5.runs[0].font.color.rgb = RGBColor(30, 58, 138)
            if unresolved:
                p_q = doc.add_paragraph("Open Questions:")
                p_q.runs[0].font.bold = True
                for q in unresolved:
                    p = doc.add_paragraph(style='List Bullet')
                    p.add_run(q.get("question", ""))
                    if q.get("raised_by"):
                        p.add_run(f" (Raised by: {q.get('raised_by')})").italic = True

            if risks:
                p_r = doc.add_paragraph("Project Risks:")
                p_r.runs[0].font.bold = True
                for r in risks:
                    p = doc.add_paragraph(style='List Bullet')
                    p.add_run(f"[{r.get('severity', 'medium').upper()}] ").bold = True
                    p.add_run(r.get("risk", ""))

        buffer = io.BytesIO()
        doc.save(buffer)
        return buffer.getvalue()
