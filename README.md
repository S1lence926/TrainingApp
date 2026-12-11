# PULSE — запись на тренировки в фитнес-клубе

Учебный Django-проект по дисциплине «Рубежный контроль по Django»:
расписание групповых тренировок, онлайн-запись, личный кабинет клиента
и админ-панель тренера.

## Стек

- Python 3.10+ (проект проверен на Python 3.14)
- Django 5.2
- PostgreSQL + драйвер `psycopg` 3
- HTML/CSS без сторонних фреймворков
- Шрифт Manrope (Google Fonts, при отсутствии интернета используется системный)

## Что нужно установить

1. **Python 3.10+** — <https://www.python.org/downloads/>
   При установке на Windows включите `Add Python to PATH`.
2. **PostgreSQL 14+** — <https://www.postgresql.org/download/>
3. **Git** (если проект нужно клонировать) — <https://git-scm.com/>

Проверка:

```powershell
python --version
git --version
psql --version
```

> Если `psql` не находится, добавьте в `PATH` папку PostgreSQL, например
> `C:\Program Files\PostgreSQL\18\bin`, либо запускайте `psql` по полному пути:
> `& "C:\Program Files\PostgreSQL\18\bin\psql.exe" --version`.

## Быстрый старт (Windows / PowerShell)

### 1. Клонирование проекта

```powershell
git clone https://github.com/S1lence926/TrainingApp.git
cd TrainingApp
```

Если проект уже скачан, просто перейдите в его папку:

```powershell
cd C:\Users\Administrator\TrainingApp
```

### 2. База данных PostgreSQL

Создайте роль и базу из-под суперпользователя `postgres`:

```powershell
psql -U postgres -h 127.0.0.1 -c "CREATE ROLE fitness_club_user LOGIN PASSWORD 'change-me';"
psql -U postgres -h 127.0.0.1 -c "CREATE DATABASE fitness_club_db OWNER fitness_club_user;"
psql -U postgres -h 127.0.0.1 -c "ALTER ROLE fitness_club_user CREATEDB;"
```

`CREATEDB` нужен, чтобы `python manage.py test` мог создать временную тестовую базу.

Параметры по умолчанию:

| Параметр | Значение |
| --- | --- |
| База | `fitness_club_db` |
| Пользователь | `fitness_club_user` |
| Пароль | `change-me` |
| Хост / порт | `127.0.0.1:5432` |

Проверить подключение:

```powershell
psql -U fitness_club_user -h 127.0.0.1 -d fitness_club_db -c "SELECT 1;"
```

> Если роль или база уже существуют, PostgreSQL сообщит об ошибке —
> это нормально, просто переходите к следующему шагу.

### 3. Виртуальное окружение и зависимости

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

Если PowerShell запрещает запуск скриптов активации:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Либо активируйте окружение через `cmd`:

```cmd
.venv\Scripts\activate.bat
```

### 4. Миграции и демо-данные

```powershell
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Откройте <http://127.0.0.1:8000/>.

### 5. Тестовые аккаунты

| Логин | Пароль | Роль |
| --- | --- | --- |
| `client1` | `test12345` | клиент |
| `client2` | `test12345` | клиент |
| `admin` | `admin12345` | администратор |

Админ-панель: <http://127.0.0.1:8000/admin/>.

Демо-данные (`seed_data`) создают:

- двух клиентов (`client1`, `client2`);
- администратора `admin`;
- четыре тренировки: одну прошедшую, одну предстоящую
  с единственным свободным местом и две с несколькими местами.

## Настройки подключения к БД

Параметры читаются из переменных окружения. Значения по умолчанию
подходят для локального запуска.

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `POSTGRES_DB` | `fitness_club_db` | имя базы |
| `POSTGRES_USER` | `fitness_club_user` | пользователь БД |
| `POSTGRES_PASSWORD` | `change-me` | пароль |
| `POSTGRES_HOST` | `127.0.0.1` | хост |
| `POSTGRES_PORT` | `5432` | порт |
| `DATABASE_URL` | не задана | полная строка подключения (приоритетнее `POSTGRES_*`, удобно на Vercel) |
| `DJANGO_SECRET_KEY` | учебный ключ | секретный ключ Django |
| `DJANGO_DEBUG` | `True` | режим отладки |
| `DJANGO_ALLOWED_HOSTS` | `127.0.0.1,localhost` | разрешённые хосты |

Пример для PowerShell (другие логин/пароль):

```powershell
$env:POSTGRES_USER = "my_user"
$env:POSTGRES_PASSWORD = "my_password"
$env:POSTGRES_DB = "my_db"
python manage.py migrate
```

Чтобы не задавать переменные каждый раз, их можно добавить
в профиль PowerShell (`$PROFILE`). Например:

```powershell
# добавить в конец $PROFILE
$env:POSTGRES_USER = "fitness_club_user"
$env:POSTGRES_PASSWORD = "change-me"
```

## Полезные команды

```powershell
# проверить конфигурацию Django
python manage.py check

