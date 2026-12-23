"""Zero-dependency pure-Python PDF 1.4 generator for MediPredict assessment reports."""
import textwrap


def _pdf_escape(text: str) -> str:
    safe = str(text).encode("ascii", "replace").decode("ascii")
    return safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_prediction_pdf(record, config: dict, guidance: dict) -> bytes:
    """Build a single/multi-page printable PDF report for a PredictionRecord."""
    lines = []

    def add_line(text: str, font: str = "F1", size: int = 10, indent: int = 0):
        wrapped = textwrap.wrap(str(text), width=max(30, 86 - indent // 4)) or [""]
        for wline in wrapped:
            lines.append((font, size, 50 + indent, wline))

    add_line("MEDIPREDICT - EDUCATIONAL HEALTH RISK ASSESSMENT REPORT", font="F2", size=14)
    add_line("=" * 72, font="F1", size=9)
    add_line("", font="F1", size=8)

    disease_name = config.get("title") or record.get_disease_display()
    created_str = record.created_at.strftime("%d %B %Y at %H:%M UTC") if record.created_at else "N/A"
    patient_name = record.user.get_full_name() or record.user.username

    add_line(f"Report Reference : #MP-{record.id}", font="F2", size=10)
    add_line(f"Patient Account  : {patient_name} (@{record.user.username})", font="F1", size=10)
    add_line(f"Assessment Date  : {created_str}", font="F1", size=10)
    add_line(f"Module Evaluated : {disease_name}", font="F2", size=10)
    add_line(f"ML Model Used    : {record.model_used or 'Scikit-Learn Ensemble'}", font="F1", size=10)
    add_line("", font="F1", size=8)

    add_line("ASSESSMENT RESULT SUMMARY", font="F2", size=12)
    add_line("-" * 72, font="F1", size=9)
    add_line(f"Statistical Risk Score : {record.risk_score}%", font="F2", size=11)
    add_line(f"Assigned Risk Category : {record.risk_level} Risk", font="F2", size=11)
    add_line("", font="F1", size=8)

    if guidance:
        add_line("EDUCATIONAL GUIDANCE & NEXT STEPS", font="F2", size=12)
        add_line("-" * 72, font="F1", size=9)
        if guidance.get("summary"):
            add_line(f"Summary: {guidance['summary']}", font="F1", size=10)
        for rec in guidance.get("recommendations", []):
            add_line(f"- {rec}", font="F1", size=10, indent=10)
        if guidance.get("lifestyle"):
            add_line(f"Lifestyle Note: {guidance['lifestyle']}", font="F1", size=10)
        add_line("", font="F1", size=8)

    add_line("SUBMITTED CLINICAL & BIOMETRIC PARAMETERS", font="F2", size=12)
    add_line("-" * 72, font="F1", size=9)
    for key, value in (record.input_data or {}).items():
        label = str(key).replace("_", " ").title()
        add_line(f"{label:<36} : {value}", font="F1", size=9, indent=8)

    add_line("", font="F1", size=10)
    add_line("IMPORTANT CLINICAL DISCLAIMER", font="F2", size=10)
    add_line(
        "MediPredict is an educational health-awareness system. Statistical risk scores generated "
        "by machine learning models are NOT medical diagnoses. Always consult a licensed physician "
        "or qualified specialist for clinical diagnosis, laboratory interpretation, or treatment.",
        font="F1",
        size=8,
    )

    # Paginate into 792pt height US Letter pages
    pages_ops = []
    current_ops = ["BT"]
    y = 745
    for font, size, x, text in lines:
        step = size + 5
        if y - step < 50:
            current_ops.append("ET")
            pages_ops.append("\n".join(current_ops))
            current_ops = ["BT"]
            y = 745
        current_ops.append(f"/{font} {size} Tf 1 0 0 1 {x} {y} Tm ({_pdf_escape(text)}) Tj")
        y -= step
    current_ops.append("ET")
    pages_ops.append("\n".join(current_ops))

    # Assemble PDF objects
    # 1: Catalog, 2: Pages, 3: Font F1 (Helvetica), 4: Font F2 (Helvetica-Bold), then pairs of (Page, Content)
    objects = []
    page_ids = []
    next_id = 5
    page_entries = []
    for ops in pages_ops:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_ids.append(page_id)
        page_entries.append((page_id, content_id, ops))

    kids_str = " ".join(f"{pid} 0 R" for pid in page_ids)
    objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    objects.append((2, f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_ids)} >>".encode("ascii")))
    objects.append((3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
    objects.append((4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"))

    for page_id, content_id, ops in page_entries:
        page_dict = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")
        stream_bytes = ops.encode("ascii", "replace")
        content_dict = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        objects.append((page_id, page_dict))
        objects.append((content_id, content_dict))

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0] * (len(objects) + 1)
    for obj_id, body in objects:
        offsets[obj_id] = len(out)
        out.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        out.extend(body)
        out.extend(b"\nendobj\n")

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for obj_id in range(1, len(objects) + 1):
        out.extend(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))

    out.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(out)
