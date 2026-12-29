# ПЗ № 5. Конфигурации и результаты проверок frontend

Исходный образ CI собран на c44e3704d878b950bec4f01ba429b832dd612959. Стадия сборки добавлена в [PR № 162](https://github.com/MaximB0nd/ai-stylist/pull/162) по [задаче № 161](https://github.com/MaximB0nd/ai-stylist/issues/161). Результат зафиксирован в [Docker Check](https://github.com/MaximB0nd/ai-stylist/actions/runs/52244140368).

| Работа | Файлы и наблюдения |
|---|---|
| Р3. Установка | Дополнение pz05-r3.compose.yml подключает загруженный образ frontend по SHA. После устранения сетевых сбоев запустились frontend, Backend Core, PostgreSQL, MinIO и nginx. ID контейнера frontend совпал с ID образа из пакета. Главная ответила HTTP 200. |
| Р4. Доступ | pz05-r4-access.ps1 принимает два аккаунта локального стенда. Гость получил HTTP 200 на главной и HTTP 401 при запросе профиля. Участник получил HTTP 200 на своём профиле и HTTP 403 на альбоме другого аккаунта. Владелец получил HTTP 200 на том же альбоме. |
| Р5. Совместимость | pz05-r5.compose.yml и pz05-r5-http/index.html. Независимый Python HTTP-сервер продолжил отвечать на 8080, а отдельный стек приложения ответил HTTP 200 на 8081. |
| Р6. Диагностика | В установленном контейнере generation_lab.py --check с GENERATION_LAB_MODE=full дал generation_check_completed и код 0. С GENERATION_LAB_MODE=invalid получено generation_check_failed с причиной и кодом 2. |
| Р7. Обновление | pz05-r7-image и pz05-r7.compose.yml. Учебный образ 1.0.1 использовал тот же SHA исходников. Проверка анкеты завершилась со статусом ok. nginx исходного стенда слушал 8081, главная ответила HTTP 200. |
| Р8. Восстановление | pz05-r8-restore.ps1 считывает тестовую запись в JSON, временно меняет название и восстанавливает его из файла. Сравнение всей восстановленной записи с копией дало True. |

Отчёт, снимки экрана, резервная копия базы, Docker-архивы и учётные данные хранятся отдельно. В комплекте нет файлов .env.

## Повторение на локальном стенде

Команды выполняются из корня репозитория в PowerShell. Нужен Docker Desktop с Compose, а для Р5 также отдельный Python HTTP-сервер.

    $lab = Join-Path (Get-Location) 'docs/pz05-frontend'
    $env:PZ05_FRONTEND_REVISION = 'c44e3704d878b950bec4f01ba429b832dd612959'
    $env:SECRET_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    $env:NGINX_PORT = '8080'
    $composeArgs = @('-p','ai-stylist-pz05-r3','-f','docker-compose.yml','-f',"$lab/pz05-r3.compose.yml")

1. Распакуйте внешний ZIP из Docker Check. Сравните SHA-256 файла .tar.gz с файлом .sha256 и загрузите архив командой docker load --input с путём к .tar.gz. Выполните docker compose @composeArgs config --quiet, docker compose @composeArgs build minio backend_core и docker compose @composeArgs up -d --no-build. Проверьте главную на localhost:8080 и версию командой docker compose @composeArgs exec -T frontend uv run --no-sync python generation_lab.py --version.
2. Создайте на локальном сайте два аккаунта. Запустите pz05-r4-access.ps1 с параметрами -ComposeArgs $composeArgs, -MemberEmail и -OwnerEmail. Пароли вводятся по запросу в PowerShell. Сценарий создаёт тестовый альбом владельца в изолированной базе.
3. Остановите nginx проекта Р3 командой docker compose @composeArgs stop nginx. Во втором окне запустите Python HTTP-сервер на 8080 с каталогом pz05-r5-http. Проверьте его ответ. Сформируйте отдельные аргументы Compose с проектом ai-stylist-pz05-r5 и файлами docker-compose.yml, pz05-r3.compose.yml и pz05-r5.compose.yml в указанном порядке. Запустите этот проект через up -d --no-build --pull never. Проверьте ответы на 8080 и 8081. Остановите копию Р5 и Python HTTP-сервер, затем запустите nginx Р3.
4. Запустите проверку анкеты через docker compose @composeArgs exec -T -e GENERATION_LAB_MODE=full frontend uv run --no-sync python generation_lab.py --check. Повторите с invalid. Сразу после каждой команды зафиксируйте $LASTEXITCODE.
5. Задайте NGINX_PORT=8081 и пересоздайте nginx через docker compose @composeArgs up -d --no-deps --no-build nginx. Соберите образ ai-stylist-frontend:pz05-1.0.1 из каталога pz05-r7-image с аргументом сборки FRONTEND_BASE=ai-stylist-frontend:<SHA>. Сохраните образ через docker save, запишите SHA-256 архива и загрузите архив через docker load. Добавьте к аргументам Р3 файл pz05-r7.compose.yml и выполните up -d --no-deps --no-build --pull never frontend. Проверьте версию 1.0.1, результат проверки анкеты и доступность главной на 8081.
6. Запустите pz05-r8-restore.ps1 с параметром -ComposeArgs и аргументами проекта Р3 с конфигурацией обновления. Скрипт сохраняет копию записи во временный каталог ОС. Сверьте исходное и восстановленное название, итог сравнения всей записи и SHA-256 копии.
