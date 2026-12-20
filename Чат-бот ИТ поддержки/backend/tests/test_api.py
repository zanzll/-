from collections.abc import Iterator
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    url = f'sqlite+aiosqlite:///{(tmp_path / "test.db").as_posix()}'
    migration = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    migration.attributes["database_url"] = url
    command.upgrade(migration, "head")
    with TestClient(create_app(url, "test-only-key-not-used-in-production-12345678")) as http:
        yield http


def signup(client: TestClient, name: str) -> dict[str, str]:
    response = client.post("/auth/register", json={"username": name, "password": "учебный-пароль"})
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def session(client: TestClient, headers: dict[str, str]) -> int:
    response = client.post("/chat/session", headers=headers)
    assert response.status_code == 201
    assert response.json()["created_at"].endswith("Z")
    return response.json()["id"]


def test_send_and_history(client: TestClient) -> None:
    headers = signup(client, "student")
    session_id = session(client, headers)
    response = client.post(
        "/chat/message", headers=headers, json={"session_id": session_id, "text": "  Не работает Wi-Fi  "}
    )
    assert response.status_code == 200
    pair = response.json()
    assert pair["user"]["text"] == "Не работает Wi-Fi"
    assert pair["user"]["sender"] == "user" and pair["bot"]["sender"] == "bot"
    assert "роутер" in pair["bot"]["text"]
    assert client.get(f"/chat/history/{session_id}", headers=headers).json() == [pair["user"], pair["bot"]]


def test_validation_and_clear(client: TestClient) -> None:
    headers = signup(client, "student")
    session_id = session(client, headers)
    for data in ({"session_id": session_id, "text": "   "}, {"session_id": 0, "text": "Привет"}):
        assert client.post("/chat/message", headers=headers, json=data).status_code == 422
    answer = client.post("/chat/message", headers=headers, json={"session_id": session_id, "text": "тест"})
    assert "Опишите" in answer.json()["bot"]["text"]
    assert client.delete(f"/chat/history/{session_id}", headers=headers).status_code == 204
    assert client.get(f"/chat/history/{session_id}", headers=headers).json() == []


def test_authentication_and_ownership(client: TestClient) -> None:
    assert client.post("/chat/session").status_code == 401
    first = signup(client, "student")
    second = signup(client, "stranger")
    session_id = session(client, first)
    assert client.get(f"/chat/history/{session_id}", headers=second).status_code == 404
    assert client.delete(f"/chat/history/{session_id}", headers=second).status_code == 404
    assert client.post(
        "/chat/message", headers=second, json={"session_id": session_id, "text": "тест"}
    ).status_code == 404
    assert client.post("/auth/login", json={"username": "student", "password": "wrong-password"}).status_code == 401
    assert client.post("/auth/login", json={"username": "student", "password": "учебный-пароль"}).status_code == 200
    assert client.post("/auth/register", json={"username": "student", "password": "учебный-пароль"}).status_code == 409
