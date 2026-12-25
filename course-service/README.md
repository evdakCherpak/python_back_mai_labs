# Course Service

Сервис хранит курсы, задания и попытки студентов. По каждой попытке можно посмотреть результаты автоматической проверки и отзыв преподавателя.

[Как работает сервис](../docs/course/course.md) · [Схема БД](../docs/course/schema.md) · [OpenAPI](openapi.yaml)

## Запуск в Docker

Все команды ниже выполняются из `course-service/`. Нужны Docker с Compose v2, Make и OpenSSL.

```sh
make init
make up
make ps
```

При первом запуске `make init` создаёт `.env` с паролем PostgreSQL и отдельными ключами для JWT и вебхуков. Если файл уже есть, команда его сохранит. При запуске через `make up` миграции применяются автоматически.

В [Swagger UI](http://127.0.0.1:8000/docs) нажмите **Authorize** и вставьте JWT без префикса `Bearer`. Сервис проверяет токены, но сам их не выдаёт. Для локальной конфигурации из `make init` нужен токен HS256, подписанный ключом `COURSE_JWT_KEY`.

Логи API можно посмотреть через `make logs SERVICE=course-service`. После правок кода снова выполните `make up`. Для остановки используйте `make down`.

## Разработка

Для работы с кодом установите Python 3.13 и uv, затем выполните `make install`.

| Команда | Что делает |
| --- | --- |
| `make unit` | Запускает модульные тесты без Docker |
| `make integration` | Проверяет API и интеграции с PostgreSQL и Redis через Testcontainers |
| `make e2e` | Поднимает отдельное окружение в Compose и проверяет полный сценарий сдачи |
| `make check` | Проверяет стиль, типы и покрытие тестами (минимум 75%) |
| `make ci` | Выполняет `make check` и `make e2e` |

Точка входа — [src/main.py](src/main.py). В [bootstrap.py](src/bootstrap.py) приложение подключает хранилище, кэш и маршруты. При изменении API стоит сверить [схемы запросов и ответов](src/web/schemas.py) с [openapi.yaml](openapi.yaml).