# применить миграции
python manage.py migrate

# заново наполнить демо-данными (без дублей)
python manage.py seed_data

# создать своего администратора
python manage.py createsuperuser

# запустить тесты
python manage.py test

# запустить сервер на другом порту
python manage.py runserver 127.0.0.1:8001

# собрать статику для production
python manage.py collectstatic
```

Полный сброс локальной базы (удалит всех пользователей и записи):

```powershell
python manage.py flush --noinput
python manage.py seed_data
```

## Деплой на Vercel

Проект уже подготовлен к Vercel:

- `ALLOWED_HOSTS` автоматически получает домен из `VERCEL_URL`
  (и разрешает `*.vercel.app`), поэтому `DisallowedHost` больше не возникает.
- `CSRF_TRUSTED_ORIGINS` автоматически получает `https://<домен>`
  и `https://*.vercel.app` — формы входа и записи работают по HTTPS.
- `DEBUG` на Vercel по умолчанию выключен (`False`).
- Статика (CSS, favicon) отдаётся через WhiteNoise, `collectstatic` не нужен.

### Демо-режим без базы

Если `DATABASE_URL` (и `POSTGRES_*`) не заданы, на Vercel автоматически
включается временный демо-режим:

- используется SQLite в `/tmp/trainingapp-demo.sqlite3`;
- при первом запросе автоматически применяются миграции и `seed_data`;
- доступны тестовые аккаунты `client1` / `client2` / `admin`;
- данные могут сброситься при холодном старте функции, поэтому это только
  для демонстрации интерфейса.

Как только вы добавите `DATABASE_URL`, приложение само переключится
на PostgreSQL — демо-режим отключится.

Проверить режим и состояние БД:

```text
https://<ваш-домен>.vercel.app/health/
```

Пример ответа демо-режима:

```json
{"status": "ok", "database": "ok", "mode": "demo-sqlite", "migrations": "ok", "workouts": 4}
```

### Переменные окружения на Vercel

Добавьте в **Project → Settings → Environment Variables**:

| Переменная | Значение |
| --- | --- |
| `DJANGO_SECRET_KEY` | длинная случайная строка |
| `DJANGO_DEBUG` | `0` |
| `DATABASE_URL` | строка подключения к облачному PostgreSQL |
| `DJANGO_ALLOWED_HOSTS` | необязательно; нужен только для своего домена |

`DATABASE_URL` поддерживается в формате:

```text
postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require
```

Подойдёт база из Vercel Marketplace (Neon, Supabase, Vercel Postgres).
Также поддерживаются переменные `POSTGRES_URL`, `POSTGRES_URL_NON_POOLING`,
`POSTGRES_PRISMA_URL`, `DATABASE_URL_UNPOOLED` и `NEON_DATABASE_URL` —
если интеграция Vercel создала одну из них, значение подхватится автоматически.
Альтернатива — задать `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`,
`POSTGRES_HOST`, `POSTGRES_PORT` и `POSTGRES_SSLMODE=require`.

### Миграции и данные для облачной базы

Локально укажите ту же облачную базу и примените миграции:

```powershell
$env:DATABASE_URL = "postgresql://USER:PASSWORD@HOST:5432/DBNAME?sslmode=require"
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_data
```

После этого сделайте Redeploy на Vercel.

> Если после деплоя всё ещё видите `DisallowedHost`, добавьте в Vercel
> переменную `DJANGO_ALLOWED_HOSTS` с точным доменом
> (`trainingapp-hazel-nine.vercel.app`) и переразверните проект.

## Возможности проекта

- **Расписание** — только предстоящие тренировки от ближайшей к позднейшей.
- **Поиск и фильтры** — по части названия и по направлению,
  по отдельности и вместе.
- **Сводка** — количество тренировок, сумма, среднее, минимум и максимум
  свободных мест через `aggregate()`. Пустая выборка показывает
  «Тренировки не найдены».
