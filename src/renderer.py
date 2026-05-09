"""
renderer.py — Jinja2 + Markdown email template renderer
Converts template strings with {{variables}} into personalized subject + HTML body.
"""

from jinja2 import Environment, BaseLoader, StrictUndefined, UndefinedError
import markdown
import logging

logger = logging.getLogger(__name__)

# Jinja2 environment — strict so missing vars raise errors immediately
_env = Environment(
    loader=BaseLoader(),
    autoescape=True,
    undefined=StrictUndefined,
    variable_start_string="{{",
    variable_end_string="}}",
)

UNSUBSCRIBE_FOOTER = """
<hr style="border:none;border-top:1px solid #e0e0e0;margin:24px 0;">
<div style="font-size:11px;color:#9e9e9e;text-align:center;">
  You received this email because you are subscribed to our notifications.<br>
  Reply <strong>STOP</strong> to unsubscribe.
</div>
"""

HTML_WRAPPER = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background:#f5f5f5; margin:0; padding:0; }}
    .container {{ max-width:600px; margin:32px auto; background:#ffffff;
                  border-radius:8px; box-shadow:0 2px 8px rgba(0,0,0,0.08);
                  padding:40px 48px; }}
    h1,h2,h3 {{ color:#1a1a2e; }}
    p {{ color:#444; line-height:1.7; }}
    strong {{ color:#1a1a2e; }}
    ul {{ color:#444; }}
    code {{ background:#f0f4ff; padding:2px 6px; border-radius:4px; font-size:13px; }}
  </style>
</head>
<body>
  <div class="container">
    {body}
    {footer}
  </div>
</body>
</html>
"""


def render_email(subject_tmpl: str, body_md_tmpl: str, context: dict) -> tuple[str, str]:
    """
    Render subject and HTML body from Jinja2 templates + context dict.

    Args:
        subject_tmpl: Subject line template string, e.g. "Hello {{name}}"
        body_md_tmpl: Markdown body template string with {{vars}}
        context: Dict of variables, e.g. {"name": "Arjun", "reminder_title": "Standup"}

    Returns:
        (rendered_subject, rendered_html_body)

    Raises:
        KeyError / UndefinedError if a required variable is missing from context.
    """
    try:
        rendered_subject = _env.from_string(subject_tmpl).render(**context)
        rendered_body_md = _env.from_string(body_md_tmpl).render(**context)
    except UndefinedError as e:
        logger.error(f"[Renderer] Missing template variable: {e}")
        raise

    # Convert markdown → HTML
    body_html = markdown.markdown(rendered_body_md, extensions=["extra", "nl2br"])

    # Wrap in full HTML email layout
    full_html = HTML_WRAPPER.format(body=body_html, footer=UNSUBSCRIBE_FOOTER)

    return rendered_subject, full_html


def preview_text(body_md_tmpl: str, context: dict, max_chars: int = 120) -> str:
    """Generate a plain-text preview snippet from the rendered markdown."""
    try:
        rendered_md = _env.from_string(body_md_tmpl).render(**context)
        # Strip markdown markers for plain preview
        plain = rendered_md.replace("**", "").replace("*", "").replace("#", "").strip()
        return plain[:max_chars] + ("..." if len(plain) > max_chars else "")
    except Exception:
        return ""
