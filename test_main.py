"""FocusMate API 테스트 코드.

검증 범위:
1) GET /api/tasks
2) POST /api/tasks
3) PATCH /api/tasks/{task_id}/focus
   - focus_count 증가
   - 없는 task_id에 대한 404 처리
"""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import Base, app, get_db


@pytest.fixture()
def client(tmp_path: Path):
    """각 테스트마다 독립적인 SQLite DB를 사용하는 TestClient 픽스처."""

    test_db_path = tmp_path / "test_focusmate.db"
    test_db_url = f"sqlite:///{test_db_path}"

    test_engine = create_engine(
        test_db_url,
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_get_tasks_initially_empty(client: TestClient):
    """초기 상태에서 할 일 목록은 빈 배열이어야 한다."""

    response = client.get("/api/tasks")

    assert response.status_code == 200
    assert response.json() == []


def test_create_task(client: TestClient):
    """POST 요청으로 새 할 일을 생성할 수 있어야 한다."""

    response = client.post("/api/tasks", json={"title": "Write backend API"})
    data = response.json()

    assert response.status_code == 201
    assert data["id"] == 1
    assert data["title"] == "Write backend API"
    assert data["focus_count"] == 0
    assert data["completed"] is False


def test_increase_focus_count(client: TestClient):
    """PATCH 요청 시 focus_count가 1 증가해야 한다."""

    create_response = client.post("/api/tasks", json={"title": "Deep work session"})
    task_id = create_response.json()["id"]

    patch_response = client.patch(f"/api/tasks/{task_id}/focus")
    data = patch_response.json()

    assert patch_response.status_code == 200
    assert data["id"] == task_id
    assert data["focus_count"] == 1


def test_increase_focus_count_not_found(client: TestClient):
    """존재하지 않는 task_id로 PATCH 요청 시 404를 반환해야 한다."""

    response = client.patch("/api/tasks/999/focus")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


def test_delete_task(client: TestClient):
    """DELETE 요청으로 기존 할 일을 삭제할 수 있어야 한다."""

    create_response = client.post("/api/tasks", json={"title": "Task to delete"})
    task_id = create_response.json()["id"]

    delete_response = client.delete(f"/api/tasks/{task_id}")
    tasks_response = client.get("/api/tasks")

    assert delete_response.status_code == 204
    assert tasks_response.status_code == 200
    assert tasks_response.json() == []


def test_delete_task_not_found(client: TestClient):
    """존재하지 않는 task_id로 DELETE 요청 시 404를 반환해야 한다."""

    response = client.delete("/api/tasks/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"
