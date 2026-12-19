from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.routers import (
    ambulances,
    auth,
    dispatches,
    hospitals,
    incidents,
    police,
    system,
    ws,
)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "ResQCorridor Intelligent Emergency Response Coordination Platform API. "
        "Dispatcher-assisted workflow coordinating ambulances, traffic police checkpoints, and hospitals."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.api_v1_prefix
app.include_router(system.router, prefix=prefix)
app.include_router(auth.router, prefix=prefix)
app.include_router(incidents.router, prefix=prefix)
app.include_router(ambulances.router, prefix=prefix)
app.include_router(hospitals.router, prefix=prefix)
app.include_router(dispatches.router, prefix=prefix)
app.include_router(police.router, prefix=prefix)
app.include_router(ws.router, prefix=prefix)
