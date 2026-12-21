from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.auth import router as auth_router
from app.registration import router as registration_router, validation_error
from app.tasks import router as tasks_router
from app.users import router as users_router

app = FastAPI(title="CompanyTasks")
app.include_router(auth_router)
app.include_router(registration_router)
app.include_router(tasks_router)
app.include_router(users_router)
app.add_exception_handler(RequestValidationError, validation_error)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
