from pathlib import Path
from uuid import uuid4
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from docx import Document
from services.storage_service import Storage, now_iso

def export_report(title, content, export_dir, data_dir, fmt="pdf"):
    report_id = str(uuid4())
    safe_title = "".join(c for c in title if c.isalnum() or c in " -_").strip()[:60] or "Research_Report"
    if fmt == "docx":
        path = Path(export_dir) / f"{report_id}_{safe_title}.docx"
        doc = Document()
        doc.add_heading(title, 0)
        for line in content.splitlines():
            if line.strip():
                doc.add_paragraph(line)
        doc.save(path)
    else:
        path = Path(export_dir) / f"{report_id}_{safe_title}.pdf"
        styles = getSampleStyleSheet()
        story = [Paragraph(title, styles["Title"]), Spacer(1, 8*mm)]
        for line in content.splitlines():
            if line.strip():
                story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), styles["BodyText"]))
                story.append(Spacer(1, 3*mm))
        SimpleDocTemplate(str(path), pagesize=A4).build(story)
    record = {"id": report_id, "title": title, "filename": path.name, "format": fmt, "created_at": now_iso()}
    Storage.add(data_dir, "reports", record)
    return record
