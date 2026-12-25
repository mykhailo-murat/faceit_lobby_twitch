# Data model audit — historical-team-stats

2026-12-26 · S / quick · Перевірки пройдено.

## Staged migrations

- `docs/features/historical-team-stats/migrations/01_create_match_stats_snapshots.up.sql` та `docs/features/historical-team-stats/migrations/01_create_match_stats_snapshots.down.sql`
- `docs/features/historical-team-stats/migrations/02_create_match_stats_players.up.sql` та `docs/features/historical-team-stats/migrations/02_create_match_stats_players.down.sql`
- `docs/features/historical-team-stats/migrations/03_create_channel_stats_publications.up.sql` та `docs/features/historical-team-stats/migrations/03_create_channel_stats_publications.down.sql`

Файли підготовлено в каталозі функції. На етапі implement перенести пари за порядком в Alembic під `backend/migrations/versions/`. Поточна вершина 0009, орієнтовна наступна 0010. Уточнити номер під час перенесення. Виконувати SQL по одному оператору. Відкат видаляє дані статистики разом із таблицями.

## Checks

- Імена, природні ключі, TEXT, INTEGER, явна допустимість NULL та індекси відповідають чинній схемі. Три нові таблиці без змін наявних колонок. Усі FK покриті ключами або індексами. Кожному CREATE відповідає DROP.
- На тимчасовій SQLite після Alembic 0009 двічі виконано підйом і двічі відкат у зворотному порядку. foreign_key_check без порушень. Початкова схема відновлена точно. На мінімальній схемі перевірено вставку зв’язаних рядків і плани запитів черги та складу.
- Mermaid перевірено структурно за кардинальностями й атрибутами. mmdc відсутній.
- Звірено `backend/app/channels/models.py` і `backend/app/matches/models.py`. ChannelLink.twitch_channel_id та faceit_player_id, Match.faceit_match_id і MatchRosterPlayer.faceit_player_id відповідають TEXT. Match.gameplay_started_at відповідає nullable INTEGER. Позиції та nickname копіюються з MatchRosterPlayer, позиції допускають NULL лише для кандидатів. MatchTeam.team_name зберігається за позицією в JSON. Знімок фіксує перше підтвердження незалежно від подальших змін Match.
- Розбіжностей у чинних моделях і схемі не виявлено. Для трьох нових таблиць ORM належить до implement. Потрібно інтегрувати зміну вказівника з транзакцією прив’язки. Окремих виправлень схеми та невирішених питань немає.

## Next

`/sdd:api historical-team-stats` для окремого читання статистики команди.
