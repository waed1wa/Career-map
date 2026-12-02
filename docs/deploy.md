# Стенд: как поднять и как работает выкладка

Стенд — сервер в РФ (данные студентов не покидают страну, 152-ФЗ). Подойдёт любая виртуальная
машина с Ubuntu 22.04/24.04, 2 ядра и 4 ГБ памяти: Yandex Cloud, Selectel, VK Cloud
или сервер вуза. Нужен домен, например `karta.<ваш-домен>`, с A-записью на IP сервера.

## 1. Один раз на сервере

```bash
# Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER   # перелогиниться

# Код
git clone https://github.com/waed1wa/Career-map.git ~/karta
cd ~/karta
cp .env.example .env            # и заполнить: свой SECRET_KEY, пароли БД и MinIO, ключи LLM
mkdir -p deploy/certbot-www

# В deploy/nginx/edge.conf заменить karta.example.ru на свой домен (3 места)

# Сертификат HTTPS (Let's Encrypt), пока proxy ещё не запущен
sudo apt install -y certbot
sudo certbot certonly --standalone -d karta.<ваш-домен> -m <почта-команды> --agree-tos -n

# Запуск
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

Продление сертификата (раз в 90 дней certbot делает сам): `sudo certbot renew --webroot -w ~/karta/deploy/certbot-www`
и перезапуск proxy — добавить в cron раз в неделю:
```
0 4 * * 1 certbot renew --webroot -w /home/<user>/karta/deploy/certbot-www --quiet && docker restart karta-proxy-1
```

Тестовые аккаунты (на стенде только они, настоящих студентов до беты не заводим — Р-8):
```bash
export SEED_PASSWORD=<пароль, сообщить команде лично>
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -e SEED_PASSWORD api python -m app.modules.auth.seed
```

## 2. Автоматическая выкладка

После каждого зелёного CI на `master` GitHub сам заходит на сервер по SSH, забирает новый код
и пересобирает контейнеры (`.github/workflows/deploy.yml`). Миграции базы применяются при запуске
контейнера api. В конце выкладка проверяет `https://<домен>/api/health`; если стенд не ответил
за 5 минут, выкладка красная — смотрим логи: `docker compose logs api --tail 100`.

Отдельный ключ только для выкладки (на своём компьютере):
```bash
ssh-keygen -t ed25519 -f deploy_key -N ""
ssh-copy-id -i deploy_key.pub <user>@<сервер>
ssh-keyscan <сервер>            # вывод — в DEPLOY_KNOWN_HOSTS
```

Секреты репозитория (Settings → Secrets and variables → Actions → New repository secret):

| Секрет | Что положить |
|---|---|
| `DEPLOY_HOST` | IP или имя сервера |
| `DEPLOY_USER` | пользователь на сервере |
| `DEPLOY_SSH_KEY` | содержимое `deploy_key` (приватный ключ) |
| `DEPLOY_KNOWN_HOSTS` | вывод `ssh-keyscan` |
| `DEPLOY_PATH` | `/home/<user>/karta` |
| `DEPLOY_DOMAIN` | `karta.<ваш-домен>` |

Ключи LLM, пароли и `SECRET_KEY` живут только в `.env` на сервере — в GitHub их не кладём.

## 3. Что наружу, что нет

Наружу открыты только 80 и 443 (контейнер proxy). База, Redis, MinIO и API доступны только
внутри Docker — так задано в `docker-compose.prod.yml`.
