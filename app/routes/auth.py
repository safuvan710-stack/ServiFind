import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from ..models import db, User, Category, ProviderProfile
from ..auth_utils import current_user, dashboard_for

bp = Blueprint("auth", __name__)

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@bp.route("/register", methods=["GET", "POST"])
def register():
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        f = request.form
        role = f.get("role", "customer")
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        phone = f.get("phone", "").strip()
        password = f.get("password", "")
        city = f.get("city", "").strip()

        errors = []
        if role not in ("customer", "provider"):
            errors.append("Invalid account type.")
        if len(name) < 2:
            errors.append("Please enter your name.")
        if not EMAIL_RE.match(email):
            errors.append("Please enter a valid email address.")
        if len(password) < 6:
            errors.append("Password must be at least 6 characters.")
        if not re.fullmatch(r"\d{10}", phone):
            errors.append("Phone number must be 10 digits.")
        if not city:
            errors.append("Please enter your city.")
        if User.query.filter_by(email=email).first():
            errors.append("An account with this email already exists.")
        if role == "provider" and not f.get("category_id"):
            errors.append("Please choose your service category.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("auth/register.html", categories=categories, form=f)

        user = User(name=name, email=email, phone=phone, role=role, city=city)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        if role == "provider":
            profile = ProviderProfile(
                user_id=user.id,
                category_id=int(f["category_id"]),
                business_name=f.get("business_name", "").strip() or name,
                city=city,
                area=f.get("area", "").strip(),
                charge=float(f.get("charge") or 0),
                experience_years=int(f.get("experience_years") or 0),
                description=f.get("description", "").strip(),
            )
            db.session.add(profile)

        db.session.commit()
        flash("Registration successful. Please log in."
              + (" Your provider profile will be visible as 'Verified' after admin approval."
                 if role == "provider" else ""), "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", categories=categories, form={})


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(dashboard_for(current_user()))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if not user.is_active:
                flash("Your account has been deactivated. Contact the administrator.", "danger")
                return render_template("auth/login.html")
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name}!", "success")
            return redirect(dashboard_for(user))
        flash("Invalid email or password.", "danger")
    return render_template("auth/login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.home"))
