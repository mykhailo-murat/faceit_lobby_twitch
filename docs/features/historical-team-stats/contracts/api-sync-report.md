# API sync report — historical-team-stats

2026-12-26 · S / quick · OpenAPI 3.1.0 · 0.1.0

[Контракт](openapi.yaml) · [Події](events.md) · [Модель](../data-model.md) · [SAD](../sad.md) · [Специфікація](../spec.md)

## Field origins

Джерела колонок наведено за моделлю даних. `high` означає пряме поле або шлях у JSON, `medium` означає обчислену проєкцію чи транспортне правило. Маркер, матч і версія присутні лише в станах loading та published. Команди доступні лише в published.

| Path | Origin | Confidence |
|---|---|---|
| `getChannelStatsPublication.path.channel_id` | channel_stats_publications.twitch_channel_id · AC-10 | high |
| `getChannelStatsPublication.200.link_token` | channel_stats_publications.link_token | high |
| `getChannelStatsPublication.200.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelStatsPublication.200.generation` | match_stats_snapshots.generation | high |
| `getChannelStatsPublication.error.code` | backend/app/matches/errors.py · ERRORS, проєкція code | medium |
| `getChannelStatsPublication.error.message` | backend/app/matches/errors.py · ERRORS, проєкція message | medium |
| `getChannelStatsPublication.headers.Cache-Control` | Захист приватних відповідей за spec §6.1 і routes.py | medium |
| `getChannelStatsPublication.headers.WWW-Authenticate` | 401 · match_error | medium |
| `getChannelStatsPublication.headers.Retry-After` | 429 · match_error | medium |
| `getChannelStatsPublication.security.BearerAuth` | SAD §8 · підписаний канал і роль | medium |
| `getChannelTeamStats.path.channel_id` | channel_stats_publications.twitch_channel_id · AC-10 | high |
| `getChannelTeamStats.query.link_token` | channel_stats_publications.link_token | high |
| `getChannelTeamStats.200.link_token` | channel_stats_publications.link_token | high |
| `getChannelTeamStats.query.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelTeamStats.200.faceit_match_id` | channel_stats_publications.faceit_match_id | high |
| `getChannelTeamStats.query.generation` | match_stats_snapshots.generation | high |
| `getChannelTeamStats.200.generation` | match_stats_snapshots.generation | high |
| `getChannelTeamStats.error.code` | backend/app/matches/errors.py · ERRORS, проєкція code | medium |
| `getChannelTeamStats.error.message` | backend/app/matches/errors.py · ERRORS, проєкція message | medium |
| `getChannelTeamStats.headers.Cache-Control` | Захист приватних відповідей за spec §6.1 і routes.py | medium |
| `getChannelTeamStats.headers.WWW-Authenticate` | 401 · match_error | medium |
| `getChannelTeamStats.headers.Retry-After` | 429 · match_error | medium |
| `getChannelTeamStats.security.BearerAuth` | SAD §8 · підписаний канал і роль | medium |
| `getChannelStatsPublication.200.state` | channel_stats_publications + match_stats_snapshots.published_at_ms · відсутній вказівник, NULL або час публікації | medium |
| `getChannelStatsPublication.200.teams` | match_stats_snapshots.team_names · дві позиції | high |
| `getChannelStatsPublication.200.teams[].team_position` | match_stats_players.team_position | high |
| `getChannelStatsPublication.200.teams[].team_name` | match_stats_snapshots.team_names за позицією | high |
| `getChannelTeamStats.path.team_position` | match_stats_players.team_position | high |
| `getChannelTeamStats.200.team_position` | match_stats_players.team_position | high |
| `getChannelTeamStats.200.gameplay_started_at` | match_stats_snapshots.gameplay_started_at | high |
| `getChannelTeamStats.200.linked_faceit_player_id` | channel_stats_publications.faceit_player_id · NULL для іншої команди | medium |
| `getChannelTeamStats.200.players` | match_stats_players.player_position · AC-01 | high |
| `getChannelTeamStats.200.players[].faceit_player_id` | match_stats_players.faceit_player_id | high |
| `getChannelTeamStats.200.players[].nickname` | match_stats_players.nickname | high |
| `getChannelTeamStats.200.players[].avatar_url` | match_stats_players.avatar_url | high |
| `getChannelTeamStats.200.players[].country` | match_stats_players.country | high |
| `getChannelTeamStats.200.players[].elo` | match_stats_players.elo | high |
| `getChannelTeamStats.200.players[].skill_level` | match_stats_players.skill_level | high |
| `getChannelTeamStats.200.players[].recent` | match_stats_players.outcome.recent | high |
| `getChannelTeamStats.200.players[].lifetime` | match_stats_players.outcome.lifetime | high |
| `getChannelTeamStats.200.players[].lifetime.cs2` | match_stats_players.outcome.lifetime.cs2 | high |
| `getChannelTeamStats.200.players[].lifetime.csgo` | match_stats_players.outcome.lifetime.csgo | high |
| `getChannelTeamStats.200.players[].metrics` | match_stats_players.outcome.metrics | high |
| `getChannelTeamStats.200.players[].maps` | match_stats_players.outcome.maps | high |
| `getChannelTeamStats.200.players[].metrics.wins.value` | match_stats_players.outcome.metrics.wins.value | high |
| `getChannelTeamStats.200.players[].metrics.wins.count` | match_stats_players.outcome.metrics.wins.count | high |
| `getChannelTeamStats.200.players[].metrics.rating.value` | match_stats_players.outcome.metrics.rating.value | high |
| `getChannelTeamStats.200.players[].metrics.rating.count` | match_stats_players.outcome.metrics.rating.count | high |
| `getChannelTeamStats.200.players[].metrics.swing.value` | match_stats_players.outcome.metrics.swing.value | high |
| `getChannelTeamStats.200.players[].metrics.swing.count` | match_stats_players.outcome.metrics.swing.count | high |
| `getChannelTeamStats.200.players[].metrics.kills.value` | match_stats_players.outcome.metrics.kills.value | high |
| `getChannelTeamStats.200.players[].metrics.kills.count` | match_stats_players.outcome.metrics.kills.count | high |
| `getChannelTeamStats.200.players[].metrics.deaths.value` | match_stats_players.outcome.metrics.deaths.value | high |
| `getChannelTeamStats.200.players[].metrics.deaths.count` | match_stats_players.outcome.metrics.deaths.count | high |
| `getChannelTeamStats.200.players[].metrics.assists.value` | match_stats_players.outcome.metrics.assists.value | high |
| `getChannelTeamStats.200.players[].metrics.assists.count` | match_stats_players.outcome.metrics.assists.count | high |
| `getChannelTeamStats.200.players[].metrics.kd.value` | match_stats_players.outcome.metrics.kd.value | high |
| `getChannelTeamStats.200.players[].metrics.kd.count` | match_stats_players.outcome.metrics.kd.count | high |
| `getChannelTeamStats.200.players[].metrics.kr.value` | match_stats_players.outcome.metrics.kr.value | high |
| `getChannelTeamStats.200.players[].metrics.kr.count` | match_stats_players.outcome.metrics.kr.count | high |
| `getChannelTeamStats.200.players[].metrics.adr.value` | match_stats_players.outcome.metrics.adr.value | high |
| `getChannelTeamStats.200.players[].metrics.adr.count` | match_stats_players.outcome.metrics.adr.count | high |
| `getChannelTeamStats.200.players[].maps[].map_id` | match_stats_snapshots.map_pool · map_id | high |
| `getChannelTeamStats.200.players[].maps[].short_name` | match_stats_snapshots.map_pool · short_name | high |
| `getChannelTeamStats.200.players[].maps[].matches` | match_stats_players.outcome.maps[map_id].matches | high |
| `getChannelTeamStats.200.players[].maps[].rating` | match_stats_players.outcome.maps[map_id].rating | high |
| `getChannelTeamStats.200.players[].maps[].rating.value` | match_stats_players.outcome.maps[map_id].rating.value | high |
| `getChannelTeamStats.200.players[].maps[].rating.count` | match_stats_players.outcome.maps[map_id].rating.count | high |

