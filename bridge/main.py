from dotenv import load_dotenv
load_dotenv()

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import JSONResponse

from bridge.api.routes import router as api_router
from bridge.ai.routes import router as ai_router
from bridge.api.responses import error_response
from bridge.project_loader import get_active_project
from bridge.watcher import start_project_watcher


@asynccontextmanager
async def lifespan(app: FastAPI):
    project = get_active_project()
    watcher = None
    if project:
        watcher = start_project_watcher(
            project["project_id"], project["project_root"]
        )
    app.state.project_watcher = watcher
    try:
        yield
    finally:
        if watcher is not None:
            watcher.stop()


app = FastAPI(
    title="Project Bridge",
    description="Live project inspection platform",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://project-bridge-nine.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=error_response(
            exc.status_code,
            str(exc.detail)
        )
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content=error_response(
            422,
            "Invalid request parameters."
        )
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content=error_response(
            500,
            "An internal server error occurred."
        )
    )


app.include_router(api_router)
app.include_router(ai_router)


@app.get("/")
def home():
    return {
        "message": "Project Bridge is running!",
        "status": "online"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}

