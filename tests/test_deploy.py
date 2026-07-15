import json
from urllib.error import HTTPError

import pytest

import deploy


class FakeCompleted:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


class FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_run_returns_stripped_stdout(monkeypatch):
    monkeypatch.setattr(
        deploy.subprocess,
        "run",
        lambda *a, **k: FakeCompleted(returncode=0, stdout="  output\n"),
    )
    assert deploy.run("echo hi") == "output"


def test_run_exits_on_nonzero_returncode(monkeypatch):
    monkeypatch.setattr(
        deploy.subprocess,
        "run",
        lambda *a, **k: FakeCompleted(returncode=1, stderr="boom"),
    )
    with pytest.raises(SystemExit):
        deploy.run("false")


def test_main_creates_repo_and_pushes(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "tok")
    monkeypatch.setenv("GITHUB_USERNAME", "octocat")

    monkeypatch.setattr(
        deploy.request,
        "urlopen",
        lambda req: FakeResponse({"html_url": "https://github.com/octocat/repo"}),
    )

    calls = []
    monkeypatch.setattr(deploy, "run", lambda cmd: calls.append(cmd) or "")

    deploy.main()

    assert any("git push" in c for c in calls)
    assert any("git branch -M main" in c for c in calls)


def test_main_handles_existing_repo(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "tok")
    monkeypatch.setenv("GITHUB_USERNAME", "octocat")

    err = HTTPError(
        url="https://api.github.com/user/repos",
        code=422,
        msg="Unprocessable",
        hdrs=None,
        fp=None,
    )
    err.read = lambda: json.dumps(
        {"errors": [{"message": "name already exists on this account"}]}
    ).encode()

    def raise_existing(req):
        raise err

    monkeypatch.setattr(deploy.request, "urlopen", raise_existing)
    monkeypatch.setattr(deploy, "run", lambda cmd: "")

    # Should not raise despite the repo already existing.
    deploy.main()


def test_main_exits_on_other_api_error(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "tok")
    monkeypatch.setenv("GITHUB_USERNAME", "octocat")

    err = HTTPError(
        url="https://api.github.com/user/repos",
        code=401,
        msg="Unauthorized",
        hdrs=None,
        fp=None,
    )
    err.read = lambda: json.dumps({"message": "Bad credentials"}).encode()

    def raise_unauthorized(req):
        raise err

    monkeypatch.setattr(deploy.request, "urlopen", raise_unauthorized)
    monkeypatch.setattr(deploy, "run", lambda cmd: "")

    with pytest.raises(SystemExit):
        deploy.main()