## Drift findings

1. ✓ **Endpoint ↔ data model.** Обидва GET читають чинний вказівник і знімок. Команда додає п’ять рядків гравців. Внутрішня робота, чернетки та токени захоплення залишаються в EBS. ADR 0002 зберігає окремий контракт ростера.
2. ✓ **Error codes ↔ registry.** Перевірено всі пари статусів і кодів у [ERRORS](../../../../backend/app/matches/errors.py). 401 `matches.invalid_token`, 403 `matches.access_denied`, 429 `matches.roster_rate_limited`, 500 `matches.storage_read_failed`, 503 `matches.authorization_unavailable`. Для нових маршрутів потрібна проєкція `detail.code` і `detail.message` на верхній рівень. Чинний `match_error` повертає вкладений об’єкт. Під час реалізації зберегти заголовки й окремий формат ростера.
3. ✓ **Validation ↔ constraints.** Ідентифікатори є непорожніми рядками. Межа 256 для матчу походить із [чинної схеми](../../../../backend/app/matches/schemas.py). Позиції 1 і 2, п’ять карток, максимум п’ять результатів і 30 внесків відповідають складу та AC. Лічильники карт не обмежені 30. Перевірки унікальності ID, порядку, повноти пулу, членства та зв’язку кількості оцінок із кількістю матчів виконує сервіс.
4. ✓ **OpenAPI ↔ sequences.** Усі сценарії US-01–US-05 мають відповідь або локальну дію. Додаткові транспортні гілки записано нижче. Підготовка та публікація зведені до переходів SQLite в events.md.

