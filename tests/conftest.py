import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import config as config_module  # noqa: E402
from models import Admin, db  # noqa: E402


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """Create a Flask app wired to an isolated temp DB and upload folder."""
    upload_dir = tmp_path / "uploads"
    db_file = tmp_path / "test.db"

    monkeypatch.setattr(config_module.Config, "UPLOAD_FOLDER", str(upload_dir))
    monkeypatch.setattr(
        config_module.Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{db_file}"
    )
    monkeypatch.setattr(config_module.Config, "SECRET_KEY", "test-secret")

    # Import late so the patched Config is picked up by create_app().
    import app as app_module

    application = app_module.create_app()
    application.config.update(TESTING=True, WTF_CSRF_ENABLED=False)

    yield application

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def tiny_max_client(tmp_path, monkeypatch):
    """A client whose scan logic treats anything over 8 bytes as too large."""
    upload_dir = tmp_path / "uploads"
    db_file = tmp_path / "tiny.db"

    monkeypatch.setattr(config_module.Config, "UPLOAD_FOLDER", str(upload_dir))
    monkeypatch.setattr(
        config_module.Config, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{db_file}"
    )
    monkeypatch.setattr(config_module.Config, "SECRET_KEY", "test-secret")
    monkeypatch.setattr(config_module.Config, "MAX_FILE_SIZE", 8)

    import app as app_module

    application = app_module.create_app()
    application.config.update(TESTING=True)

    yield application.test_client()

    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def admin_client(client):
    """A test client with an authenticated admin session."""
    resp = client.post(
        "/login",
        data={"username": "admin", "password": "password"},
        follow_redirects=False,
    )
    assert resp.status_code in (301, 302)
    return client


@pytest.fixture()
def app_module(app):
    """Expose the imported app module (for testing internal helpers)."""
    import app as module

    return module
