# Скриншоти системи

Знімки для пояснювальної записки (методичка §3, п. 8). Знято з локального запуску (`runserver` + Vite) на демо-даних у dev-базі PostgreSQL: користувацький інтерфейс — 18.11.2026 у вікні 1440 × 900 (щільність 1,5×) та на телефоні 390 × 844 (3×); адмін-частину (Wagtail admin) перезнято 26.11.2026 у вікні 1440 × 900 (щільність 1,5×, світла тема; a03 — у вікні 1440 × 1600) під обліковим записом бізнес-адміністратора `phase6.admin@example.test` (група `Administrator`, не суперкористувач). Демо-користувачі мають адреси `@example.test`, тож реальних персональних даних на знімках немає.

## Користувацький інтерфейс

| Файл | Маршрут | Що показано | Вимоги |
|---|---|---|---|
| [01-login](01-login.png) | `/login` | Вхід | FR-002, A03 |
| [02-register](02-register.png) | `/register` | Реєстрація | FR-001, A02 |
| [03-home](03-home.png) | `/` | Головна з розділами | — |
| [04-profile](04-profile.png) | `/profile` | Профіль (стать, вік, вага, зріст, ціль) та історія ваги | FR-003/004, P01–P04 |
| [05-catalog-workouts](05-catalog-workouts.png) | `/catalog` | Бібліотека тренувань: кардіо, силові, йога; пошук і фільтр | FR-006/008/010, C01/C03 |
| [06-catalog-exercises](06-catalog-exercises.png) | `/catalog?view=exercises` | Вправи з довідковими MET (Compendium 2024) | FR-007/009/021, C02 |
| [07-workout-detail](07-workout-detail.png) | `/catalog/workouts/1` | Склад тренування, планування й завершення | C04 |
| [08-program-recommendation](08-program-recommendation.png) | `/programs/recommendation` | Рекомендація шаблону програми (Strategy) | FR-011/013, G01/G03 |
| [09-programs](09-programs.png) | `/programs` | Мої програми з прогресом | G02 |
| [10-program-detail](10-program-detail.png) | `/programs/3` | Активна програма: прогрес, поріг бонусу, склад | FR-014–016, G04/G08 |
| [11-composition-editor](11-composition-editor.png) | `/programs/3/workouts/7` | Редагування персонального складу | FR-012, G06 |
| [12-schedule-week](12-schedule-week.png) | `/schedule?week=2026-11-09` | Тиждень: завершені, скасоване, пропущене заняття | FR-017, S01 |
| [13-schedule-current](13-schedule-current.png) | `/schedule` | Поточний тиждень із запланованими заняттями | S01 |
| [14-slot-completed](14-slot-completed.png) | `/schedule/29` | Деталі завершеного заняття | S03 |
| [15-slot-missed](15-slot-missed.png) | `/schedule/30` | Пропущене заняття: завершити, скасувати, перенести | S03–S05 |
| [16-completion-form](16-completion-form.png) | `/schedule/31/complete` | Форма фактичного виконання (Template Method на сервері) | FR-018–020, E01 |
| [17-completion-result](17-completion-result.png) | `/completed/53` | Результат: бали, калорії | FR-021/030, E03 |
| [18-notifications](18-notifications.png) | `/notifications` | Нагадування про тренування | FR-023–026, N01–N03 |
| [19-progress](19-progress.png) | `/progress` | Розділ «Прогрес» | — |
| [20-statistics](20-statistics.png) | `/stats?…` | Статистика й **графік прогресу** (вага, активність по тижнях) — звіт 1 | FR-031/032, P05/R01 |
| [21-history](21-history.png) | `/history?…` | Історія тренувань із калоріями та балами | FR-022, E02 |
| [22-history-detail](22-history-detail.png) | `/history/53` | Незмінний факт виконання | E03 |
| [23-points](23-points.png) | `/points?…` | Бали та історія нарахувань | FR-030, M01/M02 |
| [24-achievements](24-achievements.png) | `/achievements` | П'ять досягнень (Observer) | FR-027, M03/M04 |
| [25-challenges](25-challenges.png) | `/challenges` | Доступні челенджі | FR-029, H01 |
| [26-my-challenges](26-my-challenges.png) | `/challenges?tab=mine…` | Мої челенджі з прогресом | H04 |
| [27-challenge-detail](27-challenge-detail.png) | `/challenges/5` | Деталі челенджу | H02/H03 |
| [28-leaderboard](28-leaderboard.png) | `/leaderboard?period=month` | Рейтинг за псевдонімами (лише opt-in) | FR-028/035, L01 |
| [29-settings](29-settings.png) | `/settings` | Псевдонім і участь у рейтингу | FR-028, A05/A06 |

