import os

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
ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = 'password'  # Will be hashed in app

# App Config
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-prod'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///secure_scanner.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = UPLOAD_FOLDER
    MAX_CONTENT_LENGTH = MAX_FILE_SIZE + 1024  # Buffer
    ALLOWED_EXTENSIONS = ALLOWED_EXTENSIONS
    BLOCKED_EXTENSIONS = BLOCKED_EXTENSIONS
    MAX_FILE_SIZE = MAX_FILE_SIZE
    SUSPICIOUS_PATTERNS = SUSPICIOUS_PATTERNS
