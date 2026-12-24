from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from sqlalchemy import func
from ..models import db, User, Category, ProviderProfile, Booking
from ..auth_utils import role_required, current_user

bp = Blueprint("admin", __name__)


@bp.route("/dashboard")
@role_required("admin")
def dashboard():
    stats = {
        "customers": User.query.filter_by(role="customer").count(),
        "providers": ProviderProfile.query.count(),
        "unverified": ProviderProfile.query.filter_by(is_verified=False).count(),
        "bookings": Booking.query.count(),
        "pending": Booking.query.filter_by(status="pending").count(),
    }
    recent = Booking.query.order_by(Booking.created_at.desc()).limit(8).all()
    return render_template("admin/dashboard.html", stats=stats, recent=recent)


# ---------- Users --------------------------------------------------------
@bp.route("/users")
@role_required("admin")
def users():
    role = request.args.get("role", "")
    query = User.query.filter(User.role != "admin")
    if role in ("customer", "provider"):
        query = query.filter_by(role=role)
    return render_template("admin/users.html", users=query.order_by(User.created_at.desc()).all(), role=role)


# ---------- Providers ----------------------------------------------------
@bp.route("/providers")
@role_required("admin")
def providers():
    items = ProviderProfile.query.order_by(ProviderProfile.is_verified, ProviderProfile.created_at.desc()).all()
    return render_template("admin/providers.html", providers=items)


@bp.route("/providers/<int:provider_id>/verify", methods=["POST"])
@role_required("admin")
def verify_provider(provider_id):
    provider = db.session.get(ProviderProfile, provider_id)
    if not provider:
        abort(404)
    provider.is_verified = not provider.is_verified
    db.session.commit()
    flash(f"{provider.business_name} is now {'verified' if provider.is_verified else 'unverified'}.", "success")
    return redirect(url_for("admin.providers"))


# ---------- Categories ---------------------------------------------------
@bp.route("/categories", methods=["GET", "POST"])
@role_required("admin")
def categories():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        desc = request.form.get("description", "").strip()
        icon = request.form.get("icon", "").strip() or "bi-tools"
        if not name:
            flash("Category name is required.", "danger")
        elif Category.query.filter(func.lower(Category.name) == name.lower()).first():
            flash("That category already exists.", "warning")
        else:
            db.session.add(Category(name=name, description=desc, icon=icon))
            db.session.commit()
            flash("Category added.", "success")
        return redirect(url_for("admin.categories"))
    items = Category.query.order_by(Category.name).all()
    usage = {c.id: ProviderProfile.query.filter_by(category_id=c.id).count() for c in items}
    return render_template("admin/categories.html", categories=items, usage=usage)


@bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@role_required("admin")
def delete_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        abort(404)
    if ProviderProfile.query.filter_by(category_id=cat.id).count() or Booking.query.filter_by(category_id=cat.id).count():
        flash("Cannot delete a category that is used by providers or bookings.", "warning")
    else:
        db.session.delete(cat)
        db.session.commit()
        flash("Category deleted.", "info")
    return redirect(url_for("admin.categories"))
