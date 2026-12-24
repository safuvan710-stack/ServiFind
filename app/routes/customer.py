from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from ..models import db, Booking, ProviderProfile, Review
from ..auth_utils import role_required, current_user

bp = Blueprint("customer", __name__)


@bp.route("/dashboard")
@role_required("customer")
def dashboard():
    user = current_user()
    bookings = (Booking.query.filter_by(customer_id=user.id)
                .order_by(Booking.created_at.desc()).all())
    counts = {s: sum(1 for b in bookings if b.status == s)
              for s in ("pending", "accepted", "completed", "rejected", "cancelled")}
    return render_template("customer/dashboard.html", bookings=bookings, counts=counts)


@bp.route("/book/<int:provider_id>", methods=["GET", "POST"])
@role_required("customer")
def book(provider_id):
    provider = db.session.get(ProviderProfile, provider_id)
    if not provider:
        abort(404)
    if not provider.is_available:
        flash("This provider is currently unavailable.", "warning")
        return redirect(url_for("main.provider_detail", provider_id=provider_id))

    if request.method == "POST":
        description = request.form.get("description", "").strip()
        address = request.form.get("address", "").strip()
        date_str = request.form.get("preferred_date", "")
        time_pref = request.form.get("preferred_time", "")

        try:
            pref_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            pref_date = None

        errors = []
        if len(description) < 10:
            errors.append("Please describe your problem in at least 10 characters.")
        if not address:
            errors.append("Please enter the service address.")
        if not pref_date or pref_date < date.today():
            errors.append("Please choose today or a future date.")

        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("customer/book.html", provider=provider, form=request.form,
                                   today=date.today().isoformat())

        booking = Booking(customer_id=current_user().id, provider_id=provider.id,
                          category_id=provider.category_id, description=description,
                          address=address, preferred_date=pref_date, preferred_time=time_pref)
        db.session.add(booking)
        db.session.commit()
        flash("Service request sent! The provider will respond soon.", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("customer/book.html", provider=provider, form={},
                           today=date.today().isoformat())


@bp.route("/booking/<int:booking_id>/cancel", methods=["POST"])
@role_required("customer")
def cancel(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.customer_id != current_user().id:
        abort(404)
    if booking.status in ("pending", "accepted"):
        booking.status = "cancelled"
        db.session.commit()
        flash("Booking cancelled.", "info")
    else:
        flash("This booking can no longer be cancelled.", "warning")
    return redirect(url_for("customer.dashboard"))


@bp.route("/booking/<int:booking_id>/review", methods=["GET", "POST"])
@role_required("customer")
def review(booking_id):
    booking = db.session.get(Booking, booking_id)
    if not booking or booking.customer_id != current_user().id:
        abort(404)
    if booking.status != "completed":
        flash("You can review a provider only after the service is completed.", "warning")
        return redirect(url_for("customer.dashboard"))
    if booking.review:
        flash("You have already reviewed this booking.", "info")
        return redirect(url_for("customer.dashboard"))

    if request.method == "POST":
        rating = request.form.get("rating", type=int)
        comment = request.form.get("comment", "").strip()
        if not rating or not 1 <= rating <= 5:
            flash("Please select a rating between 1 and 5.", "danger")
            return render_template("customer/review.html", booking=booking)
        db.session.add(Review(booking_id=booking.id, customer_id=current_user().id,
                              provider_id=booking.provider_id, rating=rating, comment=comment))
        db.session.commit()
        flash("Thank you for your feedback!", "success")
        return redirect(url_for("customer.dashboard"))

    return render_template("customer/review.html", booking=booking)
