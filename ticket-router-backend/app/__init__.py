"""
Ticket Router Backend Application
"""
__version__ = "1.0.0"
__author__ = "Ticket Router Team"

# This makes the app importable
from fastapi import FastAPI

def create_app() -> FastAPI:
    """Application factory function"""
    from app.main import app
    return app