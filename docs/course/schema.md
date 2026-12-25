# База данных Course Service

На схеме показаны все таблицы PostgreSQL и связи по внешним ключам. Для компактности оставлены только ключи и основные поля.

```mermaid
erDiagram
    courses ||--o{ enrollments : "набор студентов"
    courses ||--o{ assignments : "задания курса"
    assignments ||--o{ submissions : "попытки"
    submissions ||--o{ runs : "запуски проверки"
    submissions ||--o{ reviews : "оценки"
    assignments ||--o{ selections : "выбор студентов"
    submissions ||--o{ selections : "выбранная попытка"
    assignments ||--o{ outcomes : "итоги"
    submissions |o--o{ outcomes : "итоговая попытка"

    courses {
        uuid id PK
        uuid teacher_id
        text title
    }
    enrollments {
        uuid id PK
        uuid course_id FK
        uuid student_id
    }
    assignments {
        uuid id PK
        uuid course_id FK
        date date_start
        date date_end
        int attempts_limit
    }
    submissions {
        uuid id PK
        uuid assignment_id FK
        uuid student_id
        int number
        string revision
        uuid run_id
        float mark
    }
    runs {
        uuid id PK
        uuid submission_id FK
        int sequence
        string status
        jsonb artifact_urls
    }
    reviews {
        uuid id PK
        uuid submission_id FK
        string type
        float mark
    }
    selections {
        uuid id PK
        uuid assignment_id FK
        uuid student_id
        uuid submission_id FK
    }
    outcomes {
        uuid id PK
        uuid assignment_id FK
        uuid student_id
        uuid submission_id FK "может быть пустым"
        string status
    }
    requests {
        string id PK
        string operation
        jsonb response
    }
    outbox {
        uuid id PK
        string topic
        jsonb payload
        boolean sent
    }
    inbox {
        uuid id PK
        jsonb payload
    }
```

У студента может быть один выбор (`selections`) и один итог (`outcomes`) на задание. Итог бывает и без попытки, например если студент ничего не сдал.

Поле `submissions.run_id` указывает на текущий запуск. Эту связь поддерживает код сервиса. В БД внешний ключ есть только в обратную сторону, от `runs.submission_id` к `submissions.id`. Идентификаторы преподавателей и студентов приходят извне, поэтому таблицы пользователей здесь нет.

Три служебные таблицы работают без внешних ключей. В `requests` хранятся ответы на повторные запросы, в `outbox` — команды на проверку, в `inbox` — уже обработанные события.

[Миграции](../../course-service/migrations/versions/) · [Как работает сервис](course.md)
