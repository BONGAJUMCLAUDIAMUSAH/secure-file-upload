import importlib

import config


def test_allowed_extensions_contents():
    assert config.ALLOWED_EXTENSIONS == {
        ".pdf",
        ".docx",
        ".txt",
        ".jpg",
        ".jpeg",
        ".png",
    }


def test_blocked_extensions_contents():
    for ext in (".exe", ".bat", ".cmd", ".js", ".vbs", ".msi", ".sh", ".ps1"):
        assert ext in config.BLOCKED_EXTENSIONS


def test_allowed_and_blocked_are_disjoint():
    assert config.ALLOWED_EXTENSIONS.isdisjoint(config.BLOCKED_EXTENSIONS)


def test_max_file_size_is_10mb():
    assert config.MAX_FILE_SIZE == 10 * 1024 * 1024


def test_suspicious_patterns():
    assert set(config.SUSPICIOUS_PATTERNS) == {"virus", "hack", "malware", "trojan"}


def test_database_file_path_under_instance_folder():
    assert config.DATABASE_FILE == "instance/secure_scanner.db"


def test_config_class_mirrors_module_constants():
    assert config.Config.MAX_FILE_SIZE == config.MAX_FILE_SIZE
    assert config.Config.ALLOWED_EXTENSIONS == config.ALLOWED_EXTENSIONS
    assert config.Config.BLOCKED_EXTENSIONS == config.BLOCKED_EXTENSIONS
    assert config.Config.SUSPICIOUS_PATTERNS == config.SUSPICIOUS_PATTERNS


def test_max_content_length_has_buffer_above_max_file_size():
    assert config.Config.MAX_CONTENT_LENGTH == config.MAX_FILE_SIZE + 1024


def test_config_defaults_when_env_absent(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    reloaded = importlib.reload(config)
    try:
        assert reloaded.Config.SECRET_KEY == "dev-secret-key-change-in-prod"
        assert (
            reloaded.Config.SQLALCHEMY_DATABASE_URI == "sqlite:///secure_scanner.db"
        )
        assert reloaded.Config.SQLALCHEMY_TRACK_MODIFICATIONS is False
    finally:
        importlib.reload(config)


def test_secret_key_reads_from_environment(monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "super-secret-from-env")
    reloaded = importlib.reload(config)
    try:
        assert reloaded.Config.SECRET_KEY == "super-secret-from-env"
    finally:
        monkeypatch.delenv("SECRET_KEY", raising=False)
        importlib.reload(config)
