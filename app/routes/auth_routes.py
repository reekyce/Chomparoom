
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from app.services.auth_service import (
    authenticate_user,
    create_user
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth"
)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not username or not password:
            flash("Please enter your username and password.", "warning")
            return redirect(url_for("auth.login"))

        user = authenticate_user(username, password)

        if user:
            login_user(user)
            flash("Welcome back!", "success")

            next_page = request.args.get("next")

            if next_page and next_page.startswith("/") and not next_page.startswith("//"):
                return redirect(next_page)

            return redirect(url_for("dashboard.index"))

        flash("Invalid username or password.", "danger")

    return render_template("auth/login.html")



@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():

    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all([full_name, username, email, password, confirm_password]):
            flash("Please complete all fields.", "warning")
            return render_template("auth/signup.html")

        if password != confirm_password:
            flash("Passwords do not match.", "danger")
            return render_template("auth/signup.html")

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "warning")
            return render_template("auth/signup.html")

        # Public registration can only create Operator accounts.
        user, message = create_user(
            username=username,
            email=email,
            full_name=full_name,
            password=password,
            role="Operator"
        )

        if user:
            flash("Registration successful! You can now log in.", "success")
            return redirect(url_for("auth.login"))

        flash(message, "danger")

    return render_template("auth/signup.html")


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("auth.login"))
