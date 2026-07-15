from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import check_password_hash, generate_password_hash
from config import ADMIN_USERNAME, ADMIN_PASSWORD

db = SQLAlchemy()

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    @classmethod
    def ensure_admin(cls):
        if not ADMIN_PASSWORD:
            raise RuntimeError('ADMIN_PASSWORD must be set')

        admin = cls.query.filter_by(username=ADMIN_USERNAME).first()
        if not admin:
            admin = cls(
                username=ADMIN_USERNAME,
                password_hash=generate_password_hash(ADMIN_PASSWORD),
            )
            db.session.add(admin)
            db.session.commit()
        elif not check_password_hash(admin.password_hash, ADMIN_PASSWORD):
            admin.password_hash = generate_password_hash(ADMIN_PASSWORD)
            db.session.commit()

class ScanHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_filename = db.Column(db.String(255), nullable=False)
    saved_filename = db.Column(db.String(255), nullable=False)
    extension = db.Column(db.String(10), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    file_hash = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(20), nullable=False)  # SAFE, WARNING, BLOCKED
    reason = db.Column(db.String(255))
    scan_date = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Scan {self.id}: {self.original_filename} - {self.status}>'
