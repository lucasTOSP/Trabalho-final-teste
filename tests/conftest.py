import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """API com um banco SQLite novo e isolado para cada teste."""
    monkeypatch.setenv("AGENDA_DB", str(tmp_path / "teste.db"))
    with TestClient(app) as c:  # o "with" dispara a criação das tabelas (lifespan)
        yield c