- **Счётчик записей** — `annotate(Count(...))`; отменённые записи
  не учитываются, тренировки без записей остаются со счётчиком 0.
- **Запись** — комментарий тренеру, проверка прошедшей тренировки,
  отсутствия мест и дублей; места уменьшаются через `F()`.
- **Конкурентность** — `select_for_update()` и частичный уникальный индекс
  защищают последнее место при одновременных запросах из двух браузеров.
- **Мои записи** — статус через `get_status_display()`, отмена записи,
  возврат места ровно один раз, возможность записаться снова.
- **Админ-панель** — список записей с тренировкой, клиентом, комментарием
  и статусом; фильтры по тренировке, статусу и направлению.

## Соответствие лабораторной работе

| Требование | Реализация |
| --- | --- |
| Модели тренировки и записи | `gym/models.py` |
| PostgreSQL | `fitness_club/settings.py`, `psycopg` |
| `choices` для статуса | `Booking.Status` (`active` / `cancelled`) |
| Регистрация моделей в админке | `gym/admin.py` |
| ListView / DetailView | `gym/views.py` |
| Поиск + фильтр по направлению | `WorkoutFilterForm`, `WorkoutListView` |
| Сводка `aggregate()` | `Count`, `Sum`, `Avg`, `Min`, `Max` |
| `annotate()` + `Count` | активные записи рядом с тренировкой |
| Запись через `request.user` | `book_workout` |
| Уменьшение мест через `F()` | `book_workout` |
| `get_status_display()` | «Мои записи» |
| Отмена и возврат места | `cancel_booking` |
| Фильтры в админке | `BookingAdmin` |

## Тесты

```powershell
python manage.py test
```

15 тестов покрывают:

- поиск и фильтр по направлению (по отдельности и вместе);
- сводку `aggregate()` и пустую выборку;
- подсчёт активных записей без отменённых;
- успешную запись и уменьшение свободных мест;
- сценарий «последнее место» для второго клиента;
- запрет записи на прошедшую тренировку и повторной записи;
- отмену записи с однократным возвратом места;
- повторную запись после отмены;
- запрет отмены прошедшей тренировки.

## Структура проекта

```
TrainingApp/
├── fitness_club/              настройки и корневые URL
│   ├── settings.py
│   └── urls.py
├── gym/                       основное приложение
│   ├── admin.py               админ-панель
│   ├── forms.py               регистрация, поиск, комментарий
│   ├── models.py              Workout, Booking
│   ├── views.py               расписание, запись, мои записи
│   ├── urls.py
│   ├── tests.py
│   ├── migrations/
│   ├── management/commands/
│   │   └── seed_data.py       демо-пользователи и тренировки
│   └── templates/gym/         расписание, тренировка, мои записи
├── templates/
│   ├── base.html              общий каркас и навигация
│   └── registration/          вход и регистрация
├── static/
│   ├── css/style.css          оформление (PULSE)
│   └── img/favicon.svg
├── manage.py
└── requirements.txt
```

## Типовые проблемы

**`psql` не является внутренней или внешней командой**  
Добавьте `C:\Program Files\PostgreSQL\<версия>\bin` в `PATH` или
запускайте по полному пути.

**`password authentication failed for user "fitness_club_user"`**  
Проверьте пароль и переменные `POSTGRES_*`. При необходимости смените пароль:

```powershell
psql -U postgres -h 127.0.0.1 -c "ALTER ROLE fitness_club_user WITH PASSWORD 'change-me';"
```

**`database "fitness_club_db" already exists`**  
База уже создана — пропустите создание и выполните `python manage.py migrate`.

**Порт 8000 занят**  
Запустите на другом порту: `python manage.py runserver 127.0.0.1:8001`.

**Не загружается CSS**  
Убедитесь, что `DEBUG=True` и сервер запущен из папки проекта.
Статика отдаётся автоматически только в режиме разработки.

**Windows Defender блокирует запись в `Documents`**  
Controlled Folder Access может запрещать создание файлов в `Documents`.
Разрешите `git.exe`, `python.exe`, `Code.exe` и терминал в
«Безопасность Windows → Защита от вирусов и угроз → Защита от программ-вымогателей»
или разместите проект вне `Documents`, например `C:\Users\<user>\TrainingApp`.

**Забыл пароль тестового пользователя**  
Перезапустите `python manage.py seed_data` — пароли `client1`, `client2`
и `admin` будут восстановлены.

## Лицензия

Учебный проект. Свободно используйте и изменяйте для обучения.
