from flask import Blueprint, render_template

from flask_tech_blog import db

errors = Blueprint("errors", __name__)


@errors.app_errorhandler(404)
def error_404(error):
    return render_template("errors/404.html", title="Page Not Found"), 404


@errors.app_errorhandler(403)
def error_403(error):
    return render_template("errors/403.html", title="Access Denied"), 403


@errors.app_errorhandler(500)
def error_500(error):
    # If the error was a failed DB write, the session refuses further queries until
    # rolled back. The page needs one (layout.html loads current_user), so without
    # this the error page itself crashes and Flask shows its bare fallback instead.
    db.session.rollback()
    return render_template("errors/500.html", title="Server Error"), 500
