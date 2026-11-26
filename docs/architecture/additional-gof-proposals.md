# Додаткові GoF-патерни: State, Prototype, Builder, Facade, Decorator, Chain of Responsibility

## 1. Мета й статус

Цей документ спирається на [вимоги](../analysis/requirements.md), [бізнес-правила](../analysis/business-rules.md), [доменну модель](./domain-model.md), [ERD](./erd.md), [архітектурні принципи](./design-principles.md) і [UML Class Diagram](../diagrams/class-diagram.drawio), зокрема сторінку «05 · Додаткові GoF-патерни» ([PNG](../diagrams/class-diagram-gof-additional.png)).

Статус документа — **IMPLEMENTED; D-2026-11-26**. 26.11.2026 вимогу курсової оновлено: проєкт має застосовувати **щонайменше шість** GoF-патернів. Користувач обрав дев'ять: до трьох уже реалізованих базових патернів додано шість, описаних нижче (NFR-007). Кожен додатковий патерн переносить у явні ролі логіку, яка вже існувала в коді, а не додає нову функцію. REST-контракти, статус-коди, коди помилок, записи в БД, порядок блокувань `UserProgram → ScheduledSession → решта` і схема PostgreSQL не змінюються; нових міграцій і залежностей немає.

## 2. Склад GoF-патернів проєкту

| Патерн | Колір UML (fill / stroke) | Модуль і файл | Сценарій | Статус |
|---|---|---|---|---|
| `Strategy` | `#F8B4B4` / `#B42318` | `planning/strategies.py` | Добір `ProgramTemplate` за ціллю, рівнем і частотою (FR-011, BR-005). | Базовий; D-2026-10-27 |
| `Template Method` | `#FFE066` / `#B08800` | `execution/processors.py` | Спільна перевірка, типова валідація й нормалізація результатів вправ (FR-019, BR-033). | Базовий; D-2026-10-27 |
| `Observer` | `#8FE3A6` / `#1E7B3C` | `engagement/events.py`, `engagement/handlers.py` | Реакції на `WorkoutCompleted`: бали, досягнення, челенджі (FR-018/027, BR-030). | Базовий; D-2026-10-27 |
| `State` | `#A5C8FF` / `#1F4E9A` | `planning/program_states.py` | Життєвий цикл `UserProgram`: редагування, планування, активація, архівація, E01, закриття (BR-006/007, AR-03/04). | Додатковий; D-2026-11-26 |
| `Prototype` | `#D7B8FF` / `#6B3FA0` | `planning/prototypes.py` | Глибока копія `ProgramTemplate` у незалежний `UserProgram` (FR-011, OQ-03). | Додатковий; D-2026-11-26 |
| `Facade` | `#FFC48A` / `#B45309` | `execution/services.py` | Єдиний вхід E01 над підсистемою завершення заняття (FR-018–022, BR-030). | Додатковий; D-2026-11-26 |
| `Builder` | `#8DE0E6` / `#0E7480` | `execution/builders.py` | Покрокове створення незмінного `CompletedSession` і `ExerciseResult` (FR-018/019, BR-029). | Додатковий; D-2026-11-26 |
| `Decorator` | `#FFB3DE` / `#A3146B` | `engagement/events.py` | After-commit і ізоляція збоїв необов'язкових Observer-обробників (BR-030). | Додатковий; D-2026-11-26 |
| `Chain of Responsibility` | `#C9D98A` / `#5B6B12` | `engagement/policies.py` | Перевірка п'яти правил досягнень (FR-027, BR-021). | Додатковий; D-2026-11-26 |

Базові патерни детально описано в [доменній моделі](./domain-model.md) §14 і [бізнес-правилах](../analysis/business-rules.md) §10. Django Signals, ORM, REST serializers, Service Layer і registry процесорів самі по собі не рахуються як GoF-патерни.

## 3. `State` — життєвий цикл персональної програми

**Проблема в коді.** Правила життєвого циклу `UserProgram` були розкидані як умови `if program.is_archived or program.status == ...` у `ProgramPlanningService` (`update_user_program_info`, `replace_workout_composition`, `activate_user_program`, `archive_user_program`, `create_scheduled_session`, `reschedule_session`, `cancel_scheduled_session`), у `evaluate_program_completion` (`planning/program_completion.py`) та в `WorkoutCompletionService` (E01 приймає лише `active` і не архівовану програму). Та сама матриця «стан × операція» повторювалася в трьох модулях, а зміна правила вимагала синхронних правок кількох сервісів.

