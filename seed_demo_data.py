"""Load demo data (providers, customers, bookings, reviews) for presentation.

Usage:  python seed_demo_data.py
The booking history is spread over the last 12 months so that Phase 2
(demand prediction) has data to learn from.
"""
import random
from datetime import datetime, timedelta, date

from app import create_app
from app.models import db, User, Category, ProviderProfile, Booking, Review

random.seed(42)

PROVIDERS = [
    ("Ravi Kumar", "Ravi Plumbing Works", "Plumbing", "Indiranagar", 400, 8),
    ("Suresh Babu", "Suresh Pipe & Fittings", "Plumbing", "Whitefield", 350, 5),
    ("Mohan Das", "Mohan Electricals", "Electrical", "Koramangala", 450, 10),
    ("Imran Khan", "BrightSpark Electricians", "Electrical", "HSR Layout", 500, 6),
    ("Arjun Reddy", "Arjun Auto Care", "Vehicle Servicing", "Jayanagar", 800, 9),
    ("Faisal Ahmed", "QuickFix Garage", "Vehicle Servicing", "Marathahalli", 700, 4),
    ("Neha Sharma", "TechCare Laptop Repair", "Laptop Repair", "Indiranagar", 600, 7),
    ("Karthik Raj", "Laptop Doctor", "Laptop Repair", "BTM Layout", 500, 5),
    ("Priya Nair", "Priya Clicks Photography", "Photography", "Koramangala", 5000, 6),
    ("Vikram Singh", "FrameStory Studios", "Photography", "Whitefield", 7500, 8),
    ("Anil Gowda", "CoolBreeze AC Services", "AC Repair", "JP Nagar", 600, 7),
    ("Deepak Joshi", "ChillPoint AC Repair", "AC Repair", "Hebbal", 550, 3),
    ("Lakshmi Devi", "SparkleHome Cleaning", "Home Cleaning", "Electronic City", 1200, 5),
    ("Ramesh Naik", "Naik Carpentry", "Carpentry", "Rajajinagar", 700, 12),
    ("Santosh Hegde", "ColorCraft Painters", "Painting", "Yelahanka", 1500, 9),
    ("Rohit Jain", "MobiCare Phone Repair", "Mobile Repair", "BTM Layout", 400, 4),
]

CUSTOMERS = ["Aditi Verma", "Rahul Mehta", "Sneha Iyer", "Vijay Patil", "Pooja Menon",
             "Sandeep Rao", "Ananya Bose", "Kiran Shetty"]

PROBLEMS = {
    "Plumbing": ["Kitchen tap is leaking continuously", "Bathroom pipe burst and water is overflowing",
                 "Need a new water heater installed"],
    "Electrical": ["Fan regulator not working in bedroom", "Frequent power tripping in the house",
                   "Need new switch board installation"],
    "Vehicle Servicing": ["Bike not starting in the morning", "Car needs full periodic service",
                          "Brake noise while riding"],
    "Laptop Repair": ["My laptop is not switching on", "Laptop screen is flickering badly",
                      "Need SSD upgrade and OS reinstall"],
    "Photography": ["Need a photographer for a birthday party", "Pre-wedding photoshoot required",
                    "Product photography for my online store"],
    "AC Repair": ["AC is not cooling properly", "AC making loud noise and leaking water",
                  "Need AC installation in new flat"],
    "Home Cleaning": ["Deep cleaning needed for a 2BHK flat", "Post-renovation cleaning required",
                      "Regular weekly cleaning service"],
    "Carpentry": ["Wardrobe door hinge is broken", "Need a custom bookshelf built",
                  "Dining table repair and polishing"],
    "Painting": ["Repaint my 2BHK before moving in", "Wall dampness and peeling paint to fix"],
    "Mobile Repair": ["Phone screen cracked, needs replacement", "Battery drains very fast"],
}

