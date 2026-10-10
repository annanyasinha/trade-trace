from fastapi import FastAPI

from backend.app.routers import alerts, dashboard, events, health, trades


app = FastAPI(title="Trade Trace API", version="0.1.0")

app.include_router(health.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(trades.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(alerts.router, prefix="/api/v1")
