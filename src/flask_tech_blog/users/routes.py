from datetime import timedelta

from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user

from flask_tech_blog import bcrypt, db
from flask_tech_blog.constants import HOME, RECENTLY_VIEWED, VISIT_SINCE
from flask_tech_blog.models import Post, User, as_utc, utc_now
from flask_tech_blog.users.forms import (
    FollowForm,
    LoginForm,
    RegistrationForm,
    RequestResetForm,
    ResetPasswordForm,
    UpdateAccountForm,
)
from flask_tech_blog.users.utils import safe_next, save_picture, send_reset_email

users = Blueprint("users", __name__)

# How stale last_seen may get before a request writes a fresh one.
LAST_SEEN_THROTTLE = timedelta(minutes=5)


@users.before_app_request
def track_last_seen() -> None:
    if request.endpoint == "static" or not current_user.is_authenticated:
        return
    last_seen = as_utc(current_user.last_seen)
    # First request of this browser session: remember when the previous visit
    # ended, so the sidebar can count the posts published since then.
    if VISIT_SINCE not in session:
        session[VISIT_SINCE] = last_seen.isoformat() if last_seen else None
    now = utc_now()
    if last_seen is None or now - last_seen > LAST_SEEN_THROTTLE:
        current_user.last_seen = now
        db.session.commit()


@users.route("/register", methods=["POST", "GET"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for(HOME))
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode(
            "utf-8"
        )
        user = User(
            username=form.username.data, email=form.email.data, password=hashed_password
        )
        db.session.add(user)
        db.session.commit()
        flash(f"Account created for { form.username.data }!", "success")
        return redirect(url_for(HOME))
    return render_template("register.html", title="Register", form=form)


@users.route("/login", methods=["POST", "GET"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for(HOME))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user and bcrypt.check_password_hash(user.password, form.password.data):
            login_user(user, remember=form.remember.data)
            # Start a fresh visit for this user (see track_last_seen).
            session.pop(VISIT_SINCE, None)
            next_page = request.args.get("next")
            # flash("Login Successful. You have been logged in!", "success")
            return redirect(next_page) if next_page else redirect(url_for(HOME))
        else:
            flash("Login Unsuccessful. Please check email and password.", "danger")
    return render_template("login.html", title="Login", form=form)


@users.route("/logout")
def logout():
    logout_user()
    # Don't leave this user's reading history to whoever uses the browser next.
    session.pop(VISIT_SINCE, None)
    session.pop(RECENTLY_VIEWED, None)
    return redirect(url_for(HOME))


@users.route("/account", methods=["POST", "GET"])
@login_required
def account():
    form = UpdateAccountForm()
    if form.validate_on_submit():
        if form.picture.data:
            picture_file = save_picture(form.picture.data)
            current_user.image_file = picture_file
        current_user.username = form.username.data
        current_user.email = form.email.data
        db.session.commit()
        flash("Your account has been updated successfully!", "success")
        return redirect(url_for("users.account"))
    elif request.method == "GET":
        form.username.data = current_user.username
        form.email.data = current_user.email
    image_file = url_for("static", filename="profile_images/" + current_user.image_file)
    return render_template(
        "account.html", title="Account", image_file=image_file, form=form
    )


@users.route("/user/<string:username>")
def user_posts(username: str):
    page = request.args.get("page", 1, type=int)
    user = User.query.filter_by(username=username).first_or_404()
    posts = (
        Post.query.filter_by(author=user)
        .order_by(Post.date_created.desc())
        .paginate(page=page, per_page=5)
    )
    logged_in = current_user.is_authenticated
    return render_template(
        "user_posts.html",
        posts=posts,
        user=user,
        # Guests get a "Log in to follow" link instead of the form.
        form=FollowForm() if logged_in else None,
        is_following=logged_in and current_user.is_following(user),
    )


@users.route("/user/<string:username>/follow", methods=["POST"])
@login_required
def follow(username: str):
    return _set_following(username, follow=True)


@users.route("/user/<string:username>/unfollow", methods=["POST"])
@login_required
def unfollow(username: str):
    return _set_following(username, follow=False)


def _set_following(username: str, follow: bool):
    form = FollowForm()
    if not form.validate_on_submit():
        # Missing or bad CSRF token.
        abort(400)
    user = User.query.filter_by(username=username).first_or_404()
    if user.id == current_user.id:
        flash("You cannot follow yourself.", "warning")
    elif follow:
        current_user.follow(user)
        db.session.commit()
        flash(f"You are now following {user.username}.", "success")
    else:
        current_user.unfollow(user)
        db.session.commit()
        flash(f"You have unfollowed {user.username}.", "info")
    back = safe_next(form.next.data)
    return redirect(back or url_for("users.user_posts", username=user.username))


@users.route("/reset_password", methods=["POST", "GET"])
def reset_request():
    if current_user.is_authenticated:
        return redirect(url_for(HOME))
    form = RequestResetForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data).first()
        if user:
            send_reset_email(user)
        # Same response whether or not the account exists, so the form
        # can't be used to discover which emails are registered.
        flash(
            "If an account with that email exists, an email has been sent "
            "with instructions to reset your password.",
            "info",
        )
        return redirect(url_for("users.login"))
    return render_template("reset_request.html", title="Reset Password", form=form)


@users.route("/reset_password/<token>", methods=["POST", "GET"])
def reset_token(token: str):
    if current_user.is_authenticated:
        return redirect(url_for(HOME))
    user = User.verify_reset_token(token)
    if not user:
        flash(
            "That reset link is invalid, has expired, or has already been used.",
            "warning",
        )
        return redirect(url_for("users.reset_request"))
    form = ResetPasswordForm()
    if form.validate_on_submit():
        hashed_password = bcrypt.generate_password_hash(form.password.data).decode(
            "utf-8"
        )
        user.password = hashed_password
        db.session.commit()
        flash("Your password has been updated! You are now able to log in.", "success")
        return redirect(url_for("users.login"))
    return render_template("reset_token.html", title="Reset Password", form=form)
