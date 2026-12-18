import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from . import models, service
from .database import Base, engine, get_db
from .schemas import TaskCreate, TaskRead, TaskUpdate

logging.basicConfig(
    filename="studyflow.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    encoding="utf-8",
)

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    logging.getLogger("studyflow").info("Приложение запущено")
    yield
    logging.getLogger("studyflow").info("Приложение остановлено")

app = FastAPI(title="StudyFlow API", lifespan=lifespan)

@app.get("/api/tasks", response_model=list[TaskRead])
def read_tasks(db: Session = Depends(get_db)):
    return service.get_tasks(db)

@app.post("/api/tasks", response_model=TaskRead, status_code=201)
def add_task(data: TaskCreate, db: Session = Depends(get_db)):
    return service.create_task(db, data)

@app.put("/api/tasks/{task_id}", response_model=TaskRead)
def edit_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db)):
    task = service.update_task(db, task_id, data)
    if task is None:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task

@app.delete("/api/tasks/{task_id}", status_code=204)
def remove_task(task_id: int, db: Session = Depends(get_db)):
    if not service.delete_task(db, task_id):
        raise HTTPException(status_code=404, detail="Задача не найдена")

static_dir = Path(__file__).parent / "static"
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")