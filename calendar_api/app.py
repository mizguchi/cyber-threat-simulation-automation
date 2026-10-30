from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from auth import require_token
from config import BASE_DIR, Settings
from database import check_db, init_db
from schemas import CommandRequest, RegisterRequest, ResultRequest
from services import (
    ServiceError,
    create_command,
    create_result,
    get_next_command,
    list_agents,
    list_events,
    list_results,
    register_agent,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("calendar_api")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        init_db(active_settings.db_path)
        logger.info("Calendar API started db=%s", active_settings.db_path)
        yield
        logger.info("Calendar API stopped")

    application = FastAPI(
        title="TOUGHPROGRESS Calendar BAS API",
        version="1.0.0",
        description="안전한 REGISTER-COMMAND-RESULT 흐름을 검증하는 BAS 테스트 API",
        lifespan=lifespan,
    )
    application.state.settings = active_settings
    application.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    @application.middleware("http")
    async def request_log(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        logger.info(
            "method=%s path=%s status=%s duration_ms=%.1f",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )
        return response

    def convert_error(error: ServiceError) -> HTTPException:
        return HTTPException(status_code=error.status_code, detail=str(error))

    @application.get("/health")
    def health() -> dict[str, object]:
        database_ok = check_db(active_settings.db_path)
        if not database_ok:
            raise HTTPException(status_code=503, detail="데이터베이스 연결 실패")
        return {"status": "ok", "database": "ok"}

    @application.get("/api/v1/agents", dependencies=[Depends(require_token)])
    def agents() -> dict[str, object]:
        return {"agents": list_agents(active_settings.db_path)}

    @application.post("/api/v1/register", status_code=201, dependencies=[Depends(require_token)])
    def register(body: RegisterRequest) -> dict[str, object]:
        result = register_agent(
            active_settings.db_path,
            agent_id=body.agent_id,
            slot_date=body.slot_date.isoformat(),
            payload=body.payload,
            encoding=body.encoding,
        )
        logger.info("event_type=REGISTER agent_id=%s status=registered", body.agent_id)
        return result

    @application.post("/api/v1/commands", status_code=201, dependencies=[Depends(require_token)])
    def commands(body: CommandRequest) -> dict[str, object]:
        try:
            result = create_command(
                active_settings.db_path,
                agent_id=body.agent_id,
                slot_date=body.slot_date.isoformat(),
                command_type=body.command_type,
                payload=body.payload,
                encoding=body.encoding,
                allowed_commands=active_settings.allowed_commands,
            )
        except ServiceError as error:
            raise convert_error(error) from error
        logger.info(
            "event_type=COMMAND agent_id=%s command_id=%s status=pending",
            body.agent_id,
            result["command_id"],
        )
        return result

    @application.get("/api/v1/commands/{agent_id}/next", dependencies=[Depends(require_token)])
    def next_command(agent_id: str) -> dict[str, object]:
        try:
            command = get_next_command(active_settings.db_path, agent_id)
        except ServiceError as error:
            raise convert_error(error) from error
        if command is not None:
            logger.info(
                "event_type=COMMAND agent_id=%s command_id=%s status=delivered",
                agent_id,
                command["command_id"],
            )
        return {"command": command}

    @application.post("/api/v1/results", status_code=201, dependencies=[Depends(require_token)])
    def results(body: ResultRequest) -> dict[str, object]:
        try:
            result = create_result(
                active_settings.db_path,
                agent_id=body.agent_id,
                command_id=body.command_id,
                success=body.success,
                payload=body.payload,
                encoding=body.encoding,
            )
        except ServiceError as error:
            raise convert_error(error) from error
        logger.info(
            "event_type=RESULT agent_id=%s command_id=%s status=%s duplicate=%s",
            body.agent_id,
            body.command_id,
            result["status"],
            result.get("duplicate", False),
        )
        return result

    @application.get("/api/v1/results/{agent_id}", dependencies=[Depends(require_token)])
    def agent_results(agent_id: str) -> dict[str, object]:
        try:
            values = list_results(active_settings.db_path, agent_id)
        except ServiceError as error:
            raise convert_error(error) from error
        return {"results": values}

    @application.get("/api/v1/events/{agent_id}", dependencies=[Depends(require_token)])
    def agent_events(agent_id: str) -> dict[str, object]:
        try:
            values = list_events(active_settings.db_path, agent_id)
        except ServiceError as error:
            raise convert_error(error) from error
        return {"events": values}

    @application.get("/operator", response_class=HTMLResponse)
    def operator(request: Request):
        return templates.TemplateResponse(
            request=request,
            name="operator.html",
            context={
                "agents": list_agents(active_settings.db_path),
                "events": list_events(active_settings.db_path),
                "allowed_commands": active_settings.allowed_commands,
            },
        )

    return application


app = create_app()


if __name__ == "__main__":
    import uvicorn

    runtime_settings = app.state.settings
    uvicorn.run(app, host=runtime_settings.host, port=runtime_settings.port)

