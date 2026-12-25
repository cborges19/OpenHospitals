"""MongoDB and Neo4j connection using the credentials in .env.

Used by src/load_db.py and the combined MongoDB + Neo4j query scripts. Credentials are read from the .env file at
the project root (see .env.example) or from environment variables with the same names, so
they never have to be typed on each run or written into the code.

MongoDB: the URI is built from MONGO_HOST, MONGO_USER and MONGO_PASSWORD. User and password
are URL-encoded, so a password containing @, /, : or % does not break the connection.
"""
import os
import sys
from pathlib import Path
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parents[1]
HINT = "Fill in .env (copy .env.example if it does not exist). Credentials are required to query both databases."


def _read_env_file():
    path = ROOT / ".env"
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


def _setting(name, default=None, required=True):
    _read_env_file()
    value = os.environ.get(name, "").strip() or default
    if required and not value:
        sys.exit(f"Missing {name}. {HINT}")
    if value and "<" in value and ">" in value:
        sys.exit(f"{name} still contains a placeholder such as <db_password>: put the real value in .env.")
    return value


def mongo_uri():
    """MongoDB URI built from .env (never print it: it contains the password)."""
    host = _setting("MONGO_HOST")
    if host.startswith(("mongodb+srv://", "mongodb://")):
        sys.exit("MONGO_HOST is only the server, without mongodb+srv:// or the user "
                 "(e.g. cluster0.xxxxx.mongodb.net).")
    user = _setting("MONGO_USER")
    password = _setting("MONGO_PASSWORD")
    srv = _setting("MONGO_SRV", "si", required=False).lower() not in ("no", "false", "0")
    options = _setting("MONGO_OPCIONES", "retryWrites=true&w=majority", required=False)
    scheme = "mongodb+srv" if srv else "mongodb"
    return f"{scheme}://{quote_plus(user)}:{quote_plus(password)}@{host}/?{options}"


def mongo_db():
    """Return the MongoDB database (after checking that the server answers)."""
    try:
        from pymongo import MongoClient
        from pymongo.errors import PyMongoError
    except ImportError:
        sys.exit("pymongo is missing: pip install -r requirements.txt")
    client = MongoClient(mongo_uri(), serverSelectionTimeoutMS=10000)
    try:
        client.admin.command("ping")
    except PyMongoError as e:
        sys.exit(f"Could not connect to MongoDB ({type(e).__name__}). Check MONGO_HOST, MONGO_USER and "
                 "MONGO_PASSWORD, and in Atlas that your IP is listed under Security > Network Access.")
    return client[_setting("MONGO_DB", "OpenHospitals", required=False)]


def neo4j_driver():
    """Return (driver, database_name) for Neo4j (after checking that the server answers)."""
    try:
        from neo4j import GraphDatabase
        from neo4j.exceptions import AuthError, Neo4jError, ServiceUnavailable
    except ImportError:
        sys.exit("The neo4j package is missing: pip install -r requirements.txt")
    uri = _setting("NEO4J_URI")
    if "://" not in uri:
        sys.exit("NEO4J_URI must be the full URI, e.g. neo4j+s://xxxxxxxx.databases.neo4j.io")
    user = _setting("NEO4J_USER", os.environ.get("NEO4J_USERNAME") or "neo4j")
    driver = GraphDatabase.driver(uri, auth=(user, _setting("NEO4J_PASSWORD")))
    try:
        driver.verify_connectivity()
    except (AuthError, Neo4jError, ServiceUnavailable) as e:
        sys.exit(f"Could not connect to Neo4j ({type(e).__name__}). Check NEO4J_URI, NEO4J_USER and "
                 "NEO4J_PASSWORD (in Aura the user is usually the instance id, not neo4j) "
                 "and that the instance is not paused.")
    return driver, _setting("NEO4J_DATABASE", "neo4j", required=False)
