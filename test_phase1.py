"""End-to-end smoke test for Phase 1. Run:  USE_SQLITE=1 python test_phase1.py"""
import os
import re
import tempfile
from datetime import date, timedelta

os.environ["USE_SQLITE"] = "1"

from config import Config
tmp = tempfile.mktemp(suffix=".db")
Config.SQLALCHEMY_DATABASE_URI = "sqlite:///" + tmp

from app import create_app
from app.models import db, Booking, Review, ProviderProfile

app = create_app()
app.config["TESTING"] = True

results = []


def check(name, cond):
    results.append((name, bool(cond)))
    print(("PASS  " if cond else "FAIL  ") + name)


def body(r):
    return r.get_data(as_text=True)


cust, prov, admin = app.test_client(), app.test_client(), app.test_client()
anon = app.test_client()

# --- public pages ------------------------------------------------------
check("home page loads", anon.get("/").status_code == 200)
check("services page loads", anon.get("/services").status_code == 200)
check("login page loads", anon.get("/login").status_code == 200)
check("register page loads", anon.get("/register").status_code == 200)
check("customer area blocked when logged out", anon.get("/customer/dashboard").status_code == 302)

# --- registration validation ---------------------------------------------
r = anon.post("/register", data={"role": "customer", "name": "A", "email": "bad", "phone": "12",
                                 "password": "1", "city": ""})
check("invalid registration rejected", "valid email" in body(r))

# --- register provider + customer --------------------------------------
with app.app_context():
    from app.models import Category
    cat_id = Category.query.filter_by(name="Plumbing").first().id

r = prov.post("/register", data={"role": "provider", "name": "Ravi", "email": "ravi@x.com", "phone": "9876543210",
                                 "password": "secret1", "city": "Bengaluru", "business_name": "Ravi Plumbing",
                                 "category_id": cat_id, "area": "Indiranagar", "charge": "400",
                                 "experience_years": "8", "description": "Plumber"}, follow_redirects=True)
check("provider registers", "Registration successful" in body(r))

r = cust.post("/register", data={"role": "customer", "name": "Aditi", "email": "aditi@x.com", "phone": "9123456780",
                                 "password": "secret1", "city": "Bengaluru"}, follow_redirects=True)
check("customer registers", "Registration successful" in body(r))

r = anon.post("/register", data={"role": "customer", "name": "Dup", "email": "aditi@x.com", "phone": "9123456780",
                                 "password": "secret1", "city": "B"})
check("duplicate email rejected", "already exists" in body(r))

# --- login -----------------------------------------------------------------
r = cust.post("/login", data={"email": "aditi@x.com", "password": "wrong"})
check("wrong password rejected", "Invalid email or password" in body(r))
r = cust.post("/login", data={"email": "aditi@x.com", "password": "secret1"}, follow_redirects=True)
check("customer logs in", "My bookings" in body(r))
r = prov.post("/login", data={"email": "ravi@x.com", "password": "secret1"}, follow_redirects=True)
check("provider logs in", "Ravi Plumbing" in body(r))
r = admin.post("/login", data={"email": "admin@servifind.com", "password": "admin123"}, follow_redirects=True)
check("admin logs in", "Administrator dashboard" in body(r))

# --- role protection -----------------------------------------------------
check("customer cannot open admin", cust.get("/admin/dashboard").status_code == 403)
check("customer cannot open provider area", cust.get("/provider/dashboard").status_code == 403)
check("provider cannot open customer area", prov.get("/customer/dashboard").status_code == 403)

# --- search -------------------------------------------------------------
r = cust.get("/services?q=plumb")
check("search by keyword finds provider", "Ravi Plumbing" in body(r))
r = cust.get(f"/services?category={cat_id}&city=Indiranagar&max_charge=500")
check("filters (category, city, price) work", "Ravi Plumbing" in body(r))
r = cust.get("/services?max_charge=100")
check("price filter excludes provider", "Ravi Plumbing" not in body(r))

with app.app_context():
    pid = ProviderProfile.query.first().id

# --- admin verifies provider --------------------------------------------
r = admin.post(f"/admin/providers/{pid}/verify", follow_redirects=True)
check("admin verifies provider", "now verified" in body(r))
r = cust.get("/services?verified=1")
check("verified filter shows provider", "Ravi Plumbing" in body(r))

