"""
Helper script to create GitHub repo and push code.
Usage: python deploy.py
"""
import os
import sys
import subprocess
import json
import base64
import getpass
import re
from http.client import HTTPSConnection

def run(args, env=None, check=True):
    result = subprocess.run(args, capture_output=True, text=True, env=env, check=False)
    if check and result.returncode != 0:
        print(f"Error: {result.stderr}")
        sys.exit(1)
    return result.stdout.strip()

def main():
    token = os.environ.get('GITHUB_TOKEN')
    if not token:
        token = getpass.getpass("Enter your GitHub Personal Access Token with repository access: ").strip()
    
    username = os.environ.get('GITHUB_USERNAME')
    if not username:
        username = input("Enter your GitHub username: ").strip()
    if not re.fullmatch(r'[A-Za-z0-9-]{1,39}', username):
        print("Invalid GitHub username.")
        sys.exit(1)
    
    repo_name = "secure-file-upload-scanner"
    
    # Create repo via GitHub API
    print(f"Creating GitHub repo {repo_name}...")
    data = json.dumps({"name": repo_name, "private": False}).encode()
    connection = HTTPSConnection("api.github.com", timeout=30)
    try:
        connection.request(
            "POST",
            "/user/repos",
            body=data,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
                "User-Agent": "secure-file-upload-deploy",
            },
        )
        response = connection.getresponse()
        response_data = json.loads(response.read().decode())
        if 200 <= response.status < 300:
            repo_data = response_data
            print(f"Repo created: {repo_data['html_url']}")
        elif (
            response_data.get('errors')
            and response_data['errors'][0].get('message') == 'name already exists on this account'
        ):
            print("Repo already exists, proceeding...")
        else:
            print(f"GitHub API error: {response_data}")
            sys.exit(1)
    finally:
        connection.close()
    
    # Set remote and push
    remote_url = f"https://github.com/{username}/{repo_name}.git"
    run(["git", "branch", "-M", "main"])
    if run(["git", "remote", "get-url", "origin"], check=False):
        run(["git", "remote", "set-url", "origin", remote_url])
    else:
        run(["git", "remote", "add", "origin", remote_url])

    credentials = base64.b64encode(f"{username}:{token}".encode()).decode()
    git_env = os.environ.copy()
    git_env["GIT_CONFIG_COUNT"] = "1"
    git_env["GIT_CONFIG_KEY_0"] = "http.https://github.com/.extraHeader"
    git_env["GIT_CONFIG_VALUE_0"] = f"Authorization: Basic {credentials}"
    print("Pushing to GitHub...")
    run(["git", "push", "-u", "origin", "main"], env=git_env)
    print("Done! Your repo is at:")
    print(f"https://github.com/{username}/{repo_name}")

if __name__ == '__main__':
    main()
