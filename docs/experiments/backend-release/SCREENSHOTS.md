# Семь скриншотов ПЗ № 5

Скриншоты выполняются по реальным результатам. Терминал PowerShell, корень репозитория.
Текущий отдельный стенд: backend http://localhost:18082, MinIO API http://localhost:19000.
Пароли, JWT и подписанные ссылки в снимки не включать.

1. Открыть PR https://github.com/MaximB0nd/ai-stylist/pull/150 → Checks → Backend Release Package.
   Показать package-backend, успешный статус и commit. Ссылка запуска находится в results.json.
2. `python dist/pz05-final/manage.py verify`, затем `Invoke-RestMethod http://localhost:18082/version`
   и `Invoke-RestMethod http://localhost:18082/health | ConvertTo-Json -Depth 4`.
   Историческая первичная установка описана в PROTOCOL.md; не выдавать повторную проверку за новую чистую установку.
   Для личного повторения чистой установки сначала сохранить нужные данные и использовать отдельный стенд;
   не удалять рабочие тома проекта.
3. `python dist/pz05-final/probe.py check`: в кадре четыре результата доступа, включая owner_admin_login_denied.
4. `python dist/pz05-final/probe.py faults`: реальные остановки зависимостей и ответы 503/200.
5. `python dist/pz05-final/probe.py ttl`: expires=120, пять PNG и совпадение SHA-256.
6. Версия 1.0.1 через `/version`, затем `Get-FileHash dist/pz05-rc2/.env,dist/pz05-final/.env`
   и `python dist/pz05-final/probe.py check`. Значения секретов не выводить.
7. В отдельный новый каталог создать копию: `python dist/pz05-final/manage.py backup dist/pz05-backup-screenshot`.
   Дождаться завершения. Затем ПОСЛЕДОВАТЕЛЬНО:
   `python dist/pz05-final/probe.py damage`,
   `python dist/pz05-final/manage.py restore dist/pz05-backup-screenshot --confirm-lab-overwrite`,
   `python dist/pz05-final/probe.py check`.
   Скрин показывает 404 до восстановления и тот же UUID, photos=5, image_hashes_equal=true после.

Не запускать проверку и резервное копирование одновременно: обслуживание останавливает backend.
Восстановление переписывает только изолированные тома stylist-pz05. Обычная система проекта не затрагивается.
