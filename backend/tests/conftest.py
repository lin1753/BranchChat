"""Test fixtures and configuration."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Override DB dependency for testing."""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


# Apply override
app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(scope="session")
def db_engine():
    """Create test database engine."""
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(db_engine):
    """Create a fresh database session for each test."""
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    """Create a test client with test DB session."""
    def override_get_db_inner():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db_inner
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
