from flask import url_for
from sqlalchemy import func, select

from flask_tech_blog import db
from flask_tech_blog.main.sidebar import suggested_authors
from flask_tech_blog.models import Post, User, as_utc, followers_table

TOP_AUTHORS = 4
NEWEST_POSTS = 3


def _scalar(stmt):
    return db.session.execute(stmt).scalar_one()


def community_overview() -> dict:
    top_authors = suggested_authors(None, limit=TOP_AUTHORS)
    for row in top_authors:
        row["follower_count"] = row["user"].follower_count()
    newest = Post.query.order_by(Post.date_created.desc()).limit(NEWEST_POSTS).all()
    return {
        "members": _scalar(select(func.count(User.id))),
        # Same rule as the sidebar's guest card: an author has written a post.
        "authors": _scalar(select(func.count(func.distinct(Post.user_id)))),
        "posts": _scalar(select(func.count(Post.id))),
        "follows": _scalar(select(func.count()).select_from(followers_table)),
        # None when there are no posts yet.
        "since": as_utc(_scalar(select(func.min(Post.date_created)))),
        "top_authors": top_authors,
        "newest_posts": newest,
    }


def followed_among(user, authors: list[dict]) -> set[int]:
    """Ids of the given authors that user already follows (one query)."""
    if not user.is_authenticated or not authors:
        return set()
    stmt = select(followers_table.c.followed_id).where(
        followers_table.c.follower_id == user.id,
        followers_table.c.followed_id.in_([row["user"].id for row in authors]),
    )
    return set(db.session.scalars(stmt))


def getting_started(user) -> list[dict]:
    # For a guest nothing is done yet; for a user each step checks itself.
    logged_in = user.is_authenticated
    return [
        {
            "title": "Create your account",
            "text": "Pick a username and an email address. It takes a minute.",
            "url": url_for("users.register"),
            "action": "Sign up",
            "done": logged_in,
        },
        {
            "title": "Write your first post",
            "text": "Share a tutorial, a research note or a question to discuss.",
            "url": url_for("posts.new_post"),
            "action": "Write a post",
            "done": logged_in and user.post_count() > 0,
        },
        {
            "title": "Follow authors",
            "text": "Follow people whose work you like: their posts lead your sidebar.",
            "url": url_for("main.about", _anchor="community"),
            "action": "Find authors",
            "done": logged_in and user.following_count() > 0,
        },
    ]
