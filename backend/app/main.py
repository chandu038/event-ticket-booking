from fastapi import FastAPI
from app.api.routes.auth import router as auth_router
from app.core.exceptions import validation_exception_handler
from fastapi.exceptions import RequestValidationError
from app.api.routes.events import router as events_router
from app.api.routes import bookings
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://event-ticket-booking-xi-ochre.vercel.app/"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)
app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler,
)
app.include_router(auth_router)
app.include_router(events_router)
app.include_router(bookings.router)

@app.get("/api/health")
def health_check():
    return {"status": "ok"}