from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, Any

from core.exceptions import WorkspaceNotFoundError
from core.workspace import Workspace

if TYPE_CHECKING:
    from api.model import Graph


class WorkspaceManager:
    # Keeps all workspaces of the application in memory (the user can work with several of them).
    # Framework independent: a web layer only keeps one WorkspaceManager (through GraphService).

    def __init__(self) -> None:
        self._workspaces: dict[str, Workspace] = {}

    def create(self, data_source_id: str, params: dict[str, Any], graph: Graph) -> Workspace:
        # Creates a workspace with a new unique id around the loaded graph
        workspace = Workspace(uuid.uuid4().hex, data_source_id, params, graph)
        self._workspaces[workspace.id] = workspace
        return workspace

    def get(self, workspace_id: str) -> Workspace:
        # Raises WorkspaceNotFoundError if there is no such workspace
        try:
            return self._workspaces[workspace_id]
        except KeyError:
            raise WorkspaceNotFoundError(f"Workspace '{workspace_id}' not found.") from None

    def remove(self, workspace_id: str) -> None:
        # Raises WorkspaceNotFoundError if there is no such workspace
        self.get(workspace_id)
        del self._workspaces[workspace_id]

    def all(self) -> list[Workspace]:
        return list(self._workspaces.values())