# --- booking -------------------------------------------------------------
tomorrow = (date.today() + timedelta(days=1)).isoformat()
r = cust.post(f"/customer/book/{pid}", data={"description": "short", "address": "", "preferred_date": "2000-01-01"})
check("invalid booking rejected", "at least 10 characters" in body(r))
r = cust.post(f"/customer/book/{pid}", data={"description": "Kitchen tap is leaking badly", "address": "12 MG Road",
                                              "preferred_date": tomorrow, "preferred_time": "Morning (8-12)"},
              follow_redirects=True)
check("customer creates booking", "Service request sent" in body(r))

with app.app_context():
    bid = Booking.query.first().id

r = cust.get(f"/customer/booking/{bid}/review", follow_redirects=True)
check("cannot review before completion", "only after the service is completed" in body(r))

check("provider sees request", "Kitchen tap is leaking" in body(prov.get("/provider/dashboard")))
r = prov.post(f"/provider/booking/{bid}/complete", follow_redirects=True)
check("cannot complete a pending booking", "Cannot complete" in body(r))
r = prov.post(f"/provider/booking/{bid}/accept", follow_redirects=True)
check("provider accepts booking", "marked as accepted" in body(r))
r = prov.post(f"/provider/booking/{bid}/complete", follow_redirects=True)
check("provider completes booking", "marked as completed" in body(r))

# --- review --------------------------------------------------------------
r = cust.post(f"/customer/booking/{bid}/review", data={"rating": "5", "comment": "Great work"}, follow_redirects=True)
check("customer submits review", "Thank you for your feedback" in body(r))
r = cust.get(f"/customer/booking/{bid}/review", follow_redirects=True)
check("duplicate review blocked", "already reviewed" in body(r))
with app.app_context():
    p = db.session.get(ProviderProfile, pid)
    check("average rating computed", p.avg_rating == 5.0 and p.review_count == 1)
check("review shown on provider page", "Great work" in body(anon.get(f"/provider/{pid}")))

# --- availability + booking guard ---------------------------------------
prov.post("/provider/availability", follow_redirects=True)
r = cust.get(f"/customer/book/{pid}", follow_redirects=True)
check("unavailable provider cannot be booked", "currently unavailable" in body(r))

# --- cancel + provider profile edit --------------------------------------
prov.post("/provider/availability")
cust.post(f"/customer/book/{pid}", data={"description": "Second job: bathroom pipe leak", "address": "12 MG Road",
                                          "preferred_date": tomorrow, "preferred_time": "Evening (4-8)"})
with app.app_context():
    bid2 = Booking.query.order_by(Booking.id.desc()).first().id
r = cust.post(f"/customer/booking/{bid2}/cancel", follow_redirects=True)
check("customer cancels pending booking", "Booking cancelled" in body(r))
r = prov.post("/provider/profile", data={"business_name": "Ravi Plumbing Pro", "category_id": cat_id, "city": "Bengaluru",
                                         "area": "Indiranagar", "charge": "450", "charge_type": "per visit",
                                         "experience_years": "9", "description": "Updated", "phone": "9876543210"},
              follow_redirects=True)
check("provider updates profile", "Profile updated" in body(r) and "Ravi Plumbing Pro" in body(r))

# --- admin modules ---------------------------------------------------------
r = admin.post("/admin/categories", data={"name": "Tailoring", "description": "Stitching and alterations", "icon": "bi-scissors"},
               follow_redirects=True)
check("admin adds category", "Category added" in body(r))
r = admin.post("/admin/categories", data={"name": "tailoring"}, follow_redirects=True)
check("duplicate category blocked", "already exists" in body(r))
check("admin users page", "Aditi" in body(admin.get("/admin/users?role=customer")))
# --- logout / 404 ---------------------------------------------------------
check("logout redirects", prov.get("/logout").status_code == 302)
check("404 page", anon.get("/nope").status_code == 404)
check("missing provider 404", anon.get("/provider/9999").status_code == 404)

passed = sum(1 for _, ok in results if ok)
print(f"\n{passed}/{len(results)} checks passed")
os.remove(tmp)
raise SystemExit(0 if passed == len(results) else 1)
