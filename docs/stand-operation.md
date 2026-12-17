# Развёртывание и сопровождение CareerMap (10–17 декабря 2026)

## Выполнено на стенде

- AdminVPS Promo: Ubuntu 24.04, 1 vCPU, 2 ГБ RAM, 30 ГБ NVMe, 499 руб./мес.; swap увеличен до 2 ГБ.
- Развёртывание в `/opt/careermap` через Docker Compose: PostgreSQL/pgvector, Redis, MinIO, FastAPI, Celery Worker, Celery Beat, frontend и Nginx proxy.
- Домен https://careermap.duckdns.org, сертификат Let's Encrypt, перенаправление HTTP на HTTPS; `certbot.timer` и deploy-hook для reload Nginx.
- Проверка 10 декабря: HTTP 301, HTTPS 200, `/api/health`: status ok, database true, redis true, environment production. Контейнеры около 457 МиБ, доступно 1,1 ГиБ RAM, 21 ГБ диска. Это не нагрузочный тест.
- MinIO собирается из `storage/Dockerfile` (уже присутствует в исходном архиве); публичный образ не скачивался. Для запуска Celery добавлена зависимость packaging. Архив передавался с Windows через SCP.
- Установлен счётчик Метрики 114996379 с добровольным согласием. Наличие кода в HTML подтверждено; поступление визитов не подтверждено. Вебвизор отключён.
- Форма обратной связи: анонимная запись оценок и комментариев в PostgreSQL, просмотр оператором через SSH. На 17 декабря в показанной выгрузке 6 обращений: 5 отзывов и 1 сообщение об ошибке, средняя оценка 4,33. Не считать тестовые записи независимыми пользовательскими отзывами.
- HH API возвращал HTTP 403 даже с корректным User-Agent. Причина отказа не установлена. Ссылка на hh.ru остаётся запасным вариантом; восстановление API не подтверждено.
- Обнаружена нежелательная публикация стартапа. Попытка удаления по целому числу не прошла: идентификатор UUID. Подготовлена адресная команда удаления; факт успешного удаления не подтверждён. Автоматическая модерация не реализована.

## Настройки стенда (не хранить секреты в Git)

Исходный шаблон `deploy/nginx/edge.conf` сохраняем универсальным. На новом сервере `python3 deploy/configure.py careermap.duckdns.org` запускается только при отсутствии `.env` и после проверки DNS. На действующем стенде повторно не генерировать пароли и не заменять рабочий `.env` или TLS-конфигурацию.

Для уже запущенного HTTP-стенда с доступным ACME webroot сертификат получен так:

```sh
certbot certonly --webroot -w /opt/careermap/deploy/certbot-www -d careermap.duckdns.org
```

После подключения сертификата проверять `nginx -t`, HTTP/HTTPS и API. Пример deploy-hook (устанавливается на VPS, не запускается из CI):

```sh
#!/bin/sh
cd /opt/careermap || exit 1
docker compose -f docker-compose.yml -f docker-compose.prod.yml exec -T proxy nginx -s reload
```

Путь: `/etc/letsencrypt/renewal-hooks/deploy/careermap.sh`, права 755. Проверка: `certbot renew --dry-run`. Успешный dry-run отдельно не зафиксирован.

## Диагностика

```sh
cd /opt/careermap
docker compose -f docker-compose.yml -f docker-compose.prod.yml ps -a
docker compose logs --tail=80 api worker beat
curl -I https://careermap.duckdns.org
curl -fsS https://careermap.duckdns.org/api/health
docker stats --no-stream
free -h
df -h
```

Перед удалением проекта проверять `SELECT id,title FROM projects;` и связанные заявки. Удалять только по проверенному UUID; не использовать массовое удаление. Для будущей версии нужна модерация.

## Получение статистики через SSH

На VPS в `/opt/careermap`. Команды только читают данные. Для отчёта преподавателю использовать агрегаты, без email, текстов резюме и идентификаторов пользователей.

```sh
docker compose exec -T db psql -U kk -d kk -c "SELECT COUNT(*) AS total, ROUND(AVG(rating),2) AS average FROM feedback;"
docker compose exec -T db psql -U kk -d kk -c "SELECT kind,rating,COUNT(*) FROM feedback GROUP BY kind,rating ORDER BY kind,rating;"
docker compose exec -T db psql -U kk -d kk -c "SELECT COUNT(*) AS saved_resumes FROM users WHERE NULLIF(BTRIM(resume),'') IS NOT NULL;"
```

`users.resume` — сохранённый текст профиля (миграция 0005), не число всех загрузок и не исходные файлы PDF/DOCX. Гостевые файлы удаляются после обработки. Перед запросом на другой версии проверить `\d users`.

Выгрузка статистики отзывов в CSV без комментариев:

```sh
umask 077
docker compose exec -T db psql -U kk -d kk -v ON_ERROR_STOP=1 -c "COPY (SELECT kind,rating,COUNT(*) AS total FROM feedback GROUP BY kind,rating ORDER BY kind,rating) TO STDOUT WITH (FORMAT CSV, HEADER, ENCODING 'UTF8');" > /root/feedback_stats.csv
```

Скачать через Windows PowerShell после выхода из SSH:

```powershell
scp root@careermap.duckdns.org:/root/feedback_stats.csv "$HOME\Downloads\feedback_stats.csv"
```

Excel: Данные → Из текстового/CSV-файла → UTF-8 (65001), запятая. Не коммитить CSV.

## Границы изменений

Ручная выкладка подтверждена журналом терминала, автоматическая выкладка GitHub Actions не подтверждена. Не публиковать реальные резюме, отзывы, пароли, токены, выгрузки БД, сертификаты и резервные копии. Для защиты использовать агрегаты и обезличенные данные. Настройка отзыва согласия на аналитику, политика конфиденциальности, цели SPA и антиспам остаются задачами.

Документация подготовлена по журналу работ Федотова с использованием ИИ-ассистента.
