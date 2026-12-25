---
status: Draft
owner: "Backend Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
---

# Events — historical-team-stats

[SAD §6, US-05](../sad.md) описує доставку подій FACEIT, фоновий збір та атомарну публікацію. Назви нижче позначають логічні переходи в EBS. Внутрішні повідомлення представлені рядками SQLite та результатами верифікації. Клієнт читає лише [HTTP-контракт](openapi.yaml).

## Channel: FACEIT lifecycle callback

FACEIT доставляє події до чинного `receiveFaceitNotification` через `POST /api/v1/matches/faceit/webhook`. Формат, автентифікацію та відповіді визначає [контракт ростера](../../match-roster-overlay/contracts/openapi.yaml). Доставка може повторюватися, запізнюватися або порушувати порядок. EBS перевіряє збережений `event_key` до обробки. Повтор не створює нової роботи. Повторна доставка залежить від FACEIT. Невдала перевірка підпису чи формату завершується на вході.

## Event: `matches.lifecycle_received.v1`

- **Producer** — приймання автентифікованої події FACEIT.
- **Consumers** — модуль перевірки матчу та планувальник EBS.
- **Payload** — обов’язкові `event_key: string`, `faceit_match_id: string`, `event_type: string` з множини `match_object_created`, `match_status_configuring`, `match_status_ready`. Час джерела `source_timestamp_ms: integer | null`.
- **Delivery** — запис квитанції та постановка чинної роботи в одній транзакції. Повтор за тим самим ключем ігнорується. Повторні спроби перевірки та вичерпання бюджету регулює [планувальник ростера](../../match-roster-overlay/contracts/events.md). Подія сама по собі не підтверджує початок гри.

## Event: `matches.terminal_observed.v1`

- **Producer** — приймання автентифікованої події FACEIT.
- **Consumers** — модуль матчів і модуль статистики.
- **Payload** — обов’язкові `event_key: string`, `faceit_match_id: string`, `event_type: string` з множини `match_status_finished`, `match_status_cancelled`, `match_status_aborted`. Час джерела `source_timestamp_ms: integer | null`.
- **Delivery** — та сама дедуплікація за квитанцією. Відхилений кандидат підлягає очищенню. Після підтвердження зберігаються склад, підготовка та публікація. Окремих повторів чи черги невдалих подій для статистики немає.

## Channel: SQLite statistics work

EBS обробляє роботу за строком виконання після пріоритетної верифікації матчу. Повторне захоплення можливе після завершення оренди. Порядок між гравцями довільний. Всі поля нижче обов’язкові, якщо явно не вказано інше. Ідентифікатори є непрозорими рядками.

## Event: `stats.candidate_staged.v1`

- **Producer** — модуль матчів після виявлення складу кандидата.
- **Consumers** — модуль статистики та планувальник.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `faceit_player_id: string` для кожного відомого гравця, `gameplay_started_at: null`.
- **Delivery** — повтор тієї самої версії об’єднується за ключем матчу й гравця. Зміна складу збільшує версію. Повтори та кінцева невдача належать роботі гравця.

## Event: `stats.lineup_confirmed.v1`

- **Producer** — верифікація першого повного складу під час гри.
- **Consumers** — модуль статистики та проєкція каналів.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `gameplay_started_at: integer` у секундах Unix, `map_pool_version: string`, `map_pool: array<{map_id: string, short_name: string}>`, `team_names: [string | null, string | null]`, десять рядків складу з `faceit_player_id: string`, `team_position: 1 | 2`, `player_position: integer`, `nickname: string`.
- **Delivery** — одна транзакція фіксує склад, перевіряє кандидата, змінює вказівники каналів та створює відсутню роботу. Повтор використовує перше підтвердження. У разі відкату повторюється транзакція верифікації. Невдача збору обробляється окремо для кожного гравця.

## Event: `stats.player_work_claimed.v1`

- **Producer** — планувальник EBS.
- **Consumers** — обробник історії через порт FACEIT.
- **Payload** — `faceit_match_id: string`, `gameplay_started_at: integer | null`, `faceit_player_id: string`, `generation: integer`, `claim_token: string`, `claim_until_ms: integer`, `attempt_count: integer`, `progress: object | null` за [моделлю даних](../data-model.md#payloads).
- **Delivery** — атомарне захоплення рядка. Запит поза транзакцією з тайм-аутом 15 с. Запис дозволено лише для чинного маркера, версії, старту та оренди. Застарілі результати відкидаються.

## Event: `stats.player_work_settled.v1`

- **Producer** — обробник історії після відповіді FACEIT, помилки або відновлення простроченого захоплення.
- **Consumers** — планувальник та перевірка готовності публікації.
- **Payload** — ключ матчу, старт, гравець, версія та маркер із захоплення. Для `work_state: pending` передати `next_due_at_ms: integer` і `progress: object | null`. Для `work_state: done | dead_letter` передати `outcome: object` за [моделлю](../data-model.md#payloads), зокрема перевірені поля й кількості внесків.
- **Delivery** — повторний результат уже завершеного захоплення ігнорується. Успішний проміжний крок зберігає контрольну точку й обнуляє лічильник. Тимчасова помилка планує повтор. Постійна помилка чи вичерпання спроб завершує картку зі збереженням перевірених значень.

## Event: `stats.snapshot_published.v1`

- **Producer** — модуль статистики після десяти кінцевих результатів підтвердженої версії.
- **Consumers** — проєкція доступності та читання команди.
- **Payload** — `faceit_match_id: string`, `generation: integer`, `gameplay_started_at: integer`, `published_at_ms: integer`. Чинні вказівники зіставляють `twitch_channel_id: string`, `faceit_player_id: string` і `link_token: string` з матчем.
- **Delivery** — одна транзакція перевіряє дві п’ятірки й заповнює порожній час публікації. Повторна перевірка після відновлення безпечна. Незавершена версія залишається недоступною. Окрема черга доставки відсутня.

## Idempotency & retry

Ключ роботи складається з матчу, старту та гравця. Для кандидата діє версія без старту. Оренда триває 60 с. Прострочення рахується як невдала спроба. На крок дозволено три спроби з паузами 5 та 30 с або довшою затримкою провайдера. Кінцевий стан `dead_letter` зберігається в тому самому рядку. Після втрати останнього чинного посилання очищення відбувається за правилами [життєвого циклу](../data-model.md#lifecycle). Обидва нові GET є ідемпотентними читаннями без `Idempotency-Key`.

## Schema registry

Зовнішні повідомлення перевіряє [парсер FACEIT](../../../../backend/app/integrations/faceit/notifications.py). Внутрішні поля визначають цей документ і [модель даних](../data-model.md). Додавання необов’язкових полів сумісне з v1. Зміна обов’язкових полів або їхньої семантики потребує нової версії.
