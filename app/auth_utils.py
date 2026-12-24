from functools import wraps
from flask import session, redirect, url_for, flash, abort
from .models import db, User


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return db.session.get(User, uid)


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user or not user.is_active:
            session.clear()
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user().role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator


def dashboard_for(user):
    return url_for({
        "customer": "customer.dashboard",
        "provider": "provider.dashboard",
        "admin": "admin.dashboard",
    }[user.role])
