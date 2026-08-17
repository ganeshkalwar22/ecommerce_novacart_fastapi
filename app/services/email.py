import json
import logging
import urllib.error
import urllib.request

from app.core.config import settings

logger = logging.getLogger(__name__)

BREVO_API_URL = "https://api.brevo.com/v3/smtp/email"


def send_email(
    to_email: str,
    subject: str,
    body: str,
    html: str | None = None,
) -> bool:
    """Send a transactional email through Brevo's HTTPS API.

    The function intentionally uses Python's standard library instead of an
    extra Brevo SDK. This keeps the existing project dependencies unchanged
    and works on restricted networks where direct SMTP may be blocked.
    """
    if settings.email_provider.lower() != "brevo":
        logger.error(
            "Unsupported email provider: %s. Set EMAIL_PROVIDER=brevo.",
            settings.email_provider,
        )
        return False

    if not settings.brevo_api_key or not settings.email_from:
        logger.warning(
            "Email not sent: Brevo is not configured. recipient=%s subject=%s",
            to_email,
            subject,
        )
        return False

    payload = {
        "sender": {
            "name": settings.email_from_name,
            "email": settings.email_from,
        },
        "to": [
            {
                "email": to_email,
            }
        ],
        "subject": subject,
        "textContent": body,
    }

    if html:
        payload["htmlContent"] = html

    request = urllib.request.Request(
        BREVO_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": settings.brevo_api_key,
            "content-type": "application/json",
            "User-Agent": "NovaCart/3.0",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response_body = response.read().decode("utf-8", errors="replace")

            if 200 <= response.status < 300:
                logger.info(
                    "Email sent successfully to %s. Brevo response: %s",
                    to_email,
                    response_body,
                )
                return True

            logger.error(
                "Brevo API returned HTTP %s: %s",
                response.status,
                response_body,
            )
            return False

    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        logger.error("Brevo API HTTP %s: %s", exc.code, detail)
        return False
    except urllib.error.URLError as exc:
        logger.error("Could not connect to Brevo API: %s", exc)
        return False
    except Exception:
        logger.exception("Failed to send email to %s", to_email)
        return False


def registration_email(user):
    role_label = "Seller" if user.role == "seller" else "Buyer"
    subject = "Welcome to NovaCart 🎉"
    body = f"Hi {user.full_name},\n\nThank you for registering with NovaCart!\nAccount type: {role_label}\n\nWelcome aboard.\n\nNovaCart Team"
    html = f"""<div style='font-family:Arial,sans-serif;max-width:620px;margin:auto;padding:36px'><h1>Welcome to NovaCart 🎉</h1><p>Hi <strong>{user.full_name}</strong>,</p><p>Thank you for registering with NovaCart.</p><p><strong>Account type:</strong> {role_label}</p><p>Your account is ready to use.</p><p>— NovaCart Team</p></div>"""
    return subject, body, html


def seller_order_email(seller, buyer, order, items):
    """Build the email sent to each relevant seller for a new order."""
    subject = f"NovaCart — New order request #{order.id}"
    seller_total = sum(i.subtotal for i in items)
    lines = [
        f"Hello {seller.full_name},",
        "",
        "A buyer wants to purchase your product(s) on NovaCart.",
        f"Buyer: {buyer.full_name}",
        f"Buyer email: {buyer.email}",
        f"Order ID: #{order.id}",
        "",
    ]
    for item in items:
        lines.append(
            f"{item.product_title} × {item.quantity} — ₹{item.subtotal:,.2f}"
        )
    lines += [
        "",
        f"Your order total: ₹{seller_total:,.2f}",
        "",
        "Open your Seller Center to manage the order.",
        "",
        "— NovaCart Team",
    ]
    body = "\n".join(lines)

    rows = "".join(
        f"<tr><td style='padding:9px;border-bottom:1px solid #eee'>{i.product_title}</td>"
        f"<td style='padding:9px;border-bottom:1px solid #eee'>{i.quantity}</td>"
        f"<td style='padding:9px;border-bottom:1px solid #eee'>₹{i.subtotal:,.2f}</td></tr>"
        for i in items
    )

    html = f"""<div style='font-family:Arial,sans-serif;max-width:650px;margin:auto;padding:32px'><h1>New order request #{order.id}</h1><p>Hello <strong>{seller.full_name}</strong>,</p><p>A buyer wants to purchase your product(s) on NovaCart.</p><p><strong>Buyer:</strong> {buyer.full_name}<br><strong>Email:</strong> {buyer.email}</p><table style='border-collapse:collapse;width:100%;margin:20px 0'><tr><th style='text-align:left;padding:9px'>Product</th><th style='padding:9px'>Qty</th><th style='padding:9px'>Subtotal</th></tr>{rows}</table><p><strong>Your order total: ₹{seller_total:,.2f}</strong></p><p>Open your Seller Center to manage the order.</p><p>— NovaCart Team</p></div>"""
    return subject, body, html


def password_reset_email(user, reset_url):
    subject = "NovaCart — Reset your password"
    body = f"Hi {user.full_name},\n\nWe received a request to reset your NovaCart password.\n\nReset your password here:\n{reset_url}\n\nThis link expires in 30 minutes. If you did not request this, you can ignore this email.\n\nNovaCart Team"
    html = f"""<div style='font-family:Arial,sans-serif;max-width:620px;margin:auto;padding:36px'><h1>Reset your NovaCart password</h1><p>Hi <strong>{user.full_name}</strong>,</p><p>We received a request to reset your password.</p><p><a href='{reset_url}' style='display:inline-block;background:#161a17;color:white;text-decoration:none;padding:12px 18px;border-radius:10px'>Reset password</a></p><p>This link expires in <strong>30 minutes</strong>.</p><p>If you didn't request this, you can safely ignore this email.</p><p>— NovaCart Team</p></div>"""
    return subject, body, html


def password_changed_email(user):
    subject = "NovaCart — Password changed"
    body = f"Hi {user.full_name},\n\nYour NovaCart password was changed successfully.\n\nIf this wasn't you, contact the NovaCart administrator immediately.\n\nNovaCart Team"
    html = f"<div style='font-family:Arial,sans-serif;max-width:620px;margin:auto;padding:36px'><h1>Password changed</h1><p>Hi <strong>{user.full_name}</strong>,</p><p>Your NovaCart password was changed successfully.</p><p>— NovaCart Team</p></div>"
    return subject, body, html
