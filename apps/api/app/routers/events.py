"""SSE event stream routes."""

from fastapi import APIRouter
from sse_starlette.sse import EventSourceResponse

from app.dependencies import CurrentUser, DBSession
from app.services.event_service import event_broadcaster

router = APIRouter()


@router.get("/stream")
async def event_stream(user: CurrentUser, db: DBSession):
    async def generate():
        async for message in event_broadcaster.event_generator(user.merchant_id):
            yield {"data": message}

    return EventSourceResponse(generate())
