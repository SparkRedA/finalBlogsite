
import secrets

from flask import Flask, render_template, request, redirect, url_for, flash, abort

from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user
)

from sqlalchemy import text
from model import db, Users, Posts, Comments

app = Flask(__name__)

app.config["SECRET_KEY"] = secrets.token_hex(32)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///blog.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# Create and Update Database

with app.app_context():
    db.create_all()

    columns = db.session.execute(
        text("PRAGMA table_info(users)")
    ).fetchall()

    column_names = [column[1] for column in columns]

    if "password_hash" not in column_names:

        db.session.execute(
            text(
                "ALTER TABLE users "
                "ADD COLUMN password_hash VARCHAR(255)"
            )
        )

        db.session.commit()


# Load User

@login_manager.user_loader
def load_user(user_id):
    user = db.session.get(Users, int(user_id))

    if user and user.password_hash:
        return user

    return None


# Home Page

@app.route("/")
def index():

    posts = Posts.query.order_by(
        Posts.id.desc()
    ).all()

    return render_template("index.html", posts=posts)


# Register

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if not username or not password:
            flash("All fields are required.")
            return redirect(url_for("register"))

        if len(username) > 100:
            flash("Username is too long.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must be at least 8 characters.")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        existing_user = Users.query.filter_by(
            username=username
        ).first()

        if existing_user:
            flash("Username already exists.")
            return redirect(url_for("register"))

        user = Users(username=username)

        user.set_password(password)

        db.session.add(user)
        db.session.commit()

        flash("Account created successfully!")

        return redirect(url_for("login"))

    return render_template("register.html")


# Login

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        user = Users.query.filter_by(
            username=username
        ).first()

        if user and user.check_password(password):

            login_user(user)

            flash("You have successfully logged in!")

            return redirect(url_for("index"))

        flash("Incorrect username or password.")

    return render_template("login.html")


# Logout

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.")

    return redirect(url_for("login"))


# Add Post

@app.route("/add_post", methods=["GET", "POST"])
@login_required
def add_post():

    if request.method == "POST":

        title = request.form["title"].strip()
        content = request.form["content"].strip()

        if not title or not content:
            flash("All fields are required.")
            return redirect(url_for("add_post"))

        if len(title) > 150:
            flash("Title is too long.")
            return redirect(url_for("add_post"))

        post = Posts(
            title=title,
            content=content,
            user_id=current_user.id
        )

        db.session.add(post)
        db.session.commit()

        return redirect(url_for("index"))

    return render_template("add_post.html")


# Edit Post

@app.route("/edit_post/<int:id>", methods=["GET", "POST"])
@login_required
def edit_post(id):

    post = Posts.query.get_or_404(id)

    if post.user_id != current_user.id:
        abort(403)

    if request.method == "POST":

        title = request.form["title"].strip()
        content = request.form["content"].strip()

        if not title or not content:
            flash("All fields are required.")
            return redirect(url_for("edit_post", id=id))

        if len(title) > 150:
            flash("Title is too long.")
            return redirect(url_for("edit_post", id=id))

        post.title = title
        post.content = content

        db.session.commit()

        return redirect(url_for("index"))

    return render_template("edit_post.html", post=post)


# Delete Post

@app.route("/delete_post/<int:id>", methods=["POST"])
@login_required
def delete_post(id):

    post = Posts.query.get_or_404(id)

    if post.user_id != current_user.id:
        abort(403)

    db.session.delete(post)
    db.session.commit()

    return redirect(url_for("index"))


# Add Comment

@app.route("/add_comment/<int:id>", methods=["POST"])
@login_required
def add_comment(id):

    post = Posts.query.get_or_404(id)

    content = request.form["content"].strip()

    if not content:
        flash("Comment cannot be empty.")
        return redirect(url_for("index"))

    comment = Comments(
        content=content,
        user_id=current_user.id,
        post_id=post.id
    )

    db.session.add(comment)
    db.session.commit()

    return redirect(url_for("index"))


# Edit Comment

@app.route("/edit_comment/<int:id>", methods=["GET", "POST"])
@login_required
def edit_comment(id):

    comment = Comments.query.get_or_404(id)

    if comment.user_id != current_user.id:
        abort(403)

    if request.method == "POST":

        content = request.form["content"].strip()

        if not content:
            flash("Comment cannot be empty.")
            return redirect(url_for("edit_comment", id=id))

        comment.content = content

        db.session.commit()

        return redirect(url_for("index"))

    return render_template(
        "edit_comment.html",
        comment=comment
    )


# Delete Comment

@app.route("/delete_comment/<int:id>", methods=["POST"])
@login_required
def delete_comment(id):

    comment = Comments.query.get_or_404(id)

    if comment.user_id != current_user.id:
        abort(403)

    db.session.delete(comment)
    db.session.commit()

    return redirect(url_for("index"))


# Display Users

@app.route("/users")
@login_required
def users():

    all_users = Users.query.all()

    return render_template(
        "users.html",
        users=all_users
    )


# Edit User

@app.route("/edit_user/<int:id>", methods=["GET", "POST"])
@login_required
def edit_user(id):

    user = Users.query.get_or_404(id)

    if user.id != current_user.id:
        abort(403)

    if request.method == "POST":

        username = request.form["username"].strip()

        if not username or len(username) > 100:
            flash("Enter a valid username.")
            return redirect(url_for("edit_user", id=id))

        existing_user = Users.query.filter_by(
            username=username
        ).first()

        if existing_user and existing_user.id != user.id:
            flash("Username already exists.")
            return redirect(url_for("edit_user", id=id))

        user.username = username

        db.session.commit()

        flash("Username updated.")

        return redirect(url_for("users"))

    return render_template("edit_users.html", user=user)


# Delete User

@app.route("/delete_user/<int:id>", methods=["POST"])
@login_required
def delete_user(id):

    user = Users.query.get_or_404(id)

    if user.id != current_user.id:
        abort(403)

    logout_user()

    db.session.delete(user)
    db.session.commit()

    flash("Your account has been deleted.")

    return redirect(url_for("register"))


# Portfolio Page

@app.route("/portfolio")
def portfolio():

    return render_template("portfolio.html")


# Run Application

if __name__ == "__main__":
    app.run(debug=True)