**Учасники.**

| GoF-роль | Клас | Stereotype на UML |
|---|---|---|
| Context | `ProgramLifecycle(program)` — тримає `program` і поточний `state`, делегує кожну операцію, має `transition_to(state)` | `«context»` |
| State | `ProgramState` (ABC): `ensure_editable()`, `ensure_can_schedule()`, `activate(...)`, `archive(...)`, `accepts_workouts()`, `complete(...)`; за замовчуванням операцію заборонено | `«state»` |
| Concrete State | `DraftProgramState`, `ActiveProgramState`, `CompletedProgramState`, `ArchivedProgramState` | `«concrete state»` |
| Фабрична функція стану | `program_state_for(program)` — прапорець `is_archived` має пріоритет над `status` | — |

**Матриця поведінки.**

| Операція | Draft | Active | Completed | Archived |
|---|---|---|---|---|
| `ensure_editable()` (інфо й склад) | дозволено | дозволено | `InvalidProgramState` | `InvalidProgramState` |
| `ensure_can_schedule()` (S02/S03/S05) | дозволено | дозволено | `InvalidProgramState` | `InvalidProgramState` |
| `activate(initial_count, now)` | `ValidationError` при `initial_count < 1`; інакше `active`, `activated_at`, `bonus_target_sessions = max(3, initial_count)` → Active | `InvalidProgramState` | `InvalidProgramState` | `InvalidProgramState` |
| `archive(has_planned_sessions)` | `PlannedSessionsExist` за persisted planned; інакше `is_archived=true` → Archived | `InvalidProgramState` | `is_archived=true` → Archived | ідемпотентний no-op |
| `accepts_workouts()` (E01) | `false` | `true` | `false` | `false` |
| `complete(completed_at, total, completed)` | `false` | snapshot завершення лише за `total > 0` і `completed == total` → Completed, `true` | `false` | `false` |

`InvalidProgramState` відповідає `409 invalid_state`, `PlannedSessionsExist` — `409 planned_sessions_exist` (AR-04). У E01 `WorkoutCompletionService` за `not ProgramLifecycle(program).accepts_workouts()` і далі піднімає власну `InvalidCompletionState` (AR-03). `evaluate_program_completion` зберігає сигнатуру й тип результату: рахує слоти і делегує перехід `ProgramLifecycle(program).complete(...)`. Порядок помилок у кожному сервісі збережено: наприклад, S05 для вже `cancelled` слота повертає відповідь, а для `completed` слота піднімає помилку ще до перевірки стану програми.

**Інтеграція з базовими патернами.** `State` викликається всередині `Facade` E01 (перевірка `accepts_workouts()` і закриття програми після факту) та в `ProgramPlanningService`; `Observer` отримує вже обчислений прапорець `program_completed` у `WorkoutCompleted`. Об'єкти станів не зберігаються в БД: вони відтворюються з наявних `status` і `is_archived`, тому таблиця станів чи міграція не потрібні, а `missed` для слотів лишається похідною характеристикою (BR-008).

**Компроміси.** Чотири класи станів і контекст замість кількох умов; новий стан (наприклад, пауза) потребуватиме бізнес-рішення, нового класу та, можливо, міграції для значення `status`. Об'єкт стану живе лише в межах однієї операції під lock `UserProgram`, тому конкурентність і далі забезпечують `select_for_update()` та повторне читання стану в сервісі, а не сам патерн.

**Тест:** `backend/planning/tests/test_program_states.py` — матриця 4 стани × операції (дозволено / яка помилка / підсумкові `status` і `is_archived`) та переходи `activate` і `complete` на реальних рядках PostgreSQL.

## 4. `Prototype` — незалежна копія шаблону програми

**Проблема в коді.** `ProgramSelectionService.create_user_program_from_template` (G03) поруч із блокуванням, перевіркою придатності та `RecommendationMismatch` вбудовано копіював три рівні: `ProgramTemplate → ProgramTemplateWorkout → WorkoutExercise` у `UserProgram → UserProgramWorkout → UserProgramExercise`. Знання про те, які поля копіюються на кожному рівні, змішувалося з правилами вибору шаблону.

**Учасники.**

