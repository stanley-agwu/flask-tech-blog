import calendar
from collections import Counter
from datetime import UTC, datetime

from flask import request, session
from flask_login import current_user
from sqlalchemy import func, select

from flask_tech_blog import db
from flask_tech_blog.constants import RECENTLY_VIEWED, RECENTLY_VIEWED_MAX, VISIT_SINCE
from flask_tech_blog.models import Post, User, as_utc, followers_table
from flask_tech_blog.users.forms import FollowForm

# Rows shown in each list section.
SIDEBAR_LIMIT = 5


def build_sidebar() -> dict:
    user = current_user._get_current_object() if current_user.is_authenticated else None
    return {
        "dashboard": _dashboard(user),
        "latest": _latest_posts(user),
        "authors": suggested_authors(user),
        "recently_viewed": _recently_viewed(),
        "calendar": _calendar(user),
        "follow_form": FollowForm(formdata=None) if user else None,
    }


def _dashboard(user: User | None) -> dict:
    if user is None:
        return {
            "post_count": db.session.execute(select(func.count(Post.id))).scalar_one(),
            "author_count": db.session.execute(
                select(func.count(func.distinct(Post.user_id)))
            ).scalar_one(),
        }

    new_posts = 0
    since = _visit_since()
    if since is not None:
        new_posts = Post.query.filter(
            Post.date_created > since, Post.user_id != user.id
        ).count()
    return {
        "post_count": user.post_count(),
        "follower_count": user.follower_count(),
        "following_count": user.following_count(),
        "member_since": as_utc(user.date_joined),
        "new_posts": new_posts,
    }


def _visit_since() -> datetime | None:
    value = session.get(VISIT_SINCE)
    if not value:
        return None
    try:
        return as_utc(datetime.fromisoformat(value))
    except TypeError, ValueError:
        return None


def _latest_posts(user: User | None) -> dict:
    newest_first = Post.date_created.desc()
    if user is not None:
        followed_posts = (
            Post.query.join(
                followers_table, followers_table.c.followed_id == Post.user_id
            )
            .filter(followers_table.c.follower_id == user.id)
            .order_by(newest_first)
            .limit(SIDEBAR_LIMIT)
            .all()
        )
        if followed_posts:
            return {"posts": followed_posts, "personal": True}
    # Guests, and users who follow nobody (or whose follows haven't posted).
    posts = Post.query.order_by(newest_first).limit(SIDEBAR_LIMIT).all()
    return {"posts": posts, "personal": False}


def suggested_authors(user: User | None, limit: int = SIDEBAR_LIMIT) -> list[dict]:
    # Authors ranked by how much they've written; users with no posts are left out.
    # With a user: minus themselves and whoever they already follow. Also used by
    # the About page (main/about.py) for its top contributors.
    post_count = func.count(Post.id).label("post_count")
    stmt = (
        select(User, post_count)
        .join(Post, Post.user_id == User.id)
        .group_by(User.id)
        .order_by(post_count.desc(), User.username)
    )
    if user is not None:
        already_followed = select(followers_table.c.followed_id).where(
            followers_table.c.follower_id == user.id
        )
        stmt = stmt.where(User.id != user.id, User.id.not_in(already_followed))
    rows = db.session.execute(stmt.limit(limit)).all()
    return [{"user": author, "post_count": count} for author, count in rows]


def _recently_viewed() -> list[Post]:
    # The post being read right now isn't "recent": leave it out of the list.
    current_post_id = (request.view_args or {}).get("post_id")
    ids = [
        post_id
        for post_id in session.get(RECENTLY_VIEWED, [])
        if isinstance(post_id, int) and post_id != current_post_id
    ][:RECENTLY_VIEWED_MAX]
    if not ids:
        return []
    by_id = {post.id: post for post in Post.query.filter(Post.id.in_(ids))}
    # Keep the session's most-recent-first order; deleted posts drop out.
    return [by_id[post_id] for post_id in ids if post_id in by_id]


def _calendar(user: User | None) -> dict:
    now = datetime.now(UTC)
    year, month = now.year, now.month
    month_start = datetime(year, month, 1, tzinfo=UTC)
    next_month_start = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=UTC)

    stmt = select(Post.date_created).where(
        Post.date_created >= month_start, Post.date_created < next_month_start
    )
    if user is not None:
        stmt = stmt.where(Post.user_id == user.id)
    posts_per_day = Counter(created.day for created in db.session.scalars(stmt))

    return {
        "title": now.strftime("%B %Y"),
        "weekdays": [calendar.day_abbr[day][:2] for day in range(7)],
        # Weeks start on Monday; days outside the month are 0.
        "weeks": calendar.Calendar(firstweekday=0).monthdayscalendar(year, month),
        "posts_per_day": posts_per_day,
        "today": now.day,
        "active_days": len(posts_per_day),
        "total_posts": sum(posts_per_day.values()),
    }
