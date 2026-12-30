from fastapi import FastAPI

from app.api.v2.chat import router as chat_router
from app.api.v2.uploads import router

app = FastAPI()
app.include_router(chat_router, prefix="/api/v2")
app.include_router(router, prefix="/api/v2")
