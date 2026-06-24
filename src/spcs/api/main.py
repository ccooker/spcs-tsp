"""FastAPI application entry point."""

from fastapi import FastAPI

from spcs.api.routes import health, students

app = FastAPI(title="SPCS Transcript API", version="2.0.0")
app.include_router(health.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
