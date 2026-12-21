# CompanyTasks

Учебное веб-приложение для назначения задач сотрудникам. Лабораторная работа № 4, вариант 3 — ролевая модель доступа (RBAC).

Сотрудники регистрируются и входят в аккаунт. Руководители назначают задачи и меняют их статус. Администратор управляет ролями сотрудников.

## Запуск

Нужен Docker с Docker Compose. Команды ниже рассчитаны на PowerShell 7 и запускаются из корня проекта.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Задайте параметры запуска в локальном `.env`.

- `SECRET_KEY` — случайный ключ JWT длиной от 32 байт. Например, можно сгенерировать ключ командой `[Convert]::ToHexString([System.Security.Cryptography.RandomNumberGenerator]::GetBytes(32))` и скопировать результат в `.env`.
- `INITIAL_ADMIN_LOGIN` и `INITIAL_ADMIN_PASSWORD` — логин и пароль первого администратора. Пароль должен содержать минимум 8 символов, включая заглавную и строчную буквы, цифру и специальный символ.
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` и `DATABASE_URL` — параметры PostgreSQL. Если меняете настройки PostgreSQL из шаблона, обновите и `DATABASE_URL`. В сети Docker адрес базы — `db:5432`.

```powershell
docker compose up --build
```

При запуске backend применяет миграции Alembic. Они создают таблицы, заполняют роли и права и добавляют первого администратора при начальной настройке базы. Повторный запуск использует данные из тома `postgres_data`.

- [Сайт](http://127.0.0.1:5173/)
- [Регистрация](http://127.0.0.1:5173/register) и [вход](http://127.0.0.1:5173/login)
- [Документация API](http://127.0.0.1:8000/docs)

Для подключения к PostgreSQL с Windows используйте `127.0.0.1:5433` и имя базы, пользователя и пароль из `.env`. Для остановки контейнеров с сохранением данных используйте `docker compose down`.

## Структура проекта

| Путь | Назначение |
|---|---|
| [`backend/app/`](backend/app/) | API FastAPI, модели SQLAlchemy, регистрация, вход, задачи и роли |
| [`backend/migrations/`](backend/migrations/) | Миграции Alembic, начальное заполнение ролей и создание первого администратора |
| [`backend/tests/`](backend/tests/) | Интеграционные тесты на pytest |
| [`frontend/src/`](frontend/src/) | Интерфейс на React и TypeScript с Vite |
| [`docker-compose.yml`](docker-compose.yml) | Сервисы frontend, backend и PostgreSQL |
| [`.env.example`](.env.example) | Шаблон локальных настроек |
| [`Отчет.docx`](Отчет.docx) | Отчёт и скриншоты демонстрации |

## Роли и права

Пользователь связан с ролями через таблицу `user_roles`, а роли связаны с правами через `role_permissions`. Если ролей несколько, сервер учитывает права каждой из них.

| Действие | `user` | `moderator` | `admin` |
|---|---|---|---|
| Чтение задач (`tasks:read`) | Только назначенные ему | Все | Все |
| Создание и выбор исполнителя (`tasks:create`) | — | Да | Да |
| Редактирование (`tasks:update`) | — | Да | Да |
| Удаление (`tasks:delete`) | — | — | Да |
| Назначение и снятие ролей (`roles:manage`) | — | — | Да |

Для демонстрации зарегистрируйте сотрудника и войдите как администратор. Создайте задачу с этим сотрудником в качестве исполнителя. В аккаунте сотрудника будет доступен просмотр назначенной задачи. Добавьте ему роль `moderator` в разделе «Роли сотрудников» и обновите страницу сотрудника. Появятся создание и редактирование задач. Удаление и управление ролями доступны администратору.

## API

| Метод и путь | Назначение | Доступ |
|---|---|---|
| `GET /api/health` | Проверить доступность API | Все |
| `POST /api/register` | Зарегистрировать пользователя с ролью `user` | Все |
| `POST /api/login` | Получить JWT | Все |
| `GET /api/me` | Получить профиль, роли и права | Пользователь с действующим JWT |
| `GET /api/tasks` | Получить доступные задачи | По матрице прав |
| `POST /api/tasks` | Создать задачу | `moderator`, `admin` |
| `PUT /api/tasks/{task_id}` | Обновить задачу | `moderator`, `admin` |
| `DELETE /api/tasks/{task_id}` | Удалить задачу | `admin` |
| `GET /api/users` | Получить список сотрудников | `moderator`, `admin` |
| `PUT /api/users/{user_id}/roles` | Заменить набор ролей сотрудника | `admin` |

При регистрации логин должен содержать от 3 до 32 символов из латинских букв, цифр и `.`, `_`, `-`. Пароль проверяется по тем же правилам длины и состава, что и пароль первого администратора. Успешная регистрация возвращает `201`, ошибки валидации — `422`, занятый логин — `409`. Защищённые маршруты возвращают `401`, если действующего токена нет, и `403`, если у пользователя нет нужного права.

### Примеры запросов через curl

Регистрация сотрудника, вход и получение профиля. Логин в примере генерируется для каждого запуска, чтобы его можно было повторить.

```powershell
$api = 'http://127.0.0.1:8000/api'
$employee = @{
    login = 'employee-' + [guid]::NewGuid().ToString('N').Substring(0, 8)
    password = 'DemoPass1!'
} | ConvertTo-Json -Compress

