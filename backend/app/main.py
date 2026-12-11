from fastapi import FastAPI

from app.errors import register_handlers


def create_app() -> FastAPI:
    app = FastAPI(title="Event Ticket Booking API")
    register_handlers(app)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
