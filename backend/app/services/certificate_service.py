import io
import os
import tempfile
import uuid
import qrcode
from datetime import datetime, timezone
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

from app.models.certificate import Certificate

if os.environ.get("VERCEL"):
    CERT_DIR = os.path.join(tempfile.gettempdir(), "bloodlife_certificates")
else:
    CERT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "generated_certificates"))


def generate_unique_certificate_number() -> str:
    """Generate a unique certificate identifier format: BL-CERT-YYYYMMDD-XXXX."""
    date_str = datetime.now(timezone.utc).strftime("%Y%m%d")
    unique_suffix = uuid.uuid4().hex[:6].upper()
    return f"BL-CERT-{date_str}-{unique_suffix}"


def generate_verification_code() -> str:
    """Generate a secure alphanumeric verification code for the public verification link."""
    return uuid.uuid4().hex


def generate_certificate_pdf(certificate: Certificate, verification_url: str) -> bytes:
    """
    Generate an elegant, professional A4 landscape PDF recognition e-certificate.
    Includes decorative borders, BloodLife branding, gratitude text, details, and verification QR code.
    """
    pdf_buffer = io.BytesIO()

    # Landscape A4 dimensions: 841.89 x 595.27 points (width x height)
    page_width, page_height = landscape(A4)
    c = canvas.Canvas(pdf_buffer, pagesize=landscape(A4))

    # 1. Background tint
    c.setFillColor(colors.HexColor("#FAF8F5"))
    c.rect(0, 0, page_width, page_height, fill=1, stroke=0)

    # 2. Outer and Inner Decorative Borders (Crimson and Warm Gold)
    margin = 24
    inner_margin = 30

    # Outer Crimson border
    c.setStrokeColor(colors.HexColor("#DC2626"))
    c.setLineWidth(3)
    c.rect(margin, margin, page_width - 2 * margin, page_height - 2 * margin)

    # Inner Gold border
    c.setStrokeColor(colors.HexColor("#D97706"))
    c.setLineWidth(1)
    c.rect(inner_margin, inner_margin, page_width - 2 * inner_margin, page_height - 2 * inner_margin)

    # Corner ornamental accents
    c.setFillColor(colors.HexColor("#DC2626"))
    corner_size = 14
    # Top-Left
    c.rect(inner_margin, page_height - inner_margin - corner_size, corner_size, corner_size, fill=1, stroke=0)
    # Top-Right
    c.rect(page_width - inner_margin - corner_size, page_height - inner_margin - corner_size, corner_size, corner_size, fill=1, stroke=0)
    # Bottom-Left
    c.rect(inner_margin, inner_margin, corner_size, corner_size, fill=1, stroke=0)
    # Bottom-Right
    c.rect(page_width - inner_margin - corner_size, inner_margin, corner_size, corner_size, fill=1, stroke=0)

    # 3. Top Ribbon & Header Branding
    c.setFillColor(colors.HexColor("#991B1B"))
    c.setFont("Helvetica-Bold", 14)
    c.drawCentredString(page_width / 2.0, page_height - 65, "BLOODLIFE COMMUNITY VOLUNTARY DONOR REGISTRY")

    # Certificate Main Title
    c.setFillColor(colors.HexColor("#1E293B"))
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(page_width / 2.0, page_height - 98, "CERTIFICATE OF APPRECIATION")

    c.setFillColor(colors.HexColor("#B45309"))
    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(page_width / 2.0, page_height - 118, "FOR VOLUNTARY BLOOD DONATION")

    # Presentation text
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 11)
    c.drawCentredString(page_width / 2.0, page_height - 146, "This recognition certificate is proudly presented to")

    # Donor Name
    c.setFillColor(colors.HexColor("#DC2626"))
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(page_width / 2.0, page_height - 176, certificate.donor_name.upper())

    # Decorative underline for name
    c.setStrokeColor(colors.HexColor("#FCA5A5"))
    c.setLineWidth(1.5)
    name_width = min(400, max(220, len(certificate.donor_name) * 14))
    c.line((page_width - name_width) / 2.0, page_height - 184, (page_width + name_width) / 2.0, page_height - 184)

    # Donation event details
    c.setFillColor(colors.HexColor("#334155"))
    c.setFont("Helvetica", 12)
    date_formatted = certificate.donation_date.strftime("%B %d, %Y")
    body_text = (
        f"for selflessly donating blood and bringing life-saving support on {date_formatted} "
        f"at {certificate.hospital_name}, {certificate.hospital_location}."
    )
    c.drawCentredString(page_width / 2.0, page_height - 212, body_text)

    # 4. Mandatory Gratitude Message
    gratitude_box_y = page_height - 295
    c.setFillColor(colors.HexColor("#FEF2F2"))
    c.roundRect(80, gratitude_box_y, page_width - 160, 62, 8, fill=1, stroke=0)
    c.setStrokeColor(colors.HexColor("#FCA5A5"))
    c.setLineWidth(1)
    c.roundRect(80, gratitude_box_y, page_width - 160, 62, 8, fill=0, stroke=1)

    c.setFillColor(colors.HexColor("#991B1B"))
    c.setFont("Helvetica-Oblique", 11)
    line1 = '"Your generosity has the power to save lives. Thank you for stepping forward,'
    line2 = 'sharing hope, and making a difference. Your kindness will always be remembered."'
    c.drawCentredString(page_width / 2.0, gratitude_box_y + 36, line1)
    c.drawCentredString(page_width / 2.0, gratitude_box_y + 18, line2)

    # 5. Bottom Metadata & QR Code Section
    # Generate QR Code image in memory
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=4,
        border=1,
    )
    qr.add_data(verification_url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#1E293B", back_color="white")

    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    # Draw QR code on bottom right
    qr_x = page_width - 180
    qr_y = 75
    qr_size = 90
    c.drawImage(reportlab_image_from_buffer(qr_buffer), qr_x, qr_y, width=qr_size, height=qr_size)

    c.setFont("Helvetica-Bold", 8)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawCentredString(qr_x + (qr_size / 2.0), qr_y - 10, "SCAN TO VERIFY")

    # Left Metadata Box
    meta_x = 90
    meta_y = 150
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(meta_x, meta_y, "Certificate Number:")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.drawString(meta_x + 105, meta_y, certificate.certificate_number)

    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(meta_x, meta_y - 18, "Verification Status:")
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#15803D"))
    c.drawString(meta_x + 105, meta_y - 18, "OFFICIALLY VERIFIED")

    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(meta_x, meta_y - 36, "Blood Group / Units:")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#0F172A"))
    units_cnt = getattr(certificate, "units_donated", 1) or 1
    bg_txt = certificate.blood_group or "Voluntary Donor"
    c.drawString(meta_x + 105, meta_y - 36, f"{bg_txt} · {units_cnt} Unit(s)")

    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(meta_x, meta_y - 54, "Date of Issue:")
    c.setFont("Helvetica", 9)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.drawString(meta_x + 105, meta_y - 54, certificate.issued_at.strftime("%Y-%m-%d"))

    # Digital Seal / Emblem in center-bottom
    seal_x = page_width / 2.0
    seal_y = 110
    c.setStrokeColor(colors.HexColor("#D97706"))
    c.setLineWidth(1.5)
    c.circle(seal_x, seal_y, 28, stroke=1, fill=0)
    c.setFont("Helvetica-Bold", 7)
    c.setFillColor(colors.HexColor("#B45309"))
    c.drawCentredString(seal_x, seal_y + 10, "BLOODLIFE")
    c.drawCentredString(seal_x, seal_y, "COMMUNITY")
    c.drawCentredString(seal_x, seal_y - 10, "VERIFIED")

    # 6. Distinction Disclaimer at the bottom
    c.setFont("Helvetica", 7.5)
    c.setFillColor(colors.HexColor("#94A3B8"))
    disclaimer_text = (
        "Notice: This is a BloodLife Community Voluntary Donor Recognition E-Certificate, "
        "verifying participation through the BloodLife network. It is not an official hospital blood bank medical certificate."
    )
    c.drawCentredString(page_width / 2.0, 42, disclaimer_text)

    c.showPage()
    c.save()

    pdf_buffer.seek(0)
    return pdf_buffer.getvalue()


def reportlab_image_from_buffer(buf: io.BytesIO):
    """Helper to convert BytesIO image buffer into ReportLab ImageReader."""
    from reportlab.lib.utils import ImageReader
    return ImageReader(buf)
