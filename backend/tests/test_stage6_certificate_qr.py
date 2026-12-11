from datetime import date, datetime, timezone
from types import SimpleNamespace

from app.services.certificate_service import (
    generate_certificate_pdf,
    generate_unique_certificate_number,
    generate_verification_code,
)


def test_certificate_identifier_and_verification_code_are_unique():
    numbers = {generate_unique_certificate_number() for _ in range(20)}
    codes = {generate_verification_code() for _ in range(20)}
    assert len(numbers) == 20
    assert len(codes) == 20
    assert all(number.startswith("BL-CERT-") for number in numbers)
    assert all(len(code) == 32 for code in codes)


def test_generated_pdf_contains_real_pdf_header_and_expected_qr_verification_url(monkeypatch):
    captured_urls = []

    import qrcode

    original_add_data = qrcode.QRCode.add_data

    def capture_add_data(self, data, *args, **kwargs):
        captured_urls.append(data)
        return original_add_data(self, data, *args, **kwargs)

    monkeypatch.setattr(qrcode.QRCode, "add_data", capture_add_data)

    verification_code = generate_verification_code()
    certificate = SimpleNamespace(
        certificate_number=generate_unique_certificate_number(),
        verification_code=verification_code,
        donor_name="Stage6 Test Donor",
        donation_date=date(2026, 12, 11),
        hospital_name="Stage6 Test Hospital",
        hospital_location="Bengaluru",
        blood_group="O+",
        units_donated=1,
        issued_at=datetime.now(timezone.utc),
        status="ISSUED",
        verification_status="VERIFIED",
    )

    verification_url = f"https://example.test/verify-certificate/{verification_code}"
    pdf_bytes = generate_certificate_pdf(certificate, verification_url)

    assert pdf_bytes.startswith(b"%PDF-")
    assert len(pdf_bytes) > 5000
    assert captured_urls == [verification_url]
