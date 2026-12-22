from flask import Blueprint, render_template, request
from flask_login import current_user

from flask_tech_blog.main.about import (
    community_overview,
    followed_among,
    getting_started,
)
from flask_tech_blog.main.sidebar import build_sidebar
from flask_tech_blog.models import RESET_TOKEN_MAX_AGE_SECONDS, Post
from flask_tech_blog.users.forms import FollowForm

main = Blueprint("main", __name__)


@main.app_context_processor
def inject_sidebar() -> dict:
    # The function itself, not its result: templates call sidebar(), so pages
    # that don't render the sidebar (the 500 page) run none of its queries.
    return {"sidebar": build_sidebar}


@main.route("/")
@main.route("/home")
def home():
    page = request.args.get("page", 1, type=int)
    posts = Post.query.order_by(Post.date_created.desc()).paginate(
        page=page, per_page=5
    )
    return render_template("home.html", posts=posts)


@main.route("/about")
def about():
    community = community_overview()
    logged_in = current_user.is_authenticated
    return render_template(
        "about.html",
        title="About",
        community=community,
        steps=getting_started(current_user),
        # Guests get no Follow buttons, so no form (and no CSRF session cookie).
        follow_form=FollowForm() if logged_in else None,
        following=followed_among(current_user, community["top_authors"]),
        # The FAQ quotes this, so it stays right if the token lifetime changes.
        reset_minutes=RESET_TOKEN_MAX_AGE_SECONDS // 60,
    )