| GoF-роль | Клас | Stereotype на UML |
|---|---|---|
| Prototype | `ProgramPrototype` (Protocol) з `clone(*, user) -> UserProgram` | `«prototype»` |
| Concrete Prototype | `ProgramTemplatePrototype(template)` — створює draft `UserProgram` з тими самими полями, що й раніше, і делегує кожне тренування | `«concrete prototype»` |
| Concrete Prototype (рівень тренування) | `TemplateWorkoutPrototype(ptw).clone_into(user_program)` — створює `UserProgramWorkout` зі snapshot назви/категорії й делегує вправи | `«concrete prototype»` |
| Concrete Prototype (рівень вправи) | `WorkoutExercisePrototype(we).clone_into(user_program_workout)` — копіює позицію й рекомендовані значення | `«concrete prototype»` |
| Client | `ProgramSelectionService` — після lock і перевірок викликає `ProgramTemplatePrototype(winner).clone(user=user)` | — |

Тренування і вправи копіюються в порядку `(position, id)`; використовуються вже prefetched зв'язки, тому кількість запитів не зростає понад самі вставки.

**Інтеграція з базовими патернами.** `Strategy` визначає, *який* шаблон переміг, а `Prototype` — *як* із нього отримати незалежну копію. Створена програма стартує в `DraftProgramState`, далі нею керує `State`. Посилання `source_program_template` і `source_workout` зберігаються для звітів популярності (BR-020).

**Компроміси.** Класичний GoF `Prototype` клонує об'єкт того самого класу; тут прототип клонує спільне визначення каталогу в персональну модель іншого класу й одразу зберігає копію в БД. Таке відхилення свідоме: каталог і персональна програма мають різні життєві цикли (OQ-03), а копія має бути незалежною від подальших змін шаблону. Ціна — три невеликі класи, які треба оновлювати при появі нових копійованих полів.

**Тест:** `backend/planning/tests/test_prototypes.py` — копія глибока й незалежна (назви, категорії, позиції, рекомендовані значення збігаються), подальші зміни шаблону або копії не впливають одне на одне, дві копії незалежні.

## 5. `Facade` — єдиний вхід сценарію E01

**Проблема в коді.** Завершення заняття торкається багатьох підсистем: ідемпотентності за `Idempotency-Key`, вибору джерела складу, процесорів `Template Method`, `CaloriesEstimator`, збереження факту, `ReminderService`, закриття програми й Observer dispatcher. Без явної межі views або інші клієнти могли б почати викликати ці частини напряму й порушити порядок транзакції BR-030.

**Учасники.**

| GoF-роль | Клас | Stereotype на UML |
|---|---|---|
| Facade | `WorkoutCompletionService` — публічні `complete()` і `response_data()` | `«facade»` |
| Підсистема | `PROCESSORS` / `ExerciseResultProcessor`, `CaloriesEstimator`, `CompletedSessionBuilder`, `ReminderService`, `ProgramLifecycle`, `evaluate_program_completion`, `WorkoutCompletedDispatcher` | — |
| Client | E01 view у `execution/views.py` | — |

Довге тіло розбито на приватні кроки (`_resolve_source`, `_validate_results`, `_estimate_calories`, `_close_slot_and_program`, `_publish`), а `complete()` лишається єдиним місцем, яке відкриває `atomic()` і задає порядок: idempotency → lock програми й слота → перевірка стану → валідація результатів → факт і snapshots → закриття слота/програми → обов'язкові обробники → commit → необов'язкові обробники. Views не імпортують processors, builders чи dispatcher.

**Інтеграція з базовими патернами.** Фасад є клієнтом `Template Method` (валідація), `State` (`accepts_workouts()`, `complete()`), `Builder` (запис факту) і publisher для `Observer` (`WorkoutCompleted`).

**Компроміси.** Фасад концентрує координацію й ризикує стати God Service ([принципи](./design-principles.md) §6). Тому він не містить формул, типової валідації чи SQL-звітів — лише порядок кроків і межу транзакції; усі правила делеговано підсистемі.

**Тест:** наявні `backend/execution/tests/test_phase7_api.py` і `backend/execution/tests/test_phase7_matrix.py` перевіряють E01 через фасад: ідемпотентний повтор, конфлікт ключа, стани програми й слота, відкат при збої обов'язкового обробника.

## 6. `Builder` — незмінний факт завершення

**Проблема в коді.** `WorkoutCompletionService._complete_atomic` вбудовано заповнював близько 25 snapshot-полів `CompletedSession` (джерело, програма, слот, назва й категорія виконаного тренування, вага, оцінка калорій і причина її відсутності, ключ і fingerprint ідемпотентності) і потім послідовно створював `ExerciseResult`. Пропуск кроку (наприклад, idempotency fingerprint) непомітно давав неповний історичний факт.