## Мобільна версія

| Файл | Маршрут | Що показано |
|---|---|---|
| [m01-home](m01-home.png) | `/` | Головна, нижня навігація |
| [m02-schedule](m02-schedule.png) | `/schedule` | Розклад списком днів |
| [m03-statistics](m03-statistics.png) | `/stats?…` | Статистика й графіки |
| [m04-completion-form](m04-completion-form.png) | `/schedule/31/complete` | Форма виконання |
| [m05-more](m05-more.png) | `/more` | Розділ «Ще» |

## Адмін-частина (Wagtail admin)

Бізнес-адмінка — Wagtail 8.1 admin за адресою `/admin/` (рішення D-2026-11-26-W).

| Файл | Маршрут | Що показано | Вимоги |
|---|---|---|---|
| [a01-admin-index](a01-admin-index.png) | `/admin/` | Панель Wagtail адміністратора (група `Administrator`): блок «Огляд системи» з кількістю опублікованих/архівованих записів каталогу й челенджів та кнопки звітів | FR-005, FR-036–040 |
| [a02-admin-workouts](a02-admin-workouts.png) | `/admin/catalog/workouts/` | Тренування каталогу: категорія, ознака архівування, пошук і фільтри | FR-037 |
| [a03-admin-workout-edit](a03-admin-workout-edit.png) | `/admin/catalog/workouts/edit/1/` | Редагування тренування: значення, код і версія MET (Compendium 2024) та вкладена панель «Вправи тренування» | FR-037 |
| [a04-admin-exercises](a04-admin-exercises.png) | `/admin/catalog/exercises/` | Вправи з MET і кодами Compendium 2024 | FR-037 |
| [a05-admin-templates](a05-admin-templates.png) | `/admin/catalog/program-templates/` | Шаблони програм: ціль, рівень, тренувань на тиждень, статус | FR-038 |
| [a06-admin-challenges](a06-admin-challenges.png) | `/admin/engagement/challenges/` | Челенджі: період, тип і значення цілі, зняття з публікації | FR-039, BR-022 |
| [a07-admin-users](a07-admin-users.png) | `/admin/accounts/users/` | Користувачі: перегляд і деактивація без приватних полів | FR-036, BR-028 |
| [a08-report-popularity](a08-report-popularity.png) | `/admin/reports/workout-popularity/?start_date=2026-10-01&end_date=2026-11-26` | Звіт 2 «Популярність тренувань» (R02): період, діаграма та таблиця завершень за тренуваннями, експорт CSV | FR-033/040, R02 |
| [a09-report-activity](a09-report-activity.png) | `/admin/reports/average-activity/?start_date=2026-10-01&end_date=2026-11-26` | Звіт 3 «Середня активність» (R03) за період: діаграма двох середніх «Тренувань на одного користувача» і повна таблиця показників, експорт CSV | FR-034/040, R03 |
| [a10-admin-achievements](a10-admin-achievements.png) | `/admin/engagement/achievements/` | Досягнення: п'ять визначень BR-021 з кодами правил | FR-039, BR-021 |

## База даних

| Файл | Що показано |
|---|---|
| [b01-database-schema](b01-database-schema.png) | PostgreSQL 17: таблиці застосунку з кількістю колонок і рядків; колонки та обмеження CHECK/UNIQUE/FK для `completed_sessions`, `point_transactions`, `scheduled_sessions` |