## Coverage

| Story | Criteria | Operation and outcome |
|---|---|---|
| US-01 | AC-01, AC-02, AC-07, AC-08, AC-11 | getChannelStatsPublication 200 loading або published. getChannelTeamStats 200 для повної, короткої та перерваної історії. Окремі лічильники обох ігор і внесків. Карта має підтверджений нуль, невідоме число або відомий результат. |
| US-02 | AC-03 | getChannelTeamStats 200 з ID або null. Однакові імена не впливають на виділення. |
| US-03 | AC-04, AC-09 | Обидва GET 200. Зміна команди запускає нове читання. Закриття, прокрутка й відкидання пізніх відповідей локальні. |
| US-04 | AC-05, AC-09, AC-10 | getChannelTeamStats 200 для дозволеної команди, 500 для тимчасової помилки, 401 або 403 для відмови. Кожен глядач керує власною панеллю. |
| US-05 | AC-06, AC-06b, AC-10 | getChannelStatsPublication 200 absent, loading або published. getChannelTeamStats 403 для застарілого контексту. Дублікати, кандидати, зміна складу, завершення, повтори, прострочені захоплення та кінцеві невдачі описані в events.md. |

## Open questions

| ID | Owner | Due | Question |
|---|---|---|---|
| OQ-01 | sequences | До фіналізації контракту | Додати гілку 429 для обох читань. Підтвердити розподіл чинної квоти каналу між ростером і статистикою та поведінку клієнта під час Retry-After. |
| OQ-02 | sequences | До фіналізації контракту | Додати гілку 503 при недоступності перевірки доступу. Уточнити очищення панелі та відновлення після успішної повторної перевірки. |
| OQ-03 | sequences | До фіналізації контракту | Уточнити обробку некоректного вибору й застарілого маркера. Контракт використовує 403 без карток. Під час реалізації перевірити, що автоматична валідація FastAPI не повертає власний 422. |

## Verification

OpenAPI Spec Validator 0.9.0 прийняв документ. JSON Schema Draft 2020-12 перевірила 14 прикладів відповідей та приклади параметрів. Звірено п’ять історій, 12 критеріїв, п’ять кодів помилок, унікальність п’яти ID, членство прив’язаного гравця й кількість оцінок за картами. Перевірка охоплює контракт. Нові маршрути належать до етапу реалізації.

Для додаткового lint рекомендовано `spectral lint docs/features/historical-team-stats/contracts/openapi.yaml` із набором правил OpenAPI. Spectral локально відсутній.

## Next

`/sdd:screens historical-team-stats` для web-frontend.
