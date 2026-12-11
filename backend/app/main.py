from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.db import make_engine
from app.errors import register_handlers
from app.routers import auth, events


def create_app(settings: Settings | None = None, engine=None) -> FastAPI:
    """Build the app. Run with: uvicorn app.main:create_app --factory

    Tests pass their own settings and engine so each one gets an isolated database.
    """
    settings = settings or Settings()
    engine = engine or make_engine(settings.database_url)

    app = FastAPI(title="Event Ticket Booking API")
    app.state.settings = settings
    app.state.sessions = sessionmaker(engine, expire_on_commit=False)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_handlers(app)
    app.include_router(auth.router)
    app.include_router(events.router)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app
