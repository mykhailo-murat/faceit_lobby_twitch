import asyncio

import httpx

from app.integrations.faceit.client import FaceitClient
from app.integrations.faceit.history import FaceitHistory
from app.statistics.history import new_progress


def test_history_page_filters_and_deduplicates():
    item = {"match_id": "x", "finished_at": 50, "started_at": 20, "game_id": "cs2", "status": "finished"}

    def handler(request):
        assert request.url.params["to"] == "100"
        return httpx.Response(200, json={"items": [item, item, dict(item, match_id="y", finished_at=101)]})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            history = FaceitHistory(FaceitClient(http, "fixture"))
            state = new_progress(100)
            await history.page("p", state)
            assert list(state["rows"]) == ["x"]
            assert state["complete"]

    asyncio.run(run())