**Учасники.**

| GoF-роль | Клас / метод | Stereotype на UML |
|---|---|---|
| Builder | `CompletedSessionBuilder(user=..., completed_at=..., duration_min=...)` | `«builder»` |
| Кроки побудови | `from_source(...)`, `with_weight(...)`, `with_calories(estimate)`, `with_idempotency(key=..., fingerprint=...)`, `add_results(validated_results)` — кожен повертає `self` | — |
| Отримання продукту | `build() -> CompletedSession` — вставляє факт, потім результати в порядку додавання | — |
| Director | `WorkoutCompletionService` (фасад E01) | — |
| Product | `CompletedSession` + впорядковані `ExerciseResult` | — |

`build()` піднімає `RuntimeError`, якщо не викликано `from_source`, `with_calories` або `with_idempotency`, якщо не додано жодного результату (BR-029/033: мінімум один валідний результат), і при повторному виклику. Значення полів побайтово збігаються з тими, що сервіс записував раніше.

**Інтеграція з базовими патернами.** На вхід `add_results()` надходять `ValidatedExerciseResult` від процесорів `Template Method`; на вхід `with_calories()` — `CalorieEstimate` від `CaloriesEstimator`. Готовий факт є джерелом `WorkoutCompleted` для `Observer`.

**Компроміси.** Додатковий клас і fluent-ланцюжок замість одного `objects.create()`; натомість обов'язкові кроки перевіряються явно, а побудова тестується без HTTP. Builder не відкриває транзакцію й не блокує рядки — це відповідальність фасаду.

**Тест:** `backend/execution/tests/test_builders.py` — створені факт і результати відповідають входам і snapshots; `build()` відмовляє за пропущених кроків; повторний `build()` піднімає помилку.

## 7. `Decorator` — режими виконання Observer-обробників

**Проблема в коді.** `WorkoutCompletedDispatcher` тримав два списки (обов'язкові й необов'язкові) і окремо обробляв необов'язкові через `transaction.on_commit()` та `try/except`. Режим виконання обробника був захардкоджений у dispatcher, а не скомпонований із нього.

**Учасники.**

| GoF-роль | Клас | Stereotype на UML |
|---|---|---|
| Component | `WorkoutCompletedHandler` (Protocol з `handle(event)`) | `«component»` |
| Decorator | `HandlerDecorator(inner)` — тримає `inner`, `handle()` делегує | `«decorator»` |
| Concrete Decorator | `AfterCommitHandler` — планує `inner.handle(event)` через `transaction.on_commit()` | `«concrete decorator»` |
| Concrete Decorator | `ErrorIsolatingHandler` — викликає `inner` і логує збій (`logger.exception` з тим самим повідомленням і `session_id`) замість його поширення | `«concrete decorator»` |
| Concrete Component | `PointsLedgerHandler`, `AchievementHandler`, `ChallengeHandler`, передані необов'язкові обробники | — |

Dispatcher тепер має один список `handlers`. `register(handler, *, required=True)` зберігає сигнатуру: для `required=False` реєструється `AfterCommitHandler(ErrorIsolatingHandler(handler))`. `dispatch(event)` як і раніше вимагає активного `atomic()`, бере per-user lock `select_for_update(no_key=True)` на `User` і викликає обробники в порядку реєстрації.

**Інтеграція з базовими патернами.** Декоратори реалізують той самий контракт observer, тому `Observer` dispatcher не розрізняє обгорнуті й звичайні обробники. Поведінка BR-030 не змінилася: обов'язковий обробник працює в транзакції й відкочує її при збої; необов'язковий виконується лише після commit, не виконується при rollback, а його збій не відкочує факт і не поширюється.

**Компроміси.** Порядок обгорток має значення: `ErrorIsolatingHandler` усередині `AfterCommitHandler` ловить збій уже в callback після commit. Після commit доставка все одно не durable: падіння процесу може втратити необов'язкову реакцію (outbox не входить у scope).

**Тест:** `backend/engagement/tests/test_handler_decorators.py` — кожен декоратор окремо і в стеку; наявні тести dispatcher у `backend/engagement/tests/test_models_api_events_admin.py` зберігають перевірювані твердження: необов'язковий обробник працює лише після commit, не працює при rollback, а його збій не відкочує й не поширюється.

