# Secure File Upload Scanner

Cyber Security Software Engineering Internship Project using Python Flask.

## Features
- File upload with security scanning (extensions, size, double ext, suspicious names)
- SHA-256 hashing
- SQLite database for scan history
- Admin dashboard with stats, CSV export, delete
- Dark mode UI with Bootstrap 5
- Deployed on Render

## Local Setup
1. Create virtual environment:
   ```
   python -m venv venv
   venv\\Scripts\\activate  # Windows
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run app:
   ```
   python app.py
   ```
4. Open http://127.0.0.1:5000

Admin login: username `admin`, password `password`

## Security Rules
- Max 10MB
- Allowed: .pdf .docx .txt .jpg .jpeg .png
- Blocked: .exe .bat etc.
- Detects double extensions & suspicious names

## Render Deployment
1. Push to GitHub
2. New Web Service on render.com
3. Connect repo
4. Build: `pip install -r requirements.txt`
5. Start: `gunicorn app:app`

## Git Workflow
Regular commits with descriptive messages as per spec.

© 2024 Project
