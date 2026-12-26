from fastapi import FastAPI

from app.modules.giveaways.router import router as giveaways_router
from app.modules.listings.router import router as listings_router
from app.modules.messaging.router import router as messaging_router

app = FastAPI(title="YeneGebeya API", version="0.1.0")

app.include_router(listings_router, prefix="/api/v1")
app.include_router(messaging_router, prefix="/api/v1")
app.include_router(giveaways_router, prefix="/api/v1")


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}