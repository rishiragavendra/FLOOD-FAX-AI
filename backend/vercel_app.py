"""Entry point on Vercel: the API only. The web app is deployed beside it.

Reports are kept in /tmp, so they last until the server is recycled. Set
DATABASE_URL to keep them for good.
"""
import os

os.environ.setdefault("DATA_DIR", "/tmp/floodfax")
os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")
os.environ.setdefault("ENVIRONMENT", "production")
if os.environ.get("VERCEL_PROJECT_PRODUCTION_URL"):
    os.environ.setdefault("PUBLIC_BASE_URL", "https://" + os.environ["VERCEL_PROJECT_PRODUCTION_URL"])

from app.main import app  # noqa: E402,F401
