"""Test fixtures and configuration.

Uses PostgreSQL via settings.database_url for integration tests.
ORM models use PostgreSQL-specific JSONB and UUID types that SQLite
cannot render, so we connect to the real database.
"""

import os
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app

# Ensure tests always use the real PostgreSQL database
# Set TEST_DB_URL env var to override if needed
TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    settings.database_url,
)

engine = create_engine(
    TEST_DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Global override for all tests
app.dependency_overrides[get_db] = lambda: (
    db for db in (TestingSessionLocal(),) if False
)


@pytest.fixture(scope="session")
def db_engine():
    """Create test tables on the PostgreSQL database."""
    # Remove any stale tables from previous test runs
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield engine
    # Cleanup after all tests
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(db_engine):
    """Create a fresh database session for each test — rollback after."""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Create a test client that uses the real DB session (rolled back)."""
    def _get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_weflow_data():
    """Sample WeFlow JSON data for testing."""
    return {
        "weflow": {
            "version": "1.0.0",
            "exportedAt": "2024-01-15T10:30:00Z"
        },
        "session": {
            "wxid": "test_wx123",
            "nickname": "TestFriend",
            "remark": "测试好友",
            "displayName": "测试好友",
            "type": "私聊",
            "lastTimestamp": 1705315800,
            "messageCount": 3
        },
        "messages": [
            {
                "localId": 1,
                "createTime": 1705315600,
                "formattedTime": "2024-01-15 10:26:40",
                "type": "文本消息",
                "localType": 1,
                "content": "Hello",
                "isSend": 1,
                "senderUsername": "user",
                "senderDisplayName": "Me"
            },
            {
                "localId": 2,
                "createTime": 1705315700,
                "formattedTime": "2024-01-15 10:28:20",
                "type": "文本消息",
                "localType": 1,
                "content": "Hi there!",
                "isSend": 0,
                "senderUsername": "test_wx123",
                "senderDisplayName": "TestFriend"
            },
            {
                "localId": 3,
                "createTime": 1705315800,
                "formattedTime": "2024-01-15 10:30:00",
                "type": "文本消息",
                "localType": 1,
                "content": "How are you?",
                "isSend": 1,
                "senderUsername": "user",
                "senderDisplayName": "Me"
            }
        ]
    }


@pytest.fixture
def sample_repo_data():
    """Sample repository data for testing."""
    return {
        "name": "TestRepo",
        "friend_name": "TestFriend"
    }