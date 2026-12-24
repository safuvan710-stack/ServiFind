import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-in-production")

    # ---- Database -------------------------------------------------------
    # Default: MySQL (as per synopsis). Edit the values below or set DATABASE_URL.
    #   mysql+pymysql://<user>:<password>@<host>/<database>
    # If MySQL is not available, set USE_SQLITE=1 to run instantly with SQLite.
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "root")
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_DB = os.environ.get("MYSQL_DB", "servifind")

    if os.environ.get("USE_SQLITE") == "1":
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "servifind.db")
    else:
        SQLALCHEMY_DATABASE_URI = os.environ.get(
            "DATABASE_URL",
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}/{MYSQL_DB}",
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
