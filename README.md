# Secure File Upload Scanner

Cyber Security Software Engineering Internship Project using Python Flask.

## Features
- File upload with security scanning (extensions, size, double ext, suspicious names)
- SHA-256 hashing
- SQLite database for scan history
- Admin dashboard with stats, CSV export, delete
- Dark mode UI with Bootstrap 5
- Ready for Render deployment

## Local Setup
1. Create virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate  # Windows
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file with strong, unique values:
   ```
   SECRET_KEY=replace-with-a-long-random-value
   ADMIN_USERNAME=admin
   ADMIN_PASSWORD=replace-with-a-strong-password
   ```
4. Run app:
   ```
   python app.py
   ```
5. Open http://127.0.0.1:5000

## Security Rules
- Max 10MB
- Allowed: .pdf .docx .txt .jpg .jpeg .png
- Blocked: .exe .bat etc.
- Detects double extensions & suspicious names

## Deploy to GitHub
Run the helper script. It reads the token without displaying it and does not store the token in the Git remote URL:
```bash
python deploy.py
```
It will prompt for your GitHub username and Personal Access Token (classic with `repo` scope), create the repository, and push the code.

Or manually:
1. Create a new public repo on GitHub named `secure-file-upload-scanner`
2. `git remote add origin https://github.com/YOUR_USERNAME/secure-file-upload-scanner.git`
3. `git branch -M main`
4. `git push -u origin main`

## Deploy to Render
### Option A: Blueprint (One-Click)
The `render.yaml` file is included. On Render, choose "Blueprint", connect your GitHub repo, and provide a strong `ADMIN_PASSWORD` when prompted.

### Option B: Manual Web Service
1. Go to [render.com](https://render.com) and create a New Web Service
2. Connect your GitHub repo `secure-file-upload-scanner`
3. Settings:
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app`
   - **Environment**: set strong `SECRET_KEY` and `ADMIN_PASSWORD` values
4. Click Create Web Service

Your app will be live at `https://secure-file-upload-scanner.onrender.com` (or similar).

## Git Workflow
Regular commits with descriptive messages as per spec.

© 2024 Project
