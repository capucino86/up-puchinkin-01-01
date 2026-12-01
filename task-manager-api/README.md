# Менеджер управления задачами

Учебный backend-проект для группы ИС 24/9-3. Стек: Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.x, SQLite, Pydantic 2, Argon2.

## Запуск на Windows через Git Bash

Откройте **Git Bash** в папке `task-manager-api` (в VS Code: Terminal → New Terminal, затем выберите Git Bash). Все команды ниже вводятся именно в Git Bash.

### 1. Проверить Python

```bash
py -3.11 --version
```

Если команда `py` не найдена, попробуйте:

```bash
python --version
```

Нужен Python 3.11 или новее.

### 2. Создать виртуальное окружение

Если работает команда `py`:

```bash
py -3.11 -m venv .venv
```

Если `py` не найдена, используйте:

```bash
python -m venv .venv
```

### 3. Активировать окружение

```bash
source .venv/Scripts/activate
```

В начале строки терминала должно появиться `(.venv)`. Если Git Bash сообщает, что файл не найден, проверьте, что виртуальное окружение создано в текущей папке проекта.

### 4. Установить зависимости

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 5. Запустить сервер

```bash
python -m uvicorn app.main:app --reload
```

Не закрывайте это окно Git Bash, пока работает сервер. Откройте в браузере:

- Swagger UI: http://127.0.0.1:8000/docs
- Проверка состояния: http://127.0.0.1:8000/api/health

Остановить сервер: `Ctrl + C`.

### 6. Запустить тесты

Откройте **второе** окно Git Bash в папке проекта. Активируйте окружение и запустите тесты:

```bash
source .venv/Scripts/activate
python -m pytest -q
```

Дополнительная проверка синтаксиса:

```bash
python -m compileall -q app tests
```

### Повторный запуск проекта

Каждый раз открывайте Git Bash в папке проекта, активируйте окружение и запускайте сервер:

```bash
source .venv/Scripts/activate
python -m uvicorn app.main:app --reload
```

Виртуальное окружение создаётся один раз. Файл базы данных `taskbox.db` и таблицы создаются автоматически при первом запуске; при повторных запусках данные сохраняются.

## Запуск на macOS/Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

## API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/health` | Проверка состояния |
| POST | `/api/users/register` | Регистрация |
| POST | `/api/auth/login` | Вход, выдача Bearer и Cookie |
| POST | `/api/auth/logout` | Выход и отзыв текущей сессии |
| GET | `/api/users/me` | Текущий профиль |
| PATCH | `/api/users/me` | Изменение имени |
| POST | `/api/tasks` | Создание задачи |
| GET | `/api/tasks` | Список, фильтры, поиск, пагинация |
| GET | `/api/tasks/{task_id}` | Получение задачи |
| PATCH | `/api/tasks/{task_id}` | Изменение задачи |
| DELETE | `/api/tasks/{task_id}` | Удаление задачи |

Статусы: `pending`, `in_progress`, `completed`. Приоритеты: `low`, `medium`, `high`. Срок `due_date` задаётся как `YYYY-MM-DD`.

## Авторизация

Один непрозрачный случайный токен действует 24 часа. В SQLite хранится только SHA-256 от токена. Токен можно передавать в заголовке `Authorization: Bearer <token>` или в HttpOnly Cookie `access_token`. При наличии заголовка Authorization он имеет приоритет. Выход отзывает только текущую сессию.

## Пример запросов

Регистрация и вход:

```json
{"username":"student01","password":"StrongPass123"}
```

Создание задачи:

```json
{"title":"Подготовить отчёт","description":"Оформить результаты практики","status":"pending","priority":"medium","due_date":"2026-12-01"}
```

Фильтрация: `/api/tasks?status=pending&priority=high&search=отчёт&limit=10&offset=0`.

## Ограничения учебной версии

Проект рассчитан на локальную демонстрацию. Перед публичным размещением потребуются дополнительные меры защиты (ограничение перебора, CSRF-защита для cookie-сценариев, HTTPS и управление секретами). JWT, refresh-токены, роли, frontend и развёртывание на сервере в ТЗ не требуются.
