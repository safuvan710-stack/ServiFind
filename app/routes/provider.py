from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from ..models import db, Booking, Category, Review
from ..auth_utils import role_required, current_user

bp = Blueprint("provider", __name__)


def _profile():
    profile = current_user().provider_profile
    if not profile:
        abort(404)
    return profile


@bp.route("/dashboard")
@role_required("provider")
def dashboard():
    profile = _profile()
    bookings = (Booking.query.filter_by(provider_id=profile.id)
                .order_by(Booking.created_at.desc()).all())
    counts = {s: sum(1 for b in bookings if b.status == s)
              for s in ("pending", "accepted", "completed", "rejected", "cancelled")}
    reviews = (Review.query.filter_by(provider_id=profile.id)
               .order_by(Review.created_at.desc()).limit(5).all())
    return render_template("provider/dashboard.html", profile=profile, bookings=bookings,
                           counts=counts, reviews=reviews)


@bp.route("/profile", methods=["GET", "POST"])
@role_required("provider")
def profile():
    profile = _profile()
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        f = request.form
        try:
            charge = float(f.get("charge") or 0)
            experience = int(f.get("experience_years") or 0)
        except ValueError:
            flash("Charge and experience must be numbers.", "danger")
            return render_template("provider/profile.html", profile=profile, categories=categories)
        if charge < 0 or experience < 0:
            flash("Charge and experience cannot be negative.", "danger")
            return render_template("provider/profile.html", profile=profile, categories=categories)

        profile.business_name = f.get("business_name", "").strip() or current_user().name
        profile.category_id = int(f.get("category_id"))
        profile.description = f.get("description", "").strip()
        profile.experience_years = experience
        profile.charge = charge
        profile.charge_type = f.get("charge_type", "per visit")
        profile.city = f.get("city", "").strip() or profile.city
        profile.area = f.get("area", "").strip()
        current_user().phone = f.get("phone", "").strip() or current_user().phone
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("provider.dashboard"))
    return render_template("provider/profile.html", profile=profile, categories=categories)


@bp.route("/availability", methods=["POST"])
@role_required("provider")
def toggle_availability():
    profile = _profile()
    profile.is_available = not profile.is_available
    db.session.commit()
    flash("You are now marked as " + ("available." if profile.is_available else "unavailable."), "info")
    return redirect(url_for("provider.dashboard"))


@bp.route("/booking/<int:booking_id>/<action>", methods=["POST"])
@role_required("provider")
def update_booking(booking_id, action):
    profile = _profile()
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.provider_id != profile.id:
        abort(404)

    transitions = {
        "accept": ("pending", "accepted"),
        "reject": ("pending", "rejected"),
        "complete": ("accepted", "completed"),
    }
    if action not in transitions:
        abort(404)
    required, new_status = transitions[action]
    if booking.status != required:
        flash(f"Cannot {action} a booking that is {booking.status}.", "warning")
    else:
        booking.status = new_status
        db.session.commit()
        flash(f"Booking #{booking.id} marked as {new_status}.", "success")
    return redirect(url_for("provider.dashboard"))


@bp.route("/reviews")
@role_required("provider")
def reviews():
    profile = _profile()
    items = (Review.query.filter_by(provider_id=profile.id)
             .order_by(Review.created_at.desc()).all())
    return render_template("provider/reviews.html", profile=profile, reviews=items)
