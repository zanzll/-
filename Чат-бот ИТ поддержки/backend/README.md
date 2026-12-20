# ИТ-поддержка: сервер

Требуется Python 3.11 или новее. На Windows можно дважды нажать `start.bat` в папке `backend`, дождаться запуска и открыть http://127.0.0.1:8000. Папки `backend` и `frontend` должны лежать рядом.

Для ручного запуска откройте PowerShell в папке проекта:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Откройте http://127.0.0.1:8000. Интерактивная документация API: http://127.0.0.1:8000/docs.

База `chat.db` создаётся миграцией. Ключ JWT берётся из переменной `JWT_SECRET` или создаётся при первом запуске в локальном файле `.jwt-secret`. Для другого файла базы задайте `DATABASE_URL` с адресом вида `sqlite+aiosqlite:///C:/path/chat.db` до миграции и запуска.

## Пример API

В новом PowerShell:

```powershell
$api = "http://127.0.0.1:8000"
$creds = @{ username = "student"; password = "Study-Pass-2026" } | ConvertTo-Json
$token = Invoke-RestMethod -Method Post -Uri "$api/auth/register" -ContentType "application/json" -Body $creds
$headers = @{ Authorization = "Bearer $($token.access_token)" }
$dialog = Invoke-RestMethod -Method Post -Uri "$api/chat/session" -Headers $headers
$message = @{ session_id = $dialog.id; text = "Wi-Fi" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$api/chat/message" -Headers $headers -ContentType "application/json" -Body $message
Invoke-RestMethod -Uri "$api/chat/history/$($dialog.id)" -Headers $headers
Invoke-RestMethod -Method Delete -Uri "$api/chat/history/$($dialog.id)" -Headers $headers
```

Для входа используйте такой же запрос с `/auth/login` вместо `/auth/register`.

## Тесты

Из папки `backend`:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```
