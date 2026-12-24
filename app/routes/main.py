from flask import Blueprint, render_template, request, abort
from sqlalchemy import func
from ..models import db, Category, ProviderProfile, Review, User

bp = Blueprint("main", __name__)


@bp.route("/")
def home():
    categories = Category.query.order_by(Category.name).all()
    return render_template("home.html", categories=categories)


@bp.route("/services")
def services():
    """Service search and filtering (Module 5)."""
    categories = Category.query.order_by(Category.name).all()

    q = request.args.get("q", "").strip()
    category_id = request.args.get("category", type=int)
    city = request.args.get("city", "").strip()
    max_charge = request.args.get("max_charge", type=float)
    min_rating = request.args.get("min_rating", type=float)
    available_only = request.args.get("available") == "1"
    verified_only = request.args.get("verified") == "1"
    sort = request.args.get("sort", "rating")

    query = ProviderProfile.query.join(User).filter(User.is_active.is_(True))

    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(ProviderProfile.business_name.ilike(like),
                                    ProviderProfile.description.ilike(like),
                                    User.name.ilike(like)))
    if category_id:
        query = query.filter(ProviderProfile.category_id == category_id)
    if city:
        like = f"%{city}%"
        query = query.filter(db.or_(ProviderProfile.city.ilike(like), ProviderProfile.area.ilike(like)))
    if max_charge:
        query = query.filter(ProviderProfile.charge <= max_charge)
    if available_only:
        query = query.filter(ProviderProfile.is_available.is_(True))
    if verified_only:
        query = query.filter(ProviderProfile.is_verified.is_(True))

    providers = query.all()

    if min_rating:
        providers = [p for p in providers if p.avg_rating >= min_rating]

    if sort == "price_low":
        providers.sort(key=lambda p: p.charge or 0)
    elif sort == "price_high":
        providers.sort(key=lambda p: p.charge or 0, reverse=True)
    elif sort == "experience":
        providers.sort(key=lambda p: p.experience_years or 0, reverse=True)
    else:  # rating (default), then review count
        providers.sort(key=lambda p: (p.avg_rating, p.review_count), reverse=True)

    return render_template("services.html", providers=providers, categories=categories,
                           args=request.args)


@bp.route("/provider/<int:provider_id>")
def provider_detail(provider_id):
    provider = db.session.get(ProviderProfile, provider_id)
    if not provider:
        abort(404)
    reviews = (Review.query.filter_by(provider_id=provider.id)
               .order_by(Review.created_at.desc()).all())
    return render_template("provider_detail.html", provider=provider, reviews=reviews)
