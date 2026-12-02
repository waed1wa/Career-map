"""Тестовые аккаунты для стенда (риск Р-8: на стенде только тестовые данные, а не настоящие студенты).

Запуск на сервере:
    export SEED_PASSWORD=...
    docker compose -f docker-compose.yml -f docker-compose.prod.yml \\
        exec -e SEED_PASSWORD api python -m app.modules.auth.seed

Можно запускать сколько угодно раз: уже созданные аккаунты пропускаются.
Пароль берём из переменной окружения, чтобы он не попал в репозиторий.
"""

import os
import sys

from app.modules.auth.domain import EmailTakenError
from app.modules.auth.service import AuthService

# Домен example.com зарезервирован для примеров — письма на него никогда никому не уйдут
TEST_USERS = [
    ("test-student@example.com", "student"),
    ("test-student-2@example.com", "student"),
    ("test-organizer@example.com", "organizer"),
]


def seed_test_users(service: AuthService, password: str) -> list[str]:
    """Создаёт тестовые аккаунты, которых ещё нет. Возвращает, кого создали."""
    created = []
    for email, role in TEST_USERS:
        try:
            service.register(email, password, role, consent=True)
        except EmailTakenError:
            continue
        created.append(email)
    return created


def main() -> int:
    password = os.environ.get("SEED_PASSWORD", "")
    if not password:
        print("Задайте пароль тестовых аккаунтов в переменной SEED_PASSWORD")
        return 2

    from app.core.config import get_settings
    from app.core.db import SessionLocal
    from app.modules.auth.security import PasswordHasher, TokenService
    from app.modules.auth.sql_repo import SqlUserRepository

    settings = get_settings()
    with SessionLocal() as session:
        service = AuthService(
            SqlUserRepository(session),
            PasswordHasher(),
            TokenService(settings.secret_key, settings.token_ttl_minutes * 60),
        )
        created = seed_test_users(service, password)
    print("Созданы:", ", ".join(created) if created else "ничего — все тестовые аккаунты уже есть")
    return 0


if __name__ == "__main__":
    sys.exit(main())
