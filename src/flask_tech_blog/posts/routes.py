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
from flask_login import current_user, login_required

from flask_tech_blog import db
from flask_tech_blog.constants import HOME, RECENTLY_VIEWED, RECENTLY_VIEWED_MAX
from flask_tech_blog.models import Post
from flask_tech_blog.posts.forms import PostForm

posts = Blueprint("posts", __name__)


@posts.route("/post/new", methods=["POST", "GET"])
@login_required
def new_post():
    form = PostForm()
    if form.validate_on_submit():
        post = Post(
            title=form.title.data, content=form.content.data, author=current_user
        )
        db.session.add(post)
        db.session.commit()
        flash("Your post has be created!", "success")
        return redirect(url_for(HOME))
    return render_template(
        "create_post.html", title="New Post", form=form, legend="New Post"
    )


@posts.route("/post/<int:post_id>")
def post(post_id: int):
    post = Post.query.get_or_404(post_id)
    # Move this post to the front of the visitor's history. One extra id is kept
    # because the sidebar hides the post being read, and should still list
    # RECENTLY_VIEWED_MAX others. Reassigning (not mutating) marks the session dirty.
    earlier = [i for i in session.get(RECENTLY_VIEWED, []) if i != post.id]
    session[RECENTLY_VIEWED] = [post.id, *earlier][: RECENTLY_VIEWED_MAX + 1]
    return render_template("post.html", title=post.title, post=post)


@posts.route("/post/<int:post_id>/update", methods=["POST", "GET"])
@login_required
def update_post(post_id: int):
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        abort(403)
    form = PostForm()
    if form.validate_on_submit():
        post.title = form.title.data
        post.content = form.content.data
        db.session.commit()
        flash("Your post has been updated!", "success")
        return redirect(url_for("posts.post", post_id=post.id))
    elif request.method == "GET":
        form.title.data = post.title
        form.content.data = post.content
    return render_template(
        "create_post.html", title=post.title, form=form, legend="Update Post"
    )


@posts.route("/post/<int:post_id>/delete", methods=["POST"])
@login_required
def delete_post(post_id: int):
    post = Post.query.get_or_404(post_id)
    if post.author != current_user:
        abort(403)
    db.session.delete(post)
    db.session.commit()
    flash("Your post has been deleted!", "success")
    return redirect(url_for(HOME))
