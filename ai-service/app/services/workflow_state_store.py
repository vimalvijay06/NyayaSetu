"""
NyayaSetu AI Service — Workflow State Persistence Store
=========================================================
Stores workflow execution states and CaseState snapshots for human-in-the-loop pause and resume.
"""

from typing import Dict, Optional
from app.schemas.member1_schemas import WorkflowStatusResponse


class WorkflowStateStore:
    """In-memory state persistence store for Member 1 workflows."""

    _instance = None
    _store: Dict[str, WorkflowStatusResponse] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(WorkflowStateStore, cls).__new__(cls)
            cls._store = {}
        return cls._instance

    def save_workflow(self, status: WorkflowStatusResponse) -> None:
        self._store[status.workflow_id] = status

    def get_workflow(self, workflow_id: str) -> Optional[WorkflowStatusResponse]:
        return self._store.get(workflow_id)

    def clear() -> None:
        self._store.clear()
