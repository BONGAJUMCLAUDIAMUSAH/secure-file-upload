"""
Helper script to create GitHub repo and push code.
Usage: python deploy.py
"""
import os
import sys
import subprocess
import json

try:
    import urllib.request as request
    from urllib.error import HTTPError
except ImportError as e:
    print(f"Error: required standard library module unavailable: {e}")
    sys.exit(1)

def run(cmd):
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Error: {result.stderr}")
        sys.exit(1)
    return result.stdout.strip()

def main():
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        token = input("Enter your GitHub Personal Access Token (classic) with 'repo' scope: ").strip()
    
    username = os.environ.get('GITHUB_USERNAME')
    if not username:
        username = input("Enter your GitHub username: ").strip()
    
    repo_name = "secure-file-upload-scanner"
    
    # Create repo via GitHub API
    print(f"Creating GitHub repo {repo_name}...")
    data = json.dumps({"name": repo_name, "private": False}).encode()
    req = request.Request(
        "https://api.github.com/user/repos",
        data=data,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json"
        }
    )
    try:
        with request.urlopen(req) as resp:
            repo_data = json.loads(resp.read().decode())
            print(f"Repo created: {repo_data['html_url']}")
    except HTTPError as e:
        err = json.loads(e.read().decode())
        if err.get('errors') and err['errors'][0].get('message') == 'name already exists on this account':
            print("Repo already exists, proceeding...")
        else:
            print(f"GitHub API error: {err}")
            sys.exit(1)
    
    # Set remote and push
    remote_url = f"https://{username}:{token}@github.com/{username}/{repo_name}.git"
    run("git branch -M main")
    run(f"git remote add origin {remote_url} 2>nul || git remote set-url origin {remote_url}")
    print("Pushing to GitHub...")
    run("git push -u origin main")
    print("Done! Your repo is at:")
    print(f"https://github.com/{username}/{repo_name}")

if __name__ == '__main__':
    main()

