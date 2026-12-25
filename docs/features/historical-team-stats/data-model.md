---
status: Draft
owner: "Backend Lead"
reviewers: []
updated_at: "2026-12-26"
feature_size: "S"
---

# Data model — historical-team-stats

## ER diagram

```mermaid
erDiagram
    matches ||--o| match_stats_snapshots : "має"
    match_stats_snapshots ||--o{ match_stats_players : "містить"
    match_stats_players ||--o{ channel_stats_publications : "визначає доступ"
    channel_links ||--o| channel_stats_publications : "вказує"
    matches {
        TEXT faceit_match_id PK
    }
    channel_links {
        TEXT twitch_channel_id PK
        TEXT faceit_player_id
    }
    match_stats_snapshots {
        TEXT faceit_match_id PK FK
        INTEGER generation
        INTEGER gameplay_started_at
        TEXT map_pool_version
        TEXT map_pool
        TEXT team_names
        INTEGER published_at_ms
    }
    match_stats_players {
        TEXT faceit_match_id PK FK
        TEXT faceit_player_id PK
        INTEGER team_position
        INTEGER player_position
        TEXT nickname
        TEXT avatar_url
        TEXT country
        INTEGER elo
        INTEGER skill_level
        TEXT work_state
        INTEGER attempt_count
        INTEGER next_due_at_ms
        TEXT claim_token
        INTEGER claim_until_ms
        TEXT progress
        TEXT outcome
    }
    channel_stats_publications {
        TEXT twitch_channel_id PK FK
        TEXT faceit_player_id FK
        TEXT link_token FK
        TEXT faceit_match_id FK
    }
```

## Entities

EBS зберігає один агрегат на матч у SQLite. Час із суфіксом `_ms` означає мілісекунди UTC від початку епохи Unix. JSON у TEXT перевіряє прикладний код. Зовнішні ключі діють із увімкненим `foreign_keys`.

### `match_stats_snapshots`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | NOT NULL PRIMARY KEY | Ключ матчу |
| `generation` | INTEGER | NOT NULL | Версія підготовки, зростає при зміні складу кандидата та підтвердженні |
| `gameplay_started_at` | INTEGER | NULL | Перший підтверджений старт у секундах Unix. NULL для кандидата |
| `map_pool_version` | TEXT | NULL | Версія пулу на старті |
| `map_pool` | TEXT | NULL | Впорядкований JSON зі сталими ID та короткими назвами карт |
| `team_names` | TEXT | NULL | JSON із двома назвами за позицією, допускає невідомі назви |
| `published_at_ms` | INTEGER | NULL | Час спільної публікації. NULL до завершення |

`FOREIGN KEY (faceit_match_id) REFERENCES matches (faceit_match_id)`

### `match_stats_players`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `faceit_match_id` | TEXT | NOT NULL | Матч |
| `faceit_player_id` | TEXT | NOT NULL | Ідентичність гравця |
| `team_position` | INTEGER | NULL | Команда з підтвердженого складу |
| `player_position` | INTEGER | NULL | Місце в команді |
| `nickname` | TEXT | NOT NULL | Ім’я на момент фіксації |
| `avatar_url` | TEXT | NULL | Публічний аватар |
| `country` | TEXT | NULL | Код країни |
| `elo` | INTEGER | NULL | Підтверджений Elo |
| `skill_level` | INTEGER | NULL | Рівень FACEIT |
| `work_state` | TEXT | NOT NULL | pending, claimed, done або dead_letter |
| `attempt_count` | INTEGER | NOT NULL | Спроби поточного кроку |
| `next_due_at_ms` | INTEGER | NULL | Час наступного запуску |
| `claim_token` | TEXT | NULL | Унікальний маркер захоплення |
| `claim_until_ms` | INTEGER | NULL | Кінець оренди |
| `progress` | TEXT | NULL | JSON контрольної точки |
| `outcome` | TEXT | NULL | JSON остаточної картки |

`PRIMARY KEY (faceit_match_id, faceit_player_id)` · `UNIQUE (faceit_match_id, team_position, player_position)` · `FOREIGN KEY (faceit_match_id) REFERENCES match_stats_snapshots (faceit_match_id)`

### `channel_stats_publications`

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `twitch_channel_id` | TEXT | NOT NULL PRIMARY KEY | Канал |
| `faceit_player_id` | TEXT | NOT NULL | Прив’язаний гравець у складі |
| `link_token` | TEXT | NOT NULL | Новий непрозорий маркер при зміні прив’язки або матчу |
| `faceit_match_id` | TEXT | NOT NULL | Останній підтверджений матч |

`FOREIGN KEY (twitch_channel_id) REFERENCES channel_links (twitch_channel_id)` · `FOREIGN KEY (faceit_match_id, faceit_player_id) REFERENCES match_stats_players (faceit_match_id, faceit_player_id)`

### Lifecycle

