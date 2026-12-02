"""Тестовые аккаунты для стенда: создаются один раз, пароль не из репозитория."""

import pytest

from app.modules.auth.domain import AuthError
from app.modules.auth.ports import InMemoryUserRepository
from app.modules.auth.security import PasswordHasher, TokenService
from app.modules.auth.seed import TEST_USERS, main, seed_test_users
from app.modules.auth.service import AuthService


def service() -> AuthService:
    return AuthService(
        InMemoryUserRepository(),
        PasswordHasher(iterations=1_000),
        TokenService("test-secret-test-secret-test-secret", 3600),
    )


def test_creates_all_test_users_once():
    auth = service()

    assert seed_test_users(auth, "stand2026pass") == [email for email, _ in TEST_USERS]
    assert seed_test_users(auth, "stand2026pass") == []  # повторный запуск ничего не ломает


def test_test_users_can_log_in():
    auth = service()
    seed_test_users(auth, "stand2026pass")

    assert auth.login("test-organizer@example.com", "stand2026pass")


def test_only_example_com_addresses():
    """Тестовые письма не должны уйти настоящим людям."""
    assert all(email.endswith("@example.com") for email, _ in TEST_USERS)


def test_weak_password_is_rejected():
    with pytest.raises(AuthError):
        seed_test_users(service(), "123")


def test_main_requires_password(monkeypatch, capsys):
    monkeypatch.delenv("SEED_PASSWORD", raising=False)

    assert main() == 2
    assert "SEED_PASSWORD" in capsys.readouterr().out