# Seasonal weights (month -> multiplier) so the data shows a real pattern
SEASON = {"AC Repair": {3: 2, 4: 4, 5: 5, 6: 3, 7: 1, 8: 1, 9: 1, 10: 1, 11: 0.5, 12: 0.5, 1: 0.5, 2: 1},
          "Plumbing": {6: 2, 7: 3, 8: 3, 9: 2}}

COMMENTS = ["Very professional and on time.", "Good work, fair price.", "Solved the problem quickly.",
            "Average experience, could be better.", "Excellent service, highly recommended!",
            "Polite and skilled. Will book again."]


def run():
    app = create_app()
    with app.app_context():
        cats = {c.name: c for c in Category.query.all()}
        had_bookings = Booking.query.count() > 0
        providers = []
        for i, (name, biz, cat, area, charge, exp) in enumerate(PROVIDERS):
            if User.query.filter_by(email=f"provider{i+1}@demo.com").first():
                continue  # already loaded earlier
            u = User(name=name, email=f"provider{i+1}@demo.com", phone=f"98{random.randint(10000000, 99999999)}",
                     role="provider", city="Bengaluru")
            u.set_password("demo123")
            db.session.add(u)
            db.session.flush()
            p = ProviderProfile(user_id=u.id, category_id=cats[cat].id, business_name=biz,
                                description=f"{biz} offers reliable {cat.lower()} services in and around {area}. "
                                            f"{exp} years of hands-on experience.",
                                experience_years=exp, charge=charge,
                                charge_type="per project" if cat == "Photography" else "per visit",
                                city="Bengaluru", area=area, is_available=random.random() > 0.15,
                                is_verified=random.random() > 0.2)
            db.session.add(p)
            providers.append(p)

        customers = []
        for i, name in enumerate(CUSTOMERS):
            existing = User.query.filter_by(email=f"customer{i+1}@demo.com").first()
            if existing:
                customers.append(existing)
                continue
            u = User(name=name, email=f"customer{i+1}@demo.com", phone=f"97{random.randint(10000000, 99999999)}",
                     role="customer", city="Bengaluru")
            u.set_password("demo123")
            db.session.add(u)
            customers.append(u)
        db.session.flush()

        # 12 months of booking history with seasonality
        today = datetime.utcnow()
        for _ in range(max(40, len(providers) * 14 if had_bookings else 260)):
            p = random.choice(providers)
            cat_name = p.category.name
            created = today - timedelta(days=random.randint(1, 360))
            weight = SEASON.get(cat_name, {}).get(created.month, 1)
            if random.random() > min(1, 0.35 + weight * 0.25):
                continue
            age_days = (today - created).days
            status = random.choices(["completed", "rejected", "cancelled", "accepted", "pending"],
                                    [70, 8, 7, 8, 7] if age_days > 14 else [10, 5, 5, 40, 40])[0]
            b = Booking(customer_id=random.choice(customers).id, provider_id=p.id, category_id=p.category_id,
                        description=random.choice(PROBLEMS[cat_name]), address="12, MG Road, Bengaluru",
                        preferred_date=(created + timedelta(days=2)).date(),
                        preferred_time=random.choice(["Morning (8-12)", "Afternoon (12-4)", "Evening (4-8)"]),
                        status=status, created_at=created)
            db.session.add(b)
            db.session.flush()
            if status == "completed" and random.random() < 0.7:
                db.session.add(Review(booking_id=b.id, customer_id=b.customer_id, provider_id=p.id,
                                      rating=random.choices([5, 4, 3, 2, 1], [40, 35, 15, 7, 3])[0],
                                      comment=random.choice(COMMENTS), created_at=created + timedelta(days=3)))
        db.session.commit()

        print(f"Added {len(providers)} new providers. Totals: {ProviderProfile.query.count()} providers, {len(customers)} customers, "
              f"{Booking.query.count()} bookings, {Review.query.count()} reviews.")
        print("Demo logins  ->  customer1@demo.com / demo123   provider1@demo.com / demo123")


if __name__ == "__main__":
    run()
