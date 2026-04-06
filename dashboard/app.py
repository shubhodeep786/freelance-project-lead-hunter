import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from storage.database import init_db
from dashboard.routes import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Lead Hunter Dashboard", lifespan=lifespan)
app.include_router(router)

templates_dir = os.path.join(os.path.dirname(__file__), "templates")