$employee | curl.exe --fail-with-body -sS --json '@-' "$api/register"
$token = ($employee | curl.exe --fail-with-body -sS --json '@-' "$api/login" |
    ConvertFrom-Json).access_token
$userAuth = "Authorization: Bearer $token"
$userId = (curl.exe --fail-with-body -sS -H $userAuth "$api/me" | ConvertFrom-Json).id
```

Вход администратора, назначение роли и операции с задачей. Введите логин и пароль первого администратора из локального `.env`.

```powershell
$admin = @{
    login = (Read-Host 'Логин администратора')
    password = (Read-Host 'Пароль администратора' -MaskInput)
} | ConvertTo-Json -Compress
$adminToken = ($admin | curl.exe --fail-with-body -sS --json '@-' "$api/login" |
    ConvertFrom-Json).access_token
$adminAuth = "Authorization: Bearer $adminToken"

@{ roles = @('user', 'moderator') } | ConvertTo-Json -Compress |
    curl.exe --fail-with-body -sS -X PUT -H $adminAuth --json '@-' "$api/users/$userId/roles"

$task = @{ title = 'Prepare report'; assignee_id = $userId; status = 'new' }
$taskId = ($task | ConvertTo-Json -Compress |
    curl.exe --fail-with-body -sS -H $adminAuth --json '@-' "$api/tasks" | ConvertFrom-Json).id

curl.exe --fail-with-body -sS -H $userAuth "$api/tasks"

$task.status = 'done'
$task | ConvertTo-Json -Compress |
    curl.exe --fail-with-body -sS -X PUT -H $adminAuth --json '@-' "$api/tasks/$taskId"

# Попытка удаления от модератора возвращает 403
curl.exe -sS -i -X DELETE -H $userAuth "$api/tasks/$taskId"

# Удаление от администратора возвращает 204
curl.exe --fail-with-body -sS -i -X DELETE -H $adminAuth "$api/tasks/$taskId"
```

## Безопасность: что сделано

- Пароли хранятся как хэши Argon2id. Библиотека генерирует соль для каждого пароля. Параметры хэширования задаются через `ARGON2_TIME_COST`, `ARGON2_MEMORY_COST` и `ARGON2_PARALLELISM`.
- Логин защищён ограничением уникальности в PostgreSQL. При попытке повторной регистрации API возвращает `409`.
- JWT подписывается ключом из `SECRET_KEY` и действует один час. Сервер проверяет подпись и срок действия токена, а роли и права читает из базы при каждом защищённом запросе.
- Только администратор может менять набор ролей. Сервер требует хотя бы одну роль у сотрудника и блокирует снятие роли у последнего администратора.
- Backend записывает структурированные события регистрации уровней INFO и ERROR. В логах отмечаются успешная регистрация, занятый логин, ошибки валидации и сбои регистрации. Пароли и JWT в этих событиях отсутствуют. Запросы к `/api/login` видны в журнале доступа Uvicorn по HTTP-статусу.
- Файл `.env` с локальными секретами исключён из Git. В репозитории есть шаблон `.env.example`.

```powershell
docker compose logs -f backend
```

## Автотесты

Пять тестов pytest проверяют успешную регистрацию с хэшем пароля и ролью `user`, занятый логин, слабый пароль, разрешённый и запрещённый доступ к задачам и управление ролями. Тесты обращаются к отдельной базе PostgreSQL, а изменения каждого теста откатываются.

Тестовую базу достаточно создать один раз.

```powershell
docker compose up -d --wait db
docker compose exec -T db sh -c 'createdb -U "$POSTGRES_USER" company_tasks_test'
```

Если изменили учётные данные PostgreSQL, подставьте их в `$testUrl`. В тестовой базе достаточно миграции `0002_seed_roles`, поскольку тесты сами создают нужные аккаунты.

```powershell
$testUrl = 'postgresql+psycopg://company_tasks:dev_password@db:5432/company_tasks_test'
docker compose run --rm --build -e "DATABASE_URL=$testUrl" -e "TEST_DATABASE_URL=$testUrl" backend sh -c 'alembic upgrade 0002_seed_roles && pip install -r requirements-dev.txt && python -m pytest -q'
```

Результат проверки — `5 passed`.
