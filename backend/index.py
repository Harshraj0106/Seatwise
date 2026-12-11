"""Entrypoint for Vercel, which needs a module-level ASGI app.

Locally the app is built by the factory instead: uvicorn app.main:create_app --factory
"""

from app.main import create_app

app = create_app()
