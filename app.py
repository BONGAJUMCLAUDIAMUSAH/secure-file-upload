from flask import Flask, render_template, request, redirect, url_for, flash, make_response, session
from werkzeug.security import generate_password_hash, check_password_hash
import os
import uuid
import hashlib
import csv
from datetime import datetime
from io import StringIO
from sqlalchemy.exc import SQLAlchemyError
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
        Admin.create_default()
        
        @app.errorhandler(404)
        def not_found(error):
            return render_template('404.html'), 404

        @app.errorhandler(500)
        def internal_error(error):
            db.session.rollback()
            app.logger.exception('Unhandled application error')
            flash('An unexpected error occurred. Please try again.')
            return render_template('500.html'), 500
    
    ALLOWED_EXTENSIONS = Config.ALLOWED_EXTENSIONS
    BLOCKED_EXTENSIONS = Config.BLOCKED_EXTENSIONS
    MAX_FILE_SIZE = Config.MAX_FILE_SIZE
    SUSPICIOUS_PATTERNS = Config.SUSPICIOUS_PATTERNS
    UPLOAD_FOLDER = app.config['UPLOAD_FOLDER']
    
    def _remove_upload(saved_filename):
        file_path = os.path.join(UPLOAD_FOLDER, saved_filename)
        try:
            os.remove(file_path)
        except FileNotFoundError:
            pass
        except OSError:
            app.logger.exception('Failed to remove upload %s', file_path)
    
    def allowed_file(filename):
        return '.' in filename and \
               os.path.splitext(filename)[1].lower() in ALLOWED_EXTENSIONS
    
    def compute_hash(file_content):
        sha256_hash = hashlib.sha256()
        sha256_hash.update(file_content)
        return sha256_hash.hexdigest()
    
    def scan_file(file):
        filename = file.filename
        
        # Get size first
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
        if not allowed_file(filename):
            return 'WARNING', f'Unrecognized extension: {ext}', file_hash, file_size
        
        # Double extension check
        if filename.lower().count('.') > 1:
            return 'WARNING', 'Potential double extension detected', file_hash, file_size
        
        # Suspicious filename
        if any(pattern in filename.lower() for pattern in SUSPICIOUS_PATTERNS):
            return 'WARNING', 'Suspicious filename pattern', file_hash, file_size
        
        return 'SAFE', 'File passed all security checks', file_hash, file_size
    
    def admin_required(f):
        def wrap(*args, **kwargs):
            if not session.get('admin'):
                flash('Admin login required!')
                return redirect(url_for('login'))
            return f(*args, **kwargs)
        wrap.__name__ = f.__name__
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
            if status != 'BLOCKED':
                ext = os.path.splitext(file.filename)[1]
                saved_filename = f"{uuid.uuid4().hex}{ext}"
                filepath = os.path.join(UPLOAD_FOLDER, saved_filename)
                try:
                    file.save(filepath)
                except OSError:
                    app.logger.exception('Failed to save uploaded file %s', file.filename)
                    flash('Could not save the uploaded file. Please try again.')
                    return redirect(request.url)
            
            scan = ScanHistory(
                original_filename=file.filename,
                saved_filename=saved_filename or 'N/A',
                extension=os.path.splitext(file.filename)[1],
                file_size=file_size,
                file_hash=file_hash or 'N/A',
                status=status,
                reason=reason
            )
            db.session.add(scan)
            try:
                db.session.commit()
            except SQLAlchemyError:
                db.session.rollback()
                app.logger.exception('Failed to record scan for %s', file.filename)
                if saved_filename:
                    _remove_upload(saved_filename)
                flash('Could not record the scan result. Please try again.')
                return redirect(request.url)
            
            flash(f'Scan result: {status} - {reason}')
            return redirect(url_for('result', scan_id=scan.id))
        
        return render_template('upload.html')
    
    @app.route('/result/<int:scan_id>')
    def result(scan_id):
        scan = ScanHistory.query.get_or_404(scan_id)
        return render_template('result.html', scan=scan)
    
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if request.method == 'POST':
            username = request.form.get('username', '')
            password = request.form.get('password', '')
            admin = Admin.query.filter_by(username=username).first()
            if admin and check_password_hash(admin.password_hash, password):
                session['admin'] = True
                flash('Login successful!')
                return redirect(url_for('dashboard'))
            flash('Invalid credentials! Demo: admin/password')
        return render_template('login.html')
    
    @app.route('/logout')
    def logout():
        session.pop('admin', None)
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
            cw.writerow([scan.id, scan.original_filename, scan.saved_filename, scan.extension, scan.file_size, scan.file_hash, scan.status, scan.reason, scan.scan_date])
        
        output = make_response(si.getvalue())
        output.headers["Content-Disposition"] = "attachment; filename=scan_history.csv"
        output.headers["Content-type"] = "text/csv"
        return output
    
    @app.route('/delete/<int:scan_id>', methods=['POST'])
    @admin_required
    def delete_scan(scan_id):
        scan = ScanHistory.query.get_or_404(scan_id)
        if scan.saved_filename != 'N/A':
            _remove_upload(scan.saved_filename)
        db.session.delete(scan)
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception('Failed to delete scan %s', scan_id)
            flash('Could not delete the record. Please try again.')
            return redirect(url_for('history'))
        flash('Record deleted successfully!')
        return redirect(url_for('history'))
    
    @app.route('/clear_history', methods=['POST'])
    @admin_required
    def clear_history():
        scans = ScanHistory.query.all()
        for scan in scans:
            if scan.saved_filename != 'N/A':
                _remove_upload(scan.saved_filename)
        ScanHistory.query.delete()
        try:
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            app.logger.exception('Failed to clear scan history')
            flash('Could not clear history. Please try again.')
            return redirect(url_for('history'))
        flash('All records cleared!')
        return redirect(url_for('history'))
    
    return app

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')

