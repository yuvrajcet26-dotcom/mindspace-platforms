"""Colorful ClariScope-inspired branded HTML email builders for MINDSPACE."""

from __future__ import annotations

from html import escape
from typing import Dict, Iterable, Optional, Tuple


_ROLE_DESCRIPTIONS: Dict[str, str] = {
    "org_admin": "Organization Administrator Portal",
    "principal": "Principal Supervision Portal",
    "hod": "Head of Department Analytics & Faculty",
    "professor": "Faculty & Class Mentor Access",
    "mentor": "Student Peer / Academic Mentor",
    "counselor": "Campus Counselor Portal",
    "doctor": "Campus Medical / Wellbeing Doctor",
    "student": "Student Wellbeing Dashboard",
}


def render_mindspace_email_html(
    *,
    heading: str,
    body_html: str,
    eyebrow: str = "MINDSPACE • WHERE TECHNOLOGY MEETS EMOTIONAL SUPPORT",
    accent_gradient: str = "linear-gradient(135deg, #182B55 0%, #5B3E96 55%, #C85A9E 100%)",
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Wrap MindSpace transactional emails in a crisp colorful mobile-friendly HTML card."""
    safe_eyebrow = escape(eyebrow)
    safe_heading = escape(heading)
    safe_sender = escape(sender_email)
    safe_phone = escape(support_phone)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_heading}</title>
</head>
<body style="margin:0;padding:24px 12px;background-color:#F4F1FA;font-family:'Segoe UI',Roboto,Helvetica,Arial,sans-serif;color:#182B55;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="max-width:600px;margin:0 auto;">
    <tr>
      <td style="border-radius:20px;overflow:hidden;border:1px solid #DDD6EE;background-color:#FFFFFF;box-shadow:0 12px 30px rgba(24,43,85,0.10);">
        <!-- Colorful Header Banner -->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background:{accent_gradient};">
          <tr>
            <td style="padding:26px 28px 22px 28px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:1.3px;text-transform:uppercase;color:#F8D4FF;margin-bottom:8px;">
                {safe_eyebrow}
              </div>
              <div style="font-size:24px;line-height:1.25;font-weight:800;color:#FFFFFF;">
                {safe_heading}
              </div>
            </td>
          </tr>
          <tr>
            <td style="height:5px;background:linear-gradient(90deg,#B8A4D9 0%,#F8BBD0 35%,#FFE082 70%,#A5D6A7 100%);font-size:0;line-height:0;">&nbsp;</td>
          </tr>
        </table>

        <!-- Body -->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#FFFFFF;">
          <tr>
            <td style="padding:26px 28px 22px 28px;font-size:15px;line-height:1.6;color:#2D3342;">
              {body_html}
            </td>
          </tr>
        </table>

        <!-- Footer -->
        <table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="background-color:#F8F6FC;border-top:1px solid #E7E2F3;">
          <tr>
            <td style="padding:16px 28px;font-size:12px;line-height:1.5;color:#5A6175;">
              Sent by <strong style="color:#182B55;">MindSpace</strong> (<a href="mailto:{safe_sender}" style="color:#5B3E96;text-decoration:none;font-weight:600;">{safe_sender}</a>) &bull;
              Support: <strong style="color:#182B55;">{safe_phone}</strong>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


def _kv_table(rows: Iterable[Tuple[str, str, bool]]) -> str:
    """Render a pastel bordered key-value table. Tuple: (label, value, is_mono)."""
    tr_html = []
    bg_palette = ["#FAF8FF", "#F3F8FE", "#FEF4F8", "#F3FBF4", "#FFFBEF"]
    for idx, (label, val, mono) in enumerate(rows):
        bg = bg_palette[idx % len(bg_palette)]
        val_style = (
            "font-family:'Cascadia Mono','Consolas',monospace;font-weight:700;color:#182B55;letter-spacing:0.3px;"
            if mono
            else "font-weight:600;color:#182B55;"
        )
        tr_html.append(
            f"""<tr style="background-color:{bg};">
  <td style="padding:10px 14px;border-bottom:1px solid #EAE6F5;font-size:13px;color:#454B59;font-weight:600;width:42%;">{escape(label)}</td>
  <td style="padding:10px 14px;border-bottom:1px solid #EAE6F5;font-size:13.5px;{val_style}">{escape(val)}</td>
</tr>"""
        )
    return (
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" '
        'style="border-collapse:collapse;border:1px solid #DDD6EE;border-radius:12px;overflow:hidden;margin:14px 0;">'
        + "".join(tr_html)
        + "</table>"
    )


def build_otp_email_html(
    *,
    recipient_label: str,
    otp_code: str,
    context_label: str,
    expires_minutes: int = 15,
    extra_badge: Optional[str] = None,
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Build colorful ClariScope-style OTP verification email HTML with big spaced digits."""
    spaced_otp = " ".join(list(otp_code.strip()))
    badge_html = (
        f'<div style="margin-top:12px;padding:10px 14px;border-radius:10px;background-color:#E5EFFB;'
        f'border:1px solid #BFD8F8;font-size:13px;color:#182B55;font-weight:600;">🏫 {escape(extra_badge)}</div>'
        if extra_badge
        else ""
    )

    body_html = f"""
<p style="margin:0 0 12px 0;">Please verify your email address using the secure verification code below ✨</p>
<p style="margin:0 0 16px 0;">Hello <strong style="color:#182B55;">{escape(recipient_label)}</strong>,</p>
<p style="margin:0 0 14px 0;">Your MindSpace verification code for <strong>{escape(context_label)}</strong>:</p>
<div style="margin:16px 0;padding:18px 20px;border-radius:16px;background:linear-gradient(135deg,#F3EDFC 0%,#FCEAF3 55%,#EAF3FD 100%);border:2px solid #C5B3E6;text-align:center;">
  <div style="font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:1.2px;color:#5B3E96;margin-bottom:6px;">
    🔐 Verification OTP Code
  </div>
  <div style="font-size:14px;color:#454B59;font-weight:600;">
    OTP is:
    <span style="display:inline-block;margin-left:8px;font-family:'Cascadia Mono','Consolas',monospace;font-size:28px;font-weight:800;letter-spacing:4px;color:#182B55;vertical-align:middle;">
      {escape(spaced_otp)}
    </span>
  </div>
</div>
<div style="display:inline-block;padding:6px 12px;border-radius:999px;background-color:#FFF2CC;color:#7C4A03;font-size:12.5px;font-weight:700;">
  ⏳ Valid for {expires_minutes} minutes
</div>
{badge_html}
<p style="margin:16px 0 0 0;font-size:12.5px;color:#5A6175;">
  If you did not request this code, you can safely ignore this email.
</p>
"""
    return render_mindspace_email_html(
        heading="Confirm Your Email Address ✨",
        body_html=body_html,
        accent_gradient="linear-gradient(135deg, #182B55 0%, #5B3E96 55%, #D9538F 100%)",
        sender_email=sender_email,
        support_phone=support_phone,
    )


def build_welcome_credentials_email_html(
    *,
    full_name: str,
    email: str,
    role_label: str,
    application_id: str,
    username: str,
    password: Optional[str],
    org_name: str = "MindSpace Platform",
    id_label: str = "MindSpace User ID",
    role_code: Optional[str] = None,
    designation: Optional[str] = None,
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Build celebratory 🎉🎊 HTML welcome email displaying user ID, username, and password."""
    rows = [
        ("Organization", org_name, False),
        ("Registered Email", email, False),
        ("Role", role_label, False),
    ]
    if designation:
        rows.append(("Designation", designation, False))
    rows.append((id_label, application_id, True))
    rows.append(("Username / User ID", username, True))
    if password:
        rows.append(("Default Password", password, True))
    if role_code:
        rows.append(("College Role Code", role_code, True))

    body_html = f"""
<p style="margin:0 0 12px 0;font-size:16px;font-weight:700;color:#166534;">
  🎉🎊 Congratulations, {escape(full_name)}! Your MindSpace account is ready! 🥳
</p>
<p style="margin:0 0 14px 0;">
  You have been successfully registered under <strong style="color:#182B55;">{escape(org_name)}</strong> on
  <strong>MINDSPACE</strong> (<em>Where Technology Meets Emotional Support</em>). ✨
</p>
<div style="font-size:13.5px;font-weight:800;color:#182B55;margin-top:14px;">
  🔑 Your Sign-In Credentials:
</div>
{_kv_table(rows)}
<div style="padding:12px 14px;border-radius:12px;background-color:#E4F1E5;border:1px solid #A7D7AB;font-size:13px;color:#14532D;">
  💡 Sign in anytime with your <strong>Email</strong>, <strong>Username</strong>, or <strong>{escape(id_label)}</strong> and update your password inside <strong>Profile &amp; Settings</strong>.
</div>
"""
    return render_mindspace_email_html(
        heading="🎉 Welcome to MINDSPACE! 🎊",
        body_html=body_html,
        accent_gradient="linear-gradient(135deg, #182B55 0%, #3E6B89 50%, #4E9F6E 100%)",
        sender_email=sender_email,
        support_phone=support_phone,
    )


def build_org_registration_email_html(
    *,
    contact_person: str,
    org_name: str,
    org_code: str,
    role_codes: Dict[str, str],
    inst_email: Optional[str] = None,
    admin_username: Optional[str] = None,
    admin_app_id: Optional[str] = None,
    include_congrats: bool = True,
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Build celebratory 🎉🎊 HTML email with role-specific affiliation codes in a structured HTML <table>."""
    palette = ["#FAF8FF", "#F3F8FE", "#FEF4F8", "#F3FBF4", "#FFFBEF", "#F4F6FD", "#F9F2FC", "#EEF9F6"]
    role_rows = []
    for idx, (role_key, code) in enumerate(role_codes.items()):
        bg = palette[idx % len(palette)]
        pretty_role = role_key.replace("_", " ").title()
        desc = _ROLE_DESCRIPTIONS.get(role_key, f"{pretty_role} Portal Access")
        role_rows.append(
            f"""<tr style="background-color:{bg};">
  <td style="padding:10px 12px;border:1px solid #DED7F0;font-weight:700;color:#182B55;font-size:13px;">{escape(pretty_role)}</td>
  <td style="padding:10px 12px;border:1px solid #DED7F0;color:#454B59;font-size:12.5px;">{escape(desc)}</td>
  <td style="padding:10px 12px;border:1px solid #DED7F0;text-align:center;">
    <span style="display:inline-block;padding:4px 10px;border-radius:8px;background-color:#FFFFFF;border:1px solid #C5B3E6;font-family:'Cascadia Mono','Consolas',monospace;font-weight:800;font-size:13px;color:#182B55;">
      {escape(code)}
    </span>
  </td>
</tr>"""
        )

    codes_table = f"""
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" border="0" style="border-collapse:collapse;margin:14px 0;border-radius:12px;overflow:hidden;">
  <thead>
    <tr style="background-color:#182B55;color:#FFFFFF;">
      <th align="left" style="padding:11px 12px;border:1px solid #182B55;font-size:12.5px;letter-spacing:0.4px;text-transform:uppercase;">Role</th>
      <th align="left" style="padding:11px 12px;border:1px solid #182B55;font-size:12.5px;letter-spacing:0.4px;text-transform:uppercase;">Share With</th>
      <th align="center" style="padding:11px 12px;border:1px solid #182B55;font-size:12.5px;letter-spacing:0.4px;text-transform:uppercase;">Role Code</th>
    </tr>
  </thead>
  <tbody>
    {"".join(role_rows)}
  </tbody>
</table>"""

    admin_section = ""
    if inst_email and admin_username:
        admin_rows = [
            ("Organization", org_name, False),
            ("Unique Organization Code", org_code, True),
            ("Admin Email", inst_email, False),
            ("Admin Username", admin_username, True),
        ]
        if admin_app_id:
            admin_rows.append(("MindSpace Admin ID", admin_app_id, True))
        admin_rows.append(("Role", "Organization Administrator", False))
        admin_section = (
            '<div style="font-size:13.5px;font-weight:800;color:#182B55;margin-top:16px;">🔑 Organization Admin Credentials:</div>'
            + _kv_table(admin_rows)
        )

    intro = (
        f'<p style="margin:0 0 12px 0;font-size:16px;font-weight:800;color:#166534;">🎉🎊 Congratulations, {escape(contact_person)}! Your Organization Is Live! 🥳</p>'
        f'<p style="margin:0 0 14px 0;">Your institution <strong style="color:#182B55;">{escape(org_name)}</strong> is now officially registered on <strong>MINDSPACE</strong>! ✨</p>'
        if include_congrats
        else f'<p style="margin:0 0 12px 0;">Hello <strong style="color:#182B55;">{escape(contact_person)}</strong>, here are the official MindSpace affiliation codes for <strong>{escape(org_name)}</strong>:</p>'
    )

    body_html = f"""
{intro}
<div style="margin:14px 0;padding:14px 16px;border-radius:14px;background-color:#FFF2CC;border:2px solid #F0C954;text-align:center;">
  <div style="font-size:11.5px;font-weight:800;text-transform:uppercase;letter-spacing:1px;color:#7C4A03;">
    🏫 Unique Organization Code
  </div>
  <div style="margin-top:4px;font-family:'Cascadia Mono','Consolas',monospace;font-size:22px;font-weight:800;letter-spacing:2px;color:#182B55;">
    {escape(org_code)}
  </div>
</div>
<div style="font-size:13.5px;font-weight:800;color:#182B55;margin-top:14px;">
  📋 Role-Specific College Affiliation Codes (Share Strictly With Each Group):
</div>
{codes_table}
{admin_section}
"""
    heading = (
        "🎉🎊 Congratulations! Organization Registered ✨"
        if include_congrats
        else "🏫 MindSpace Role-Specific College Codes"
    )
    return render_mindspace_email_html(
        heading=heading,
        body_html=body_html,
        accent_gradient="linear-gradient(135deg, #182B55 0%, #5B3E96 52%, #E06C9F 100%)",
        sender_email=sender_email,
        support_phone=support_phone,
    )


def build_action_link_email_html(
    *,
    heading: str,
    full_name: str,
    intro_text: str,
    button_label: str,
    action_url: str,
    token_label: str,
    token_value: str,
    expiry_note: str,
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Build colorful HTML email for verification links, password recovery, or organization invitations."""
    safe_url = escape(action_url)
    body_html = f"""
<p style="margin:0 0 12px 0;">Hello <strong style="color:#182B55;">{escape(full_name)}</strong>,</p>
<p style="margin:0 0 16px 0;">{escape(intro_text)}</p>
<div style="margin:18px 0;text-align:center;">
  <a href="{safe_url}" style="display:inline-block;padding:12px 24px;border-radius:12px;background:linear-gradient(135deg,#182B55,#5B3E96);color:#FFFFFF;font-weight:700;font-size:14px;text-decoration:none;">
    {escape(button_label)}
  </a>
</div>
{_kv_table([(token_label, token_value, True), ("Validity", expiry_note, False)])}
<p style="margin:12px 0 0 0;font-size:12px;color:#5A6175;word-break:break-all;">
  Direct link: <a href="{safe_url}" style="color:#5B3E96;">{safe_url}</a>
</p>
"""
    return render_mindspace_email_html(
        heading=heading,
        body_html=body_html,
        sender_email=sender_email,
        support_phone=support_phone,
    )


def build_session_notice_email_html(
    *,
    heading: str,
    greeting_name: str,
    summary_text: str,
    details: Iterable[Tuple[str, str, bool]],
    cta_label: Optional[str] = None,
    cta_url: Optional[str] = None,
    sender_email: str = "work64994@gmail.com",
    support_phone: str = "+91 7262039577",
) -> str:
    """Build colorful HTML email for counseling confirmations, Google Meet links, or support messages."""
    cta_html = (
        f'<div style="margin:18px 0;text-align:center;">'
        f'<a href="{escape(cta_url)}" style="display:inline-block;padding:12px 22px;border-radius:12px;'
        f'background:linear-gradient(135deg,#182B55,#4E9F6E);color:#FFFFFF;font-weight:700;font-size:14px;text-decoration:none;">'
        f'{escape(cta_label)}</a></div>'
        if cta_label and cta_url
        else ""
    )
    body_html = f"""
<p style="margin:0 0 12px 0;">Hello <strong style="color:#182B55;">{escape(greeting_name)}</strong>,</p>
<p style="margin:0 0 14px 0;">{escape(summary_text)}</p>
{_kv_table(details)}
{cta_html}
"""
    return render_mindspace_email_html(
        heading=heading,
        body_html=body_html,
        accent_gradient="linear-gradient(135deg, #182B55 0%, #3E6B89 55%, #5B3E96 100%)",
        sender_email=sender_email,
        support_phone=support_phone,
    )