## 8. `Chain of Responsibility` — правила досягнень

**Проблема в коді.** `AchievementEvaluator.evaluate` містив окремий `if` на кожне з п'яти досягнень BR-021. Нове правило означало зміну тіла evaluator, а перевірку «вже отримано» дублювали в кожній гілці.

**Учасники.**

| GoF-роль | Клас | Stereotype на UML |
|---|---|---|
| Handler | `AchievementRule` (ABC): `set_next(rule)` повертає аргумент для fluent-побудови; `handle(facts, earned, unlocked)` додає `code`, якщо його ще немає в `earned` і `matches(facts)` істинне, потім передає запит наступному правилу; абстрактні `code` і `matches(facts)` | `«handler»` |
| Concrete Handler | `FirstWorkoutRule` (≥1 заняття), `FiveWorkoutsRule` (≥5), `HundredMinutesRule` (≥100 хв), `MarathonerRule` (≥42.2 km cardio), `HeavyweightRule` (strength load ≥100 kg) | `«concrete handler»` |
| Побудова ланцюга | `build_achievement_chain()` повертає голову в детермінованому порядку | — |
| Client | `AchievementEvaluator.evaluate(facts, already_earned=())` — та сама сигнатура й результат (множина нових кодів) | — |

На відміну від «першого, хто обробив», кожне правило тут завжди передає запит далі, бо за одне завершення можна отримати кілька досягнень; це поширений варіант патерна для накопичення результату.

**Інтеграція з базовими патернами.** Ланцюг викликає `AchievementHandler` — обов'язковий observer `Observer`, тому нові досягнення записуються в тій самій транзакції E01 (BR-030). Пороги не змінено; досягнення не дають балів (BR-021).

**Компроміси.** П'ять маленьких класів замість п'яти умов; результат не залежить від порядку правил, але порядок фіксовано для детермінованості тестів. Нове досягнення все одно потребує бізнес-рішення й рядка `Achievement` у seed.

**Тест:** `backend/engagement/tests/test_policies.py` — наявні тести evaluator збережено без змін, а нові тести ланцюга перевіряють незалежність результату від порядку, пропуск уже отриманого коду з продовженням ланцюга та fluent `set_next`.

## 9. Взаємодія патернів у E01 і G03

```text
G03: ProgramSelectionService ──Strategy──▶ переможний ProgramTemplate
                             ──Prototype─▶ ProgramTemplatePrototype.clone(user) ─▶ UserProgram (DraftProgramState)
G07/G09/S02–S05: ProgramPlanningService ──State──▶ ProgramLifecycle(program).activate/archive/ensure_*()

E01: view ─▶ WorkoutCompletionService (Facade)
       ├─ ProgramLifecycle.accepts_workouts()            State
       ├─ PROCESSORS[category].process(...)              Template Method
       ├─ CaloriesEstimator.estimate(...)
       ├─ CompletedSessionBuilder(...).….build()          Builder
       ├─ ReminderService.close(slot); ProgramLifecycle.complete(...)   State
       └─ WorkoutCompletedDispatcher.dispatch(event)     Observer
            ├─ PointsLedgerHandler, ChallengeHandler
            ├─ AchievementHandler ─▶ build_achievement_chain().handle(...)   Chain of Responsibility
            └─ AfterCommitHandler(ErrorIsolatingHandler(optional))         Decorator
```

## 10. Розглянуті, але не прийняті патерни

| Патерн | Причина відхилення |
|---|---|
| `Factory Method` | Вибір процесора за категорією — словник `PROCESSORS` (`Simple Factory` / registry) без ієрархії `Creator`. GoF `Factory Method` потребував би паралельної ієрархії creators із різними workflows створення продукту; трьох категорій вправ з однаковим workflow для цього недостатньо. |
| `Adapter` | Немає зовнішнього провайдера з несумісним API: сповіщення лише внутрішні (`Notification`), email/push не входять у вимоги. Без реального adaptee адаптер був би порожньою обгорткою. |
| `Singleton` | Глобальний стан погіршує тестованість. Dispatcher створює `default_workout_completed_dispatcher()` на кожне завершення, а конфігурацію надає Django settings; єдиний екземпляр не потрібен. |
| `Command` | Немає черги, аудиту чи повторного виконання операцій, яким потрібен окремий invoker; REST DTO й виклик сервісу не є GoF `Command`. |
| `Composite` | Склад тренування — плаский впорядкований список вправ без рекурсивних груп. |
