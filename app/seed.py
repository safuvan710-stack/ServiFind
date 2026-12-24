from .models import db, User, Category

DEFAULT_CATEGORIES = [
    ("Plumbing", "Leaks, pipe fitting, bathroom and kitchen fixtures", "bi-droplet"),
    ("Electrical", "Wiring, switches, fans, inverters", "bi-lightning-charge"),
    ("Carpentry", "Furniture repair and custom woodwork", "bi-hammer"),
    ("Painting", "Interior and exterior wall painting", "bi-brush"),
    ("Home Cleaning", "Deep cleaning and regular housekeeping", "bi-house-heart"),
    ("AC Repair", "AC installation, gas refill and servicing", "bi-snow"),
    ("Laptop Repair", "Laptop and desktop hardware or software issues", "bi-laptop"),
    ("Mobile Repair", "Screen, battery and software repair for phones", "bi-phone"),
    ("Vehicle Servicing", "Bike and car servicing and repair", "bi-car-front"),
    ("Photography", "Events, portraits and product shoots", "bi-camera"),
]


def seed_defaults():
    """Create the default admin account and any missing service categories."""
    existing = {c.name for c in Category.query.all()}
    for name, desc, icon in DEFAULT_CATEGORIES:
        if name not in existing:
            db.session.add(Category(name=name, description=desc, icon=icon))

    if not User.query.filter_by(role="admin").first():
        admin = User(name="Administrator", email="admin@servifind.com", role="admin", city="Bengaluru")
        admin.set_password("admin123")
        db.session.add(admin)

    db.session.commit()
