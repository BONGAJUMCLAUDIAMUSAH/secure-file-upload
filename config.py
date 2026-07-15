import os
import secrets

from dotenv import load_dotenv

load_dotenv()

# Security Rules
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.jpg', '.jpeg', '.png'}
BLOCKED_EXTENSIONS = {'.exe', '.bat', '.cmd', '.js', '.vbs', '.msi', '.sh', '.ps1'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
SUSPICIOUS_PATTERNS = ['virus', 'hack', 'malware', 'trojan']

# Folders
UPLOAD_FOLDER = 'uploads'
INSTANCE_FOLDER = 'instance'
DATABASE_FILE = os.path.join(INSTANCE_FOLDER, 'secure_scanner.db')

# Admin
ADMIN_USERNAME = os.environ.get('ADMIN_USERNAME', 'admin')
ADMIN_PASSWORD = os.environ.get('ADMIN_PASSWORD')

ENVIRONMENT = os.environ.get('APP_ENV') or os.environ.get('FLASK_ENV', 'development')
IS_PRODUCTION = ENVIRONMENT.lower() == 'production'


def get_secret_key():
    secret_key = os.environ.get('SECRET_KEY')
    if secret_key:
        return secret_key
    if IS_PRODUCTION:
        raise RuntimeError('SECRET_KEY must be set in production')
    return secrets.token_hex(32)

# App Config
class Config:
    SECRET_KEY = get_secret_key()
    SQLALCHEMY_DATABASE_URI = 'sqlite:///secure_scanner.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = UPLOAD_FOLDER
    MAX_CONTENT_LENGTH = MAX_FILE_SIZE + 1024  # Buffer
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    ALLOWED_EXTENSIONS = ALLOWED_EXTENSIONS
    BLOCKED_EXTENSIONS = BLOCKED_EXTENSIONS
    MAX_FILE_SIZE = MAX_FILE_SIZE
    SUSPICIOUS_PATTERNS = SUSPICIOUS_PATTERNS
