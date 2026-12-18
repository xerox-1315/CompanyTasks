from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.registration import router, validation_error

app = FastAPI(title="CompanyTasks")
app.include_router(router)
app.add_exception_handler(RequestValidationError, validation_error)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
