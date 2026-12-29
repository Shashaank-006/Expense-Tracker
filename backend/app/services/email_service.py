import html
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from typing import Optional
from urllib.parse import quote

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(RuntimeError):
    """Raised when sending an email through the configured provider fails."""


class EmailService:
    """Provider-agnostic email delivery service supporting SMTP, Resend, and dev console mode."""

    def __init__(self) -> None:
        self.provider = settings.email_provider
        self.from_email = settings.email_from
        self.from_name = settings.email_from_name

    def _build_base_html(self, heading: str, body_html: str) -> str:
        safe_heading = html.escape(heading)
        return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f5f9;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#1e293b;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="padding:32px 16px;">
    <tr><td align="center">
      <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:520px;background:#ffffff;border-radius:16px;overflow:hidden;border:1px solid #e2e8f0;">
        <tr>
          <td style="padding:24px 32px;background:linear-gradient(135deg,#6366f1 0%,#8b5cf6 100%);color:#ffffff;">
            <div style="font-size:20px;font-weight:800;letter-spacing:-0.02em;">FinSight</div>
            <div style="font-size:12px;opacity:0.9;margin-top:2px;">Smart Expense Tracker</div>
          </td>
        </tr>
        <tr>
          <td style="padding:32px;">
            <h1 style="margin:0 0 16px;font-size:20px;font-weight:700;color:#0f172a;">{safe_heading}</h1>
            {body_html}
          </td>
        </tr>
        <tr>
          <td style="padding:16px 32px;background:#f8fafc;border-top:1px solid #e2e8f0;font-size:12px;color:#64748b;">
            If you did not request this email, you can safely ignore it. Do not share verification or reset links with anyone.
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    def send_email(
        self,
        to_email: str,
        subject: str,
        text_body: str,
        html_body: str,
    ) -> None:
        provider = settings.email_provider
        if provider == "console":
            logger.warning(
                "EMAIL_PROVIDER=console — simulated email to=%s subject=%r\n%s",
                to_email,
                subject,
                text_body,
            )
            return
        if provider == "resend":
            self._send_via_resend(to_email, subject, text_body, html_body)
            return
        if provider == "smtp":
            self._send_via_smtp(to_email, subject, text_body, html_body)
            return
        raise EmailDeliveryError(f"Unsupported email provider: {provider}")

    def _send_via_smtp(
        self, to_email: str, subject: str, text_body: str, html_body: str
    ) -> None:
        if not settings.smtp_host:
            raise EmailDeliveryError("SMTP_HOST is not configured.")

        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = formataddr((self.from_name, self.from_email))
        msg["To"] = to_email
        msg.set_content(text_body)
        msg.add_alternative(html_body, subtype="html")

        try:
            if settings.smtp_use_ssl:
                context = ssl.create_default_context()
                with smtplib.SMTP_SSL(
                    settings.smtp_host, settings.smtp_port, context=context, timeout=15
                ) as server:
                    if settings.smtp_username and settings.smtp_password:
                        server.login(settings.smtp_username, settings.smtp_password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(
                    settings.smtp_host, settings.smtp_port, timeout=15
                ) as server:
                    server.ehlo()
                    if settings.smtp_use_tls:
                        context = ssl.create_default_context()
                        server.starttls(context=context)
                        server.ehlo()
                    if settings.smtp_username and settings.smtp_password:
                        server.login(settings.smtp_username, settings.smtp_password)
                    server.send_message(msg)
        except Exception as exc:
            logger.exception("SMTP email delivery failed for recipient=%s", to_email)
            raise EmailDeliveryError("Failed to deliver email via SMTP.") from exc

    def _send_via_resend(
        self, to_email: str, subject: str, text_body: str, html_body: str
    ) -> None:
        if not settings.resend_api_key:
            raise EmailDeliveryError("RESEND_API_KEY is not configured.")

        sender = f"{self.from_name} <{self.from_email}>" if self.from_name else self.from_email
        payload = {
            "from": sender,
            "to": [to_email],
            "subject": subject,
            "text": text_body,
            "html": html_body,
        }
        headers = {
            "Authorization": f"Bearer {settings.resend_api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=15.0) as client:
                response = client.post(
                    "https://api.resend.com/emails", json=payload, headers=headers
                )
            if response.status_code >= 400:
                logger.error(
                    "Resend API error status=%s body=%s",
                    response.status_code,
                    response.text[:300],
                )
                raise EmailDeliveryError("Failed to deliver email via Resend API.")
        except httpx.HTTPError as exc:
            logger.exception("Resend HTTP error for recipient=%s", to_email)
            raise EmailDeliveryError("Failed to connect to Resend API.") from exc

    def send_verification_email(
        self, to_email: str, full_name: str, token: str
    ) -> str:
        frontend_base = settings.frontend_url.rstrip("/")
        verify_url = f"{frontend_base}/verify-email?token={quote(token, safe='')}"
        display_name = html.escape(full_name or "there")
        hours = settings.email_verification_expire_hours

        subject = "Verify your FinSight email address"
        text_body = (
            f"Hi {full_name or 'there'},\n\n"
            f"Welcome to FinSight! Please verify your email address by opening the link below:\n"
            f"{verify_url}\n\n"
            f"This link will expire in {hours} hours.\n\n"
            f"If you did not create an account, you can ignore this message."
        )
        body_html = f"""
            <p style="margin:0 0 12px;font-size:15px;line-height:1.5;">Hi {display_name},</p>
            <p style="margin:0 0 24px;font-size:14px;line-height:1.6;color:#475569;">
              Thanks for creating your FinSight account. Please confirm your email address to activate your account and keep your financial data secure.
            </p>
            <p style="margin:0 0 24px;text-align:center;">
              <a href="{html.escape(verify_url)}" style="display:inline-block;padding:12px 28px;border-radius:10px;background:#6366f1;color:#ffffff;font-weight:700;font-size:14px;text-decoration:none;">
                Verify Email Address
              </a>
            </p>
            <p style="margin:0 0 8px;font-size:12px;color:#64748b;">Or copy and paste this link into your browser (expires in {hours} hours):</p>
            <p style="margin:0;font-size:12px;word-break:break-all;color:#6366f1;">{html.escape(verify_url)}</p>
        """
        html_body = self._build_base_html("Verify Your Email Address", body_html)
        self.send_email(to_email, subject, text_body, html_body)
        return verify_url

    def send_password_reset_email(
        self, to_email: str, full_name: str, token: str
    ) -> str:
        frontend_base = settings.frontend_url.rstrip("/")
        reset_url = f"{frontend_base}/reset-password?token={quote(token, safe='')}"
        display_name = html.escape(full_name or "there")
        minutes = settings.password_reset_expire_minutes

        subject = "Reset your FinSight password"
        text_body = (
            f"Hi {full_name or 'there'},\n\n"
            f"We received a request to reset your FinSight password. Open the link below to set a new password:\n"
            f"{reset_url}\n\n"
            f"This link will expire in {minutes} minutes and can only be used once.\n\n"
            f"If you did not request a password reset, no action is required."
        )
        body_html = f"""
            <p style="margin:0 0 12px;font-size:15px;line-height:1.5;">Hi {display_name},</p>
            <p style="margin:0 0 24px;font-size:14px;line-height:1.6;color:#475569;">
              We received a request to reset your password. Click the button below to choose a new password.
            </p>
            <p style="margin:0 0 24px;text-align:center;">
              <a href="{html.escape(reset_url)}" style="display:inline-block;padding:12px 28px;border-radius:10px;background:#6366f1;color:#ffffff;font-weight:700;font-size:14px;text-decoration:none;">
                Reset Password
              </a>
            </p>
            <p style="margin:0 0 8px;font-size:12px;color:#64748b;">Or copy and paste this link into your browser (expires in {minutes} minutes):</p>
            <p style="margin:0;font-size:12px;word-break:break-all;color:#6366f1;">{html.escape(reset_url)}</p>
        """
        html_body = self._build_base_html("Reset Your Password", body_html)
        self.send_email(to_email, subject, text_body, html_body)
        return reset_url

    def send_password_changed_email(self, to_email: str, full_name: str) -> None:
        display_name = html.escape(full_name or "there")
        subject = "Your FinSight password was changed"
        text_body = (
            f"Hi {full_name or 'there'},\n\n"
            f"This is a confirmation that the password for your FinSight account ({to_email}) was just changed.\n"
            f"All other active sessions have been signed out for your security.\n\n"
            f"If you did not make this change, please reset your password immediately."
        )
        body_html = f"""
            <p style="margin:0 0 12px;font-size:15px;line-height:1.5;">Hi {display_name},</p>
            <p style="margin:0 0 16px;font-size:14px;line-height:1.6;color:#475569;">
              Your FinSight account password was successfully updated. For your security, existing active sessions have been signed out.
            </p>
            <p style="margin:0;font-size:13px;color:#dc2626;font-weight:600;">
              If you did not make this change, please reset your password immediately.
            </p>
        """
        html_body = self._build_base_html("Password Updated", body_html)
        self.send_email(to_email, subject, text_body, html_body)


email_service = EmailService()
