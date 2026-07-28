"""Pytest defaults for Member 3 tests."""

import os

import pytest

# Keep scheduler / external providers quiet during tests
os.environ.setdefault("MEMBER3_SCHEDULER_ENABLED", "false")
os.environ.setdefault("SMS_TEST_MODE", "true")
os.environ.setdefault("VOICE_TEST_MODE", "true")
os.environ.setdefault("TELEPHONY_PROVIDER", "mock")
os.environ.setdefault("GEMINI_API_KEY", "")


@pytest.fixture(autouse=True)
def _reset_global_repo():
    from app.agents.member3.db.repository import repository

    repository.reset_memory()
    repository._use_db = False
    yield
    repository.reset_memory()
