"""Tests for repo service."""

import pytest
from sqlalchemy.orm import Session

from app.schemas.repo import RepoCreate
from app.services.repo_service import RepoService


class TestRepoService:
    """Test repository service."""

    @pytest.fixture
    def service(self, db_session):
        """Create service instance."""
        return RepoService(db_session)

    def test_create_repo(self, service):
        """Test creating a new repo."""
        repo_data = RepoCreate(name="TestRepo", friend_name="TestFriend")
        repo = service.create_repo(repo_data)

        assert repo.name == "TestRepo"
        assert repo.friend_name == "TestFriend"
        assert repo.status == "active"
        assert repo.id is not None

    def test_get_repo_by_id(self, service):
        """Test retrieving repo by ID."""
        repo_data = RepoCreate(name="TestRepo", friend_name="TestFriend")
        created = service.create_repo(repo_data)

        found = service.get_repo_by_id(created.id)
        assert found is not None
        assert found.id == created.id
        assert found.name == "TestRepo"

    def test_get_repo_by_id_not_found(self, service):
        """Test retrieving non-existent repo returns None."""
        import uuid
        found = service.get_repo_by_id(uuid.uuid4())
        assert found is None

    def test_list_repos_empty(self, service):
        """Test listing repos when empty."""
        repos = service.list_repos()
        assert len(repos) == 0

    def test_list_repos_with_data(self, service):
        """Test listing repos with data."""
        service.create_repo(RepoCreate(name="Repo1", friend_name="Friend1"))
        service.create_repo(RepoCreate(name="Repo2", friend_name="Friend2"))

        repos = service.list_repos()
        assert len(repos) == 2

    def test_get_repo_stats(self, service):
        """Test getting repo stats."""
        repo_data = RepoCreate(name="TestRepo", friend_name="TestFriend")
        repo = service.create_repo(repo_data)

        stats = service.get_repo_stats(repo.id)
        assert "commit_count" in stats
        assert "message_count" in stats
