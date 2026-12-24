# ServiFind AI — Phase 1

Intelligent Local Service Discovery and Recommendation System (MCA Major Project).

**Phase 1 scope:** the complete working web application (the 7 "Essential" modules).
**Phase 2 scope:** Machine Learning — recommendation, request classification, demand prediction, analytics dashboard.

## Phase 1 modules

| # | Module | Where |
|---|--------|-------|
| 1 | User Authentication (register / login / logout, 3 roles, hashed passwords) | `app/routes/auth.py` |
| 2 | Customer Management (dashboard, booking history) | `app/routes/customer.py` |
| 3 | Provider Management (profile, charges, availability, accept/reject jobs) | `app/routes/provider.py` |
| 4 | Service Category Management (admin add/delete) | `app/routes/admin.py` |
| 5 | Service Search and Filtering (keyword, category, city, price, rating, availability, verified, sort) | `app/routes/main.py` |
| 6 | Booking Management (request → accepted → completed / rejected / cancelled) | customer + provider routes |
| 7 | Ratings and Reviews (only after completed jobs, one review per booking) | `app/routes/customer.py` |

Admin: verify providers, view users, manage service categories.

## Setup

```bash
# 1. Create a virtual environment (recommended)
python -m venv venv
venv\Scripts\activate          # Windows      (Linux/Mac: source venv/bin/activate)

# 2. Install dependencies
pip install -r requirements.txt

# 3. Create the MySQL database (once)
mysql -u root -p < database/schema.sql

# 4. Set your MySQL password in config.py  (MYSQL_PASSWORD) or via environment variable

# 5. Run
python run.py
```

Open http://127.0.0.1:5000 — tables and default data are created automatically on first run.

**No MySQL yet?** Run with SQLite instead: `set USE_SQLITE=1` (Windows) / `export USE_SQLITE=1`, then `python run.py`.

### Load demo data (recommended before presenting)
```bash
python seed_demo_data.py
```
Adds 16 providers across all 10 categories, 8 customers, ~12 months of booking history and reviews.
The history is intentionally seasonal (e.g. AC repair peaks in summer) so Phase 2 demand prediction has real patterns to learn.

## Logins

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@servifind.com | admin123 |
| Customer (demo data) | customer1@demo.com | demo123 |
| Provider (demo data) | provider1@demo.com | demo123 |

Change the admin password and `SECRET_KEY` before any real deployment.

## Testing
```bash
USE_SQLITE=1 python test_phase1.py     # 41 end-to-end checks across all roles
```

## Project structure
```
servifind/
├── run.py                  entry point
├── config.py               database + secret key settings
├── seed_demo_data.py       demo data generator
├── test_phase1.py          end-to-end tests
├── database/schema.sql     creates the MySQL database
└── app/
    ├── __init__.py         app factory
    ├── models.py           User, Category, ProviderProfile, Booking, Review
    ├── auth_utils.py       login_required / role_required decorators
    ├── seed.py             default admin + categories
    ├── routes/             auth, main, customer, provider, admin
    ├── templates/          Bootstrap 5 pages
    └── static/css/
```

## Hooks already in place for Phase 2

- `Booking.description` holds the customer's free-text problem → input for **TF-IDF + Naive Bayes / Logistic Regression** classification.
- `Booking.created_at` + `category_id` → time series for **demand prediction** (Linear / Random Forest Regression).
- `ProviderProfile.latitude / longitude`, `avg_rating`, `is_available`, past booking counts → features for the **weighted-ranking recommender**.
- Admin dashboard has a reserved space for the demand analytics charts (Chart.js).
