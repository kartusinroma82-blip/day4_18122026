from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import Base, get_db
test_engine = create_engine(
 "sqlite://",
 connect_args={"check_same_thread": False},
 poolclass=StaticPool
)
TestingSession = sessionmaker(
 bind=test_engine, autoflush=False, autocommit=False
)
def override_get_db():
 Base.metadata.create_all(bind=test_engine)
 db = TestingSession()
 try:
 yield db
 finally:
 db.close()
app.dependency_overrides[get_db] = override_get_db
def test_create_and_read_task():
 with TestClient(app) as client:
 response = client.post("/api/tasks", json={
 "title": "Тестовая задача",
 "description": "Проверка API",
 "priority": "high"
 })
 assert response.status_code == 201
 created = response.json()
 assert created["title"] == "Тестовая задача"
 result = client.get("/api/tasks")
 assert result.status_code == 200
 assert len(result.json()) == 1