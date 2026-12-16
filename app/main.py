import asyncio
from pathlib import Path
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from telegram.bot import build_bot, build_dispatcher
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from db.session import engine
from core.config import SETTINGS
from api.v1.routes.auth import router as auth_router
from api.v1.routes.ideas import router as ideas_router
from api.v1.routes.tasks import router as tasks_router
from api.v1.routes.projects import router as projects_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    poll_task: asyncio.Task[None] | None = None
    if SETTINGS.telegram_bot_token is not None:
        bot = build_bot()
        dispatcher = build_dispatcher()
        poll_task = asyncio.create_task(dispatcher.start_polling(bot))
    yield
    if poll_task is not None:
        poll_task.cancel()
        try:
            await poll_task
        except asyncio.CancelledError:
            pass
    await engine.dispose()


app = FastAPI(title=SETTINGS.project_name, version=SETTINGS.version, lifespan=lifespan)

templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))


@app.get("/", response_class=HTMLResponse)
def homepage(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(tasks_router, prefix="/api/v1")
app.include_router(projects_router, prefix="/api/v1")
app.include_router(ideas_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=SETTINGS.host, port=SETTINGS.port)
