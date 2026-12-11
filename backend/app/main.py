from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.errors import register_handlers


def create_app() -> FastAPI:
    settings = Settings()
    app = FastAPI(title="Event Ticket Booking API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_handlers(app)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
