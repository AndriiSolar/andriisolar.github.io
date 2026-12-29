"""Abwärtskompatibler ASGI-Entrypoint (`uvicorn server:app`), delegiert an `app.main:app`."""

from app.main import app

__all__ = ["app"]
