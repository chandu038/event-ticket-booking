from fastapi import FastAPI
from app.api.routes.auth import router as auth_router
from app.core.exceptions import validation_exception_handler
from fastapi.exceptions import RequestValidationError
from app.api.routes.events import router as events_router
app = FastAPI()

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)
app.include_router(auth_router)
app.include_router(events_router)

@app.get("/api/health")
def health_check():
    return {"status": "ok"}