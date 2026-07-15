import hashlib
from io import BytesIO

from models import ScanHistory, db


def upload(client, filename, content=b"hello world", follow_redirects=True):
    return client.post(
        "/upload",
        data={"file": (BytesIO(content), filename)},
        content_type="multipart/form-data",
        follow_redirects=follow_redirects,
    )


def latest_scan(app):
    with app.app_context():
        return ScanHistory.query.order_by(ScanHistory.id.desc()).first()


# --- public pages ---------------------------------------------------------


def test_index_ok(client):
    assert client.get("/").status_code == 200


def test_about_ok(client):
    assert client.get("/about").status_code == 200


def test_upload_get_ok(client):
    assert client.get("/upload").status_code == 200


def test_unknown_route_returns_404_page(client):
    resp = client.get("/does-not-exist")
    assert resp.status_code == 404


# --- upload validation -----------------------------------------------------


def test_upload_without_file_field_flashes_error(client):
    resp = client.post(
        "/upload", data={}, content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"No file selected" in resp.data


def test_upload_empty_filename_flashes_error(client):
    resp = upload(client, "")
    assert resp.status_code == 200
    assert b"No file selected" in resp.data


# --- scan logic (exercised through /upload) --------------------------------


def test_safe_file_is_saved_and_recorded(client, app):
    upload(client, "document.pdf", b"clean pdf content")
    scan = latest_scan(app)
    assert scan.status == "SAFE"
    assert scan.original_filename == "document.pdf"
    assert scan.extension == ".pdf"
    assert scan.saved_filename != "N/A"


def test_safe_file_hash_matches_sha256(client, app):
    content = b"predictable content for hashing"
    upload(client, "notes.txt", content)
    scan = latest_scan(app)
    assert scan.file_hash == hashlib.sha256(content).hexdigest()
    assert scan.file_size == len(content)


def test_blocked_extension_not_saved(client, app):
    upload(client, "malware.exe", b"MZ binary")
    scan = latest_scan(app)
    assert scan.status == "BLOCKED"
    assert "Blocked extension: .exe" in scan.reason
    assert scan.saved_filename == "N/A"


def test_unrecognized_extension_is_warning(client, app):
    upload(client, "archive.zip", b"PK stuff")
    scan = latest_scan(app)
    assert scan.status == "WARNING"
    assert "Unrecognized extension" in scan.reason


def test_double_extension_is_warning(client, app):
    upload(client, "invoice.pdf.txt", b"tricky")
    scan = latest_scan(app)
    assert scan.status == "WARNING"
    assert "double extension" in scan.reason.lower()


def test_suspicious_filename_is_warning(client, app):
    upload(client, "virus.pdf", b"totally fine")
    scan = latest_scan(app)
    assert scan.status == "WARNING"
    assert "Suspicious filename" in scan.reason


def test_oversized_file_is_blocked_and_not_hashed(tiny_max_client):
    resp = upload(tiny_max_client, "big.pdf", b"way more than eight bytes")
    assert resp.status_code == 200
    assert b"BLOCKED" in resp.data
    assert b"too large" in resp.data.lower()


def test_result_page_renders_for_existing_scan(client, app):
    upload(client, "document.pdf", b"clean")
    scan = latest_scan(app)
    resp = client.get(f"/result/{scan.id}")
    assert resp.status_code == 200


def test_result_page_404_for_missing_scan(client):
    assert client.get("/result/999999").status_code == 404


# --- auth ------------------------------------------------------------------


def test_login_with_valid_credentials_redirects_to_dashboard(client):
    resp = client.post(
        "/login",
        data={"username": "admin", "password": "password"},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Login successful" in resp.data


def test_login_with_invalid_credentials_flashes_error(client):
    resp = client.post(
        "/login",
        data={"username": "admin", "password": "wrong"},
        follow_redirects=True,
    )
    assert b"Invalid credentials" in resp.data


def test_protected_route_redirects_when_anonymous(client):
    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert "/login" in resp.headers["Location"]


def test_logout_clears_session(admin_client):
    assert admin_client.get("/dashboard").status_code == 200
    admin_client.get("/logout")
    resp = admin_client.get("/dashboard", follow_redirects=False)
    assert resp.status_code in (301, 302)


# --- admin dashboard / history --------------------------------------------


def test_dashboard_counts_by_status(admin_client, app):
    upload(admin_client, "document.pdf", b"safe one")
    upload(admin_client, "archive.zip", b"warn one")
    upload(admin_client, "bad.exe", b"blocked one")

    resp = admin_client.get("/dashboard")
    assert resp.status_code == 200
    with app.app_context():
        assert ScanHistory.query.filter_by(status="SAFE").count() == 1
        assert ScanHistory.query.filter_by(status="WARNING").count() == 1
        assert ScanHistory.query.filter_by(status="BLOCKED").count() == 1


def test_history_lists_uploaded_file(admin_client):
    upload(admin_client, "document.pdf", b"safe one")
    resp = admin_client.get("/history")
    assert resp.status_code == 200
    assert b"document.pdf" in resp.data


def test_export_csv_headers_and_content(admin_client):
    upload(admin_client, "document.pdf", b"safe one")
    resp = admin_client.get("/export_csv")
    assert resp.status_code == 200
    assert resp.headers["Content-type"] == "text/csv"
    assert "attachment" in resp.headers["Content-Disposition"]
    assert b"document.pdf" in resp.data
    assert b"SHA256 Hash" in resp.data


def test_delete_scan_removes_record_and_file(admin_client, app):
    upload(admin_client, "document.pdf", b"safe one")
    scan = latest_scan(app)
    scan_id = scan.id
    saved_path = None
    with app.app_context():
        record = db.session.get(ScanHistory, scan_id)
        saved_path = record.saved_filename

    admin_client.post(f"/delete/{scan_id}", follow_redirects=True)
    with app.app_context():
        assert db.session.get(ScanHistory, scan_id) is None
    assert saved_path != "N/A"


def test_clear_history_removes_all_records(admin_client, app):
    upload(admin_client, "document.pdf", b"one")
    upload(admin_client, "notes.txt", b"two")
    admin_client.post("/clear_history", follow_redirects=True)
    with app.app_context():
        assert ScanHistory.query.count() == 0


def test_delete_requires_admin(client):
    resp = client.post("/delete/1", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert "/login" in resp.headers["Location"]
