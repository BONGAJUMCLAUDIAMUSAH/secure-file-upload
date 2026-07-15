import csv
import hashlib
import hmac
import os
import secrets
import uuid
import zipfile
from functools import wraps
from io import BytesIO, StringIO

from flask import Flask, abort, flash, make_response, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from config import Config
from models import db, Admin, ScanHistory


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.instance_path, exist_ok=True)
    
    db.init_app(app)
    
    with app.app_context():
        db.create_all()
        Admin.ensure_admin()
    
    ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS
    BLOCKED_EXTENSIONS = Config.BLOCKED_EXTENSIONS
    MAX_FILE_SIZE = Config.MAX_FILE_SIZE
    SUSPICIOUS_PATTERNS = Config.SUSPICIOUS_PATTERNS
    UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
    
    def compute_hash(file_content):
        sha256_hash = hashlib.sha256()
        sha256_hash.update(file_content)
        return sha256_hash.hexdigest()

    def csv_cell(value):
        cell = str(value)
        if cell.startswith(('=', '+', '-', '@', '\t', '\r')):
            return f"'{cell}"
        return cell

    def content_matches_extension(extension, file_content):
        if extension == '.pdf':
            return file_content.startswith(b'%PDF-')
        if extension == '.png':
            return file_content.startswith(b'\x89PNG\r\n\x1a\n')
        if extension in {'.jpg', '.jpeg'}:
            return file_content.startswith(b'\xff\xd8\xff')
        if extension == '.txt':
            if b'\x00' in file_content:
                return False
            try:
                file_content.decode('utf-8')
                return True
            except UnicodeDecodeError:
                return False
        if extension == '.docx':
            try:
                with zipfile.ZipFile(BytesIO(file_content)) as archive:
                    names = set(archive.namelist())
                return {'[Content_Types].xml', 'word/document.xml'} <= names
            except (OSError, zipfile.BadZipFile):
                return False
        return False

    def scan_file(file):
        filename = file.filename.strip()
        if not filename or len(filename) > 255:
            return 'BLOCKED', 'Invalid filename', None, 0
        if any(ord(character) < 32 for character in filename):
            return 'BLOCKED', 'Invalid filename', None, 0

        file.seek(0, os.SEEK_END)
        file_size = file.tell()
        file.seek(0)
        
        if file_size > MAX_FILE_SIZE:
            return 'BLOCKED', 'File too large (max 10MB)', None, file_size
        
        file_content = file.read()
        file_hash = compute_hash(file_content)
        file.seek(0)

        ext = os.path.splitext(filename)[1].lower()
        if ext in BLOCKED_EXTENSIONS:
            return 'BLOCKED', f'Blocked extension: {ext}', file_hash, file_size
        if ext not in ALLOWED_EXTENSIONS:
            return 'BLOCKED', f'Unrecognized extension: {ext or "none"}', file_hash, file_size
        if not content_matches_extension(ext, file_content):
            return 'BLOCKED', 'File content does not match its extension', file_hash, file_size

        if filename.lower().count('.') > 1:
            return 'WARNING', 'Potential double extension detected', file_hash, file_size
        if any(pattern in filename.lower() for pattern in SUSPICIOUS_PATTERNS):
            return 'WARNING', 'Suspicious filename pattern', file_hash, file_size

        return 'SAFE', 'File passed all security checks', file_hash, file_size

    def csrf_token():
        token = session.get('_csrf_token')
        if not token:
            token = secrets.token_urlsafe(32)
            session['_csrf_token'] = token
        return token

    @app.context_processor
    def inject_csrf_token():
        return {'csrf_token': csrf_token}

    @app.before_request
    def protect_from_csrf():
        if request.method in {'GET', 'HEAD', 'OPTIONS'}:
            return None
        expected_token = session.get('_csrf_token')
        supplied_token = request.form.get('_csrf_token') or request.headers.get('X-CSRF-Token')
        if (
            not expected_token
            or not supplied_token
            or not hmac.compare_digest(expected_token, supplied_token)
        ):
            abort(400)
        return None

    @app.after_request
    def add_security_headers(response):
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        response.headers['Permissions-Policy'] = 'camera=(), microphone=(), geolocation=()'
        if request.endpoint in {'dashboard', 'history', 'export_csv', 'result'}:
            response.headers['Cache-Control'] = 'no-store'
        return response

    def admin_required(f):
        @wraps(f)
        def wrap(*args, **kwargs):
            if not session.get('admin'):
                flash('Admin login required!')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        return wrap
    
    @app.route('/')
    def index():
        return render_template('index.html')
    
    @app.route('/about')
    def about():
        return render_template('about.html')
    
    @app.route('/upload', methods=['GET', 'POST'])
    def upload():
        if request.method == 'POST':
            if 'file' not in request.files:
                flash('No file selected')
                return redirect(request.url)
            
            file = request.files['file']
            if file.filename == '':
                flash('No file selected')
                return redirect(request.url)

            status, reason, file_hash, file_size = scan_file(file)

            saved_filename = None
            if status == 'SAFE':
                ext = os.path.splitext(file.filename)[1].lower()
                saved_filename = f"{uuid.uuid4().hex}{ext}"
                filepath = os.path.join(UPLOAD_FOLDER, saved_filename)
                file.save(filepath)

            scan = ScanHistory(
                original_filename=file.filename.strip()[:255],
                saved_filename=saved_filename or 'N/A',
                extension=os.path.splitext(file.filename)[1].lower()[:10],
                file_size=file_size,
                file_hash=file_hash or 'N/A',
                status=status,
                reason=reason
            )
            db.session.add(scan)
            db.session.commit()

            scan_ids = session.get('scan_ids', [])
            session['scan_ids'] = (scan_ids + [scan.id])[-20:]
            flash(f'Scan result: {status} - {reason}')
            return redirect(url_for('result', scan_id=scan.id))

        return render_template('upload.html')

    @app.route('/result/<int:scan_id>')
    def result(scan_id):
        if not session.get('admin') and scan_id not in session.get('scan_ids', []):
            abort(404)
        scan = ScanHistory.query.get_or_404(scan_id)
        return render_template('result.html', scan=scan)

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            if not username or len(username) > 80 or not password or len(password) > 256:
                flash('Invalid credentials!')
                return render_template('login.html'), 401
            admin = Admin.query.filter_by(username=username).first()
            if admin and check_password_hash(admin.password_hash, password):
                session.clear()
                session['admin'] = True
                flash('Login successful!')
                return redirect(url_for('dashboard'))
            flash('Invalid credentials!')
        return render_template('login.html')

    @app.route('/logout', methods=['POST'])
    def logout():
        session.clear()
        flash('Logged out successfully')
        return redirect(url_for('index'))

    @app.route('/dashboard')
    @admin_required
    def dashboard():
        total = ScanHistory.query.count()
        safe = ScanHistory.query.filter_by(status='SAFE').count()
        warning = ScanHistory.query.filter_by(status='WARNING').count()
        blocked = ScanHistory.query.filter_by(status='BLOCKED').count()
        
        return render_template('dashboard.html', 
                             total_scans=total, 
                             safe_count=safe, 
                             warning_count=warning, 
                             blocked_count=blocked)
    
    @app.route('/history')
    @admin_required
    def history():
        scans = ScanHistory.query.order_by(ScanHistory.scan_date.desc()).all()
        return render_template('history.html', scans=scans)
    
    @app.route('/export_csv')
    @admin_required
    def export_csv():
        scans = ScanHistory.query.order_by(ScanHistory.scan_date.desc()).all()
        si = StringIO()
        cw = csv.writer(si)
        cw.writerow(['ID', 'Original Filename', 'Saved Filename', 'Extension', 'Size (bytes)', 'SHA256 Hash', 'Status', 'Reason', 'Scan Date'])
        for scan in scans:
            cw.writerow([
                csv_cell(scan.id),
                csv_cell(scan.original_filename),
                csv_cell(scan.saved_filename),
                csv_cell(scan.extension),
                csv_cell(scan.file_size),
                csv_cell(scan.file_hash),
                csv_cell(scan.status),
                csv_cell(scan.reason),
                csv_cell(scan.scan_date),
            ])
        
        output = make_response(si.getvalue())
        output.headers["Content-Disposition"] = "attachment; filename=scan_history.csv"
        output.headers["Content-Type"] = "text/csv; charset=utf-8"
        return output

    @app.route('/delete/<int:scan_id>', methods=['POST'])
    @admin_required
    def delete_scan(scan_id):
        scan = ScanHistory.query.get_or_404(scan_id)
        if scan.saved_filename != 'N/A':
            file_path = os.path.join(UPLOAD_FOLDER, scan.saved_filename)
            if os.path.exists(file_path):
                os.remove(file_path)
        db.session.delete(scan)
        db.session.commit()
        flash('Record deleted successfully!')
        return redirect(url_for('history'))
    
    @app.route('/clear_history', methods=['POST'])
    @admin_required
    def clear_history():
        scans = ScanHistory.query.all()
        for scan in scans:
            if scan.saved_filename != 'N/A':
                file_path = os.path.join(UPLOAD_FOLDER, scan.saved_filename)
                if os.path.exists(file_path):
                    os.remove(file_path)
        ScanHistory.query.delete()
        db.session.commit()
        flash('All records cleared!')
        return redirect(url_for('history'))
    
    return app


app = create_app()

if __name__ == '__main__':
    app.run()
