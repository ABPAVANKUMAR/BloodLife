import os
import smtplib
import logging
import secrets
from html import escape
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger("bloodlife.email")

DEV_OUTBOX_DIR = Path(__file__).resolve().parent.parent.parent / "dev_outbox"

def send_verification_email(
    to_email: str,
    recipient_name: str,
    token: str
) -> dict:
    """
    Sends an email verification link to the recipient.
    In production (with SMTP configured), delivers actual email via SMTP/TLS.
    In development, writes the email to a local dev outbox for inspection and local link clicking.
    NEVER logs passwords or verification tokens.
    """
    verify_url = f"{settings.primary_frontend_url}/verify-email?token={token}"
    safe_recipient_name = escape(recipient_name)
    subject = "Verify your BloodLife account"

    # Plain text alternative
    text_content = (
        f"Hello {recipient_name},\n\n"
        f"Thank you for registering with BloodLife, the community voluntary blood network.\n\n"
        f"Please verify your email address by clicking the link below or pasting it into your browser:\n"
        f"{verify_url}\n\n"
        f"This link is valid for 1 hour.\n\n"
        f"If you did not create a BloodLife account, you can safely ignore this email.\n\n"
        f"Warm regards,\n"
        f"The BloodLife Team\n"
        f"{settings.primary_frontend_url}\n"
    )

    # Professional responsive Light Mode HTML email template
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Verify your BloodLife Account</title>
</head>
<body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; color: #1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background-color: #f8fafc; padding: 32px 16px;">
    <tr>
      <td align="center">
        <table role="presentation" width="100%" style="max-width: 560px; background-color: #ffffff; border-radius: 20px; overflow: hidden; border: 1px solid #e2e8f0; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.05);">
          <!-- HEADER -->
          <tr>
            <td style="background-color: #dc2626; padding: 28px 32px; text-align: left;">
              <table role="presentation" cellspacing="0" cellpadding="0">
                <tr>
                  <td style="background-color: #ffffff; width: 36px; height: 36px; border-radius: 10px; text-align: center; vertical-align: middle;">
                    <span style="color: #dc2626; font-size: 20px; font-weight: bold; line-height: 36px;">&#9829;</span>
                  </td>
                  <td style="padding-left: 12px;">
                    <span style="color: #ffffff; font-size: 22px; font-weight: 800; letter-spacing: -0.5px;">BloodLife</span>
                    <span style="display: block; color: #fecaca; font-size: 11px; font-weight: 600; letter-spacing: 0.5px; text-transform: uppercase;">Community Blood Network</span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- BODY -->
          <tr>
            <td style="padding: 36px 32px 28px 32px;">
              <h1 style="margin: 0 0 16px 0; font-size: 20px; font-weight: 800; color: #0f172a;">
                Confirm your email address
              </h1>
              <p style="margin: 0 0 16px 0; font-size: 14px; line-height: 24px; color: #475569;">
                Hello <strong>{safe_recipient_name}</strong>,
              </p>
              <p style="margin: 0 0 24px 0; font-size: 14px; line-height: 24px; color: #475569;">
                Thank you for stepping forward to join BloodLife. To activate your account, receive emergency blood match alerts, and access official verified donation certificates, please verify your email address:
              </p>

              <!-- CTA BUTTON -->
              <table role="presentation" cellspacing="0" cellpadding="0" style="margin: 28px 0;">
                <tr>
                  <td align="center" style="border-radius: 12px; background-color: #dc2626;">
                    <a href="{verify_url}" target="_blank" style="display: inline-block; padding: 14px 28px; font-size: 14px; font-weight: bold; color: #ffffff; text-decoration: none; border-radius: 12px;">
                      Verify Email Address
                    </a>
                  </td>
                </tr>
              </table>

              <p style="margin: 0 0 8px 0; font-size: 12px; line-height: 20px; color: #64748b;">
                Or paste this link into your browser:
              </p>
              <p style="margin: 0 0 24px 0; font-size: 12px; line-height: 20px; color: #dc2626; word-break: break-all;">
                <a href="{verify_url}" style="color: #dc2626; text-decoration: underline;">{verify_url}</a>
              </p>

              <div style="background-color: #f1f5f9; border-radius: 12px; padding: 14px 18px; margin: 24px 0 0 0;">
                <p style="margin: 0; font-size: 12px; line-height: 18px; color: #64748b;">
                  &#9200; <strong>Expiry Notice:</strong> This verification link is valid for <strong>1 hour</strong>. If you did not create a BloodLife account, no further action is required.
                </p>
              </div>
            </td>
          </tr>

          <!-- FOOTER -->
          <tr>
            <td style="padding: 24px 32px; background-color: #f8fafc; border-top: 1px solid #f1f5f9; text-align: center;">
              <p style="margin: 0 0 6px 0; font-size: 12px; font-weight: 600; color: #475569;">
                BloodLife Humanitarian Network
              </p>
              <p style="margin: 0; font-size: 11px; line-height: 18px; color: #94a3b8;">
                Voluntary, non-remunerated blood donation coordination.<br>
                Personal donor contact information is strictly protected.
              </p>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""

    has_smtp = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)

    # 1. Production SMTP Delivery
    if has_smtp:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = to_email

            part1 = MIMEText(text_content, "plain")
            part2 = MIMEText(html_content, "html")
            msg.attach(part1)
            msg.attach(part2)

            port = settings.SMTP_PORT
            server = smtplib.SMTP(settings.SMTP_HOST, port, timeout=10)
            if settings.SMTP_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
            server.quit()

            logger.info(f"Verification email dispatched to recipient via SMTP ({settings.SMTP_HOST})")
            return {"delivered": True, "mode": "smtp"}
        except Exception as exc:
            logger.error(f"Failed to send email via SMTP: {type(exc).__name__}")
            # If in development, fall through to dev outbox for convenience
            if settings.ENVIRONMENT.lower() != "production":
                logger.info("Falling back to local dev_outbox because environment is development.")
            else:
                return {"delivered": False, "error": "SMTP delivery failure"}

    # 2. Production without SMTP configured: do not write local files
    if settings.ENVIRONMENT.lower() == "production":
        logger.warning("SMTP credentials are not configured in production; verification email not dispatched.")
        return {"delivered": False, "mode": "smtp_unconfigured"}

    # 3. Development Secure Outbox
    clean_prefix = "".join(c for c in to_email.split("@")[0] if c.isalnum() or c in ("-", "_"))
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outbox_file = DEV_OUTBOX_DIR / f"verify_{clean_prefix}_{timestamp}.html"

    try:
        DEV_OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
        with open(outbox_file, "w", encoding="utf-8") as f:
            f.write(html_content)
        logger.info(f"[DEV EMAIL] Verification email written to dev_outbox: {outbox_file.name}")
        return {"delivered": True, "mode": "dev_outbox", "outbox_file": str(outbox_file)}
    except Exception as exc:
        logger.error(f"Failed to write dev outbox email: {exc}")
        return {"delivered": False, "error": str(exc)}


def send_account_status_notification(
    to_email: str,
    recipient_name: str,
    action: str,
    reason: str,
) -> dict:
    safe_name = escape(recipient_name)
    safe_action = escape(action.replace("_", " ").title())
    safe_reason = escape(reason)
    subject = "An update to your BloodLife account"
    text_content = (
        f"Hello {recipient_name},\n\n"
        f"An administrator updated your BloodLife account: {action.replace('_', ' ')}.\n"
        f"Reason: {reason}\n\n"
        f"If you have questions, please contact BloodLife support.\n"
    )
    html_content = (
        "<!doctype html><html><body>"
        f"<p>Hello <strong>{safe_name}</strong>,</p>"
        f"<p>An administrator updated your BloodLife account: <strong>{safe_action}</strong>.</p>"
        f"<p>Reason: {safe_reason}</p>"
        "<p>If you have questions, please contact BloodLife support.</p>"
        "</body></html>"
    )

    has_smtp = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)
    if has_smtp:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = to_email
            msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_TLS:
                    server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return {"delivered": True, "mode": "smtp"}
        except Exception as exc:
            logger.error(f"Account status email delivery failed: {type(exc).__name__}")
            return {"delivered": False, "mode": "smtp_failure"}

    if settings.ENVIRONMENT.lower() == "production":
        logger.warning("SMTP credentials are not configured; account status notification not dispatched.")
        return {"delivered": False, "mode": "smtp_unconfigured"}

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outbox_file = DEV_OUTBOX_DIR / f"account_update_{timestamp}_{secrets.token_hex(4)}.html"
    try:
        DEV_OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
        outbox_file.write_text(html_content, encoding="utf-8")
        return {"delivered": True, "mode": "dev_outbox"}
    except OSError as exc:
        logger.error(f"Failed to write account notification to dev outbox: {type(exc).__name__}")
        return {"delivered": False, "mode": "dev_outbox_failure"}


def send_password_reset_email(
    to_email: str,
    recipient_name: str,
    token: str,
) -> dict:
    safe_name = escape(recipient_name)
    safe_token = escape(token)
    subject = "Reset your BloodLife password"
    text_content = (
        f"Hello {recipient_name},\n\n"
        "Use this one-time security token to reset your BloodLife password:\n\n"
        f"{token}\n\n"
        "This token expires in 1 hour. If you did not request a password reset, "
        "you can ignore this email.\n"
    )
    html_content = (
        "<!doctype html><html><body>"
        f"<p>Hello <strong>{safe_name}</strong>,</p>"
        "<p>Use this one-time security token to reset your BloodLife password:</p>"
        f"<p style=\"font-family:monospace;word-break:break-all\">{safe_token}</p>"
        "<p>This token expires in 1 hour. If you did not request a password reset, "
        "you can ignore this email.</p>"
        "</body></html>"
    )
    has_smtp = bool(settings.SMTP_HOST and settings.SMTP_USER and settings.SMTP_PASSWORD)

    if has_smtp:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = to_email
            msg.attach(MIMEText(text_content, "plain"))
            msg.attach(MIMEText(html_content, "html"))
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as server:
                if settings.SMTP_TLS:
                    server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            logger.info("Password reset email dispatched via SMTP.")
            return {"delivered": True, "mode": "smtp"}
        except Exception as exc:
            logger.error(f"Password reset email delivery failed: {type(exc).__name__}")
            if settings.ENVIRONMENT.lower() == "production":
                return {"delivered": False, "mode": "smtp_failure"}

    if settings.ENVIRONMENT.lower() == "production":
        logger.warning("SMTP credentials are not configured; password reset email not dispatched.")
        return {"delivered": False, "mode": "smtp_unconfigured"}

    clean_prefix = "".join(
        char for char in to_email.split("@")[0] if char.isalnum() or char in ("-", "_")
    )
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outbox_file = DEV_OUTBOX_DIR / (
        f"password_reset_{clean_prefix}_{timestamp}_{secrets.token_hex(4)}.html"
    )
    try:
        DEV_OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
        outbox_file.write_text(html_content, encoding="utf-8")
        logger.info(f"[DEV EMAIL] Password reset email written to dev_outbox: {outbox_file.name}")
        return {"delivered": True, "mode": "dev_outbox"}
    except OSError as exc:
        logger.error(f"Failed to write password reset email: {type(exc).__name__}")
        return {"delivered": False, "mode": "dev_outbox_failure"}
