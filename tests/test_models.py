from datetime import datetime

from werkzeug.security import check_password_hash

from models import Admin, ScanHistory, db


def test_default_admin_created(app):
    with app.app_context():
        admin = Admin.query.filter_by(username="admin").first()
        assert admin is not None
        assert admin.id is not None


def test_default_admin_password_is_hashed_not_plaintext(app):
    with app.app_context():
        admin = Admin.query.filter_by(username="admin").first()
        assert admin.password_hash != "password"
        assert check_password_hash(admin.password_hash, "password")


def test_create_default_is_idempotent(app):
    with app.app_context():
        Admin.create_default()
        Admin.create_default()
        assert Admin.query.filter_by(username="admin").count() == 1


def test_scan_history_persistence_and_fields(app):
    with app.app_context():
        scan = ScanHistory(
            original_filename="report.pdf",
            saved_filename="abc123.pdf",
            extension=".pdf",
            file_size=2048,
            file_hash="deadbeef",
            status="SAFE",
            reason="File passed all security checks",
        )
        db.session.add(scan)
        db.session.commit()

        stored = ScanHistory.query.first()
        assert stored.original_filename == "report.pdf"
        assert stored.saved_filename == "abc123.pdf"
        assert stored.extension == ".pdf"
        assert stored.file_size == 2048
        assert stored.file_hash == "deadbeef"
        assert stored.status == "SAFE"
        assert stored.reason == "File passed all security checks"


def test_scan_history_scan_date_defaults_to_now(app):
    with app.app_context():
        scan = ScanHistory(
            original_filename="a.txt",
            saved_filename="a.txt",
            extension=".txt",
            file_size=1,
            file_hash="x",
            status="SAFE",
            reason="ok",
        )
        db.session.add(scan)
        db.session.commit()
        assert isinstance(scan.scan_date, datetime)


def test_scan_history_repr(app):
    with app.app_context():
        scan = ScanHistory(
            original_filename="evil.exe",
            saved_filename="N/A",
            extension=".exe",
            file_size=10,
            file_hash="N/A",
            status="BLOCKED",
            reason="Blocked extension: .exe",
        )
        db.session.add(scan)
        db.session.commit()
        rendered = repr(scan)
        assert "evil.exe" in rendered
        assert "BLOCKED" in rendered
        assert str(scan.id) in rendered
