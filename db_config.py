"""
StayGenius AI - Database Configuration Module
Dynamically reads MySQL connection parameters from environment variables
(DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT) with safe local fallbacks.
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _env(*keys, default=""):
    """Returns the first non-empty environment variable value among keys."""
    for k in keys:
        val = os.environ.get(k)
        if val is not None and str(val).strip() != "":
            return str(val).strip()
    return default


# Database Engine Selection ('mysql' by default)
DB_TYPE = _env("DB_TYPE", default="mysql").lower()

# MySQL Server Configuration (supports DB_*, MYSQL_*, and Railway MYSQL* conventions)
DB_HOST = _env("DB_HOST", "MYSQL_HOST", "MYSQLHOST", default="localhost")
DB_PORT = int(_env("DB_PORT", "MYSQL_PORT", "MYSQLPORT", default="3306"))
DB_USER = _env("DB_USER", "MYSQL_USER", "MYSQLUSER", default="root")
DB_PASSWORD = os.environ.get("DB_PASSWORD")
if DB_PASSWORD is None:
    DB_PASSWORD = os.environ.get("MYSQL_PASSWORD")
if DB_PASSWORD is None:
    DB_PASSWORD = os.environ.get("MYSQLPASSWORD", "")
DB_NAME = _env("DB_NAME", "MYSQL_DB", "MYSQLDATABASE", default="staygenius_db")
DB_CONNECT_TIMEOUT = int(_env("DB_CONNECT_TIMEOUT", "MYSQL_CONNECT_TIMEOUT", default="5"))

# Optional TLS/SSL for Cloud MySQL Providers (e.g., Aiven for MySQL)
DB_SSL = _env("DB_SSL", "MYSQL_SSL", default="false").lower() in ("1", "true", "yes")
DB_SSL_CA = _env("DB_SSL_CA", "MYSQL_SSL_CA", default="")

# Backwards-compatible aliases
MYSQL_HOST = DB_HOST
MYSQL_PORT = DB_PORT
MYSQL_USER = DB_USER
MYSQL_PASSWORD = DB_PASSWORD
MYSQL_DB = DB_NAME
MYSQL_CONNECT_TIMEOUT = DB_CONNECT_TIMEOUT

# Optional fallback to SQLite for environments without local MySQL service
USE_SQLITE_FALLBACK = _env("USE_SQLITE_FALLBACK", default="false").lower() == "true"
SQLITE_DB_PATH = os.path.join(os.path.dirname(__file__), "staygenius_hotel.db")


def get_mysql_ssl_kwargs():
    """Builds PyMySQL SSL options when DB_SSL=true."""
    if not DB_SSL:
        return {}
    import ssl
    if DB_SSL_CA and os.path.exists(DB_SSL_CA):
        ctx = ssl.create_default_context(cafile=DB_SSL_CA)
    else:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    return {"ssl": ctx}


def get_connection_info():
    """Returns safe connection metadata (masking sensitive password)."""
    return {
        "engine": "MySQL",
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "database": DB_NAME,
        "ssl_enabled": DB_SSL,
        "sqlite_fallback_enabled": USE_SQLITE_FALLBACK
    }
