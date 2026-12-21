import os
import secrets
from urllib.parse import urlsplit

from flask import current_app, url_for
from flask_mail import Message
from PIL import Image

from flask_tech_blog import mail
from flask_tech_blog.models import User


def save_picture(form_picture):
    random_hex = secrets.token_hex(8)
    _, file_ext = os.path.splitext(form_picture.filename)
    filename = random_hex + file_ext
    picture_path = os.path.join(
        current_app.root_path, "static/profile_images", filename
    )
    output_size = (125, 125)
    resized_image = Image.open(form_picture)
    resized_image.thumbnail(output_size)
    resized_image.save(picture_path)
    return filename


def safe_next(target: str | None) -> str | None:
    """Return target if it is a path on this site, else None.

    Guards redirects that take a user-supplied "next" URL, so a crafted link
    can't bounce users to another site (an open redirect).
    """
    # "//good.com" and "/\good.com" are protocol-relative: browsers treat them
    # as another host, so only a single leading "/" and no backslash will do.
    if not target or not target.startswith("/") or target.startswith("//"):
        return None
    if "\\" in target:
        return None
    parts = urlsplit(target)
    if parts.scheme or parts.netloc:
        return None
    return target


def send_reset_email(user: User):
    token = user.get_reset_token()
    # Sender comes from MAIL_DEFAULT_SENDER (the authenticated Gmail account).
    msg = Message("Password Reset Request", recipients=[user.email])
    msg.body = f"""To reset your password, visit the following link:
{url_for('users.reset_token', token=token, _external=True)}

If you did not make this request, then simply ignore this email and no changes will be made.
"""
    mail.send(msg)