- Кандидат має порожні позиції та старт. Перше повне підтвердження в одній транзакції фіксує старт, пул і два склади по п’ять різних гравців. EBS збільшує версію, відкидає зайвих кандидатів, скидає захоплення й перевіряє зібрані дані за ID та обома вікнами. Повторна подія використовує вже зафіксований склад. Обидві позиції заповнюються разом.
- У тій самій транзакції EBS переводить відповідні канали на новий матч. Поки час публікації порожній, відповідь містить лише стан завантаження. Після десяти остаточних результатів EBS перевіряє обидві п’ятірки й один раз записує час публікації. Заміни, завершення та скасування зберігають знімок.
- Після авторизації EBS в одному читанні зіставляє канал і гравця з поточною прив’язкою, перевіряє маркер, матч, версію та публікацію. Повертає обрану команду й виділяє гравця за ID. Зміна прив’язки видаляє вказівник у транзакції зміни. Нова прив’язка отримує власний маркер навіть при поверненні до того самого гравця. Вибір команди локальний для глядача.
- Зберігати знімок, поки на нього вказує хоча б один чинний канал. Після втрати останнього посилання або відхилення кандидата завершити роботу й видалити дочірні рядки перед коренем у спільній транзакції. Перед очищенням перевірити актуальні прив’язки та активних кандидатів. Нове захоплення завжди отримує унікальний маркер.

### Work and recovery

Ключ роботи складається з матчу, зафіксованого старту й гравця. До підтвердження діє версія кандидата. Планувальник віддає пріоритет перевірці матчу. Захоплення атомарно переводить належний до виконання рядок у `claimed`, збільшує лічильник і встановлює оренду на 60 с. Запит до FACEIT виконується поза транзакцією з тайм-аутом до 15 с. Запис результату вимагає чинної оренди, збігу маркера, версії, старту та стану. Після перезапуску прострочена оренда вважається невдалою спробою.

На один крок дозволено три спроби з паузами 5 і 30 с. Дотримуватися довшої спільної затримки провайдера. Після успішного кроку зберегти контрольну точку й обнулити лічильник для наступного. Постійна помилка або вичерпання спроб переводить рядок у `dead_letter` зі збереженням перевірених полів. Для обох кінцевих станів обов’язковий результат. Очистити оренду, час запуску та проміжні дані.

### Payloads

- `progress` містить крок, курсор, ознаки повноти обох вікон та перевірені записи за ID матчу з часом завершення, грою, картою, результатом і доступними числовими полями. Зберігати лише потрібні публічні дані. Повтор сторінки оновлює записи за ID.
- `outcome` містить `recent` (до п’яти результатів від старого до нового, W/L/D/null), `metrics` (wins, rating, swing, kills, deaths, assists, kd, kr, adr), `maps` за ID карти та `lifetime` з окремими лічильниками cs2 і csgo. Для кожної метрики зберігати `value` та `count`. Для карти зберігати `matches` і пару `rating.value`, `rating.count`. Невідоме значення позначати null, виміряний нуль зберігати як 0.
- Для останніх 30 завершених унікальних матчів CS2 до старту включно усереднювати перевірені значення з однаковою вагою. Wins є часткою перемог серед відомих результатів. Пропуски не розширюють вибірку. Підтверджена коротка історія придатна для обчислення. При перерваній пагінації зберігати лише незалежно підтверджені поля.
- Для кожної карти пулу враховувати всі завершені матчі CS2 у включному інтервалі від старту мінус 2 592 000 с до старту. Нуль матчів потребує підтвердженої повноти. Середнє Rating використовує тільки наявні оцінки. Сумарний лічильник потребує обох ігор. За наявності лише CS2 показувати Matches (CS2).

## Indexes

| Index | Columns | Query it serves |
|---|---|---|
| match_stats_snapshots PK | faceit_match_id | Знайти версію та старт для перевірки захоплення і публікації |
| match_stats_players PK | faceit_match_id, faceit_player_id | Дедуплікація, звірка складу, підрахунок завершених карток і FK до знімка |
| match_stats_players UNIQUE | faceit_match_id, team_position, player_position | Вибрати п’ять карток у порядку складу |
| ix_match_stats_players_due | work_state, next_due_at_ms, faceit_match_id, faceit_player_id | Вибрати pending із настанням строку за часом і ключем |
| ix_match_stats_players_lease | claim_until_ms | Знайти прострочені захоплення після зупинки |
| channel_stats_publications PK | twitch_channel_id | Знайти поточний знімок за авторизованим каналом і FK до прив’язки |
| ix_channel_stats_publications_player | faceit_match_id, faceit_player_id | Перевірити посилання на гравця та наявність каналів перед очищенням |

## Test fixtures

Для pytest використати тимчасову SQLite з чинними ревізіями. Контрольні набори містять дві п’ятірки, два канали одного матчу, 42 матчі за 30 днів, 16 ігор на карті з 14 оцінками, перервану історію з 12 записів і прострочене захоплення. Початкових даних для міграцій немає.
