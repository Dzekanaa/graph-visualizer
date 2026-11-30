from __future__ import annotations

from typing import TYPE_CHECKING, Any

from core.filter_query import FilterQuery
from core.search_query import SearchQuery
from core.workspace import Workspace
from core.workspace_manager import WorkspaceManager

if TYPE_CHECKING:
    from api.plugin import DataSourcePlugin, VisualizerPlugin

    #   GraphService uses only these methods of the registry:
    #   get_data_source(identifier), get_visualizer(identifier), data_sources(), visualizers().
    # from core.plugin_registry import PluginRegistry


class GraphService:
    # Facade of the platform (Core): the only class a web layer (Django, Flask, FastAPI, CLI...) needs.
    # It knows nothing about the web: it takes plain values and returns workspaces / HTML strings.
    #
    #   data source plugin --load()--> graph --> Workspace (stored in WorkspaceManager)
    #   search / filter / undo / reset --> change the current graph of the workspace
    #   current graph --render()--> visualizer plugin --> HTML string

    # TODO(plugin-registry): implement PluginRegistry (plugin loading issue).
    def __init__(self, registry: PluginRegistry, workspaces: WorkspaceManager | None = None) -> None:
        self._registry = registry
        self._workspaces = workspaces if workspaces is not None else WorkspaceManager()

    # ------------------------------------------------------------ plugins
    def list_data_sources(self) -> list[DataSourcePlugin]:
        return self._registry.data_sources()

    def list_visualizers(self) -> list[VisualizerPlugin]:
        return self._registry.visualizers()

    # --------------------------------------------------------- workspaces
    def create_workspace(self, data_source_id: str, params: dict[str, Any]) -> Workspace:
        # Loads the graph through the data source plugin and stores it in a new workspace
        # Plugin errors (InvalidParameterError, DataSourceError) are not caught here
        plugin = self._registry.get_data_source(data_source_id)
        graph = plugin.load(params)
        return self._workspaces.create(data_source_id, params, graph)

    def get_workspace(self, workspace_id: str) -> Workspace:
        return self._workspaces.get(workspace_id)

    def list_workspaces(self) -> list[Workspace]:
        return self._workspaces.all()

    def remove_workspace(self, workspace_id: str) -> None:
        self._workspaces.remove(workspace_id)

    # ------------------------------------------------------ visualization
    def visualize(self, workspace_id: str, visualizer_id: str) -> str:
        # Sends the CURRENT graph of the workspace (the subgraph if search/filter is active)
        # to the visualizer plugin and returns its HTML
        workspace = self._workspaces.get(workspace_id)
        visualizer = self._registry.get_visualizer(visualizer_id)
        return visualizer.render(workspace.current_graph())

    # ----------------------------------------------------- search / filter
    def search(self, workspace_id: str, text: str) -> Workspace:
        # Raises InvalidQueryError for an empty query
        workspace = self._workspaces.get(workspace_id)
        workspace.apply(SearchQuery(text))
        return workspace

    def filter(self, workspace_id: str, expression: str) -> Workspace:
        # Raises InvalidQueryError (syntax, comparator) or FilterTypeError (wrong value type)
        workspace = self._workspaces.get(workspace_id)
        workspace.apply(FilterQuery.parse(expression))
        return workspace

    def undo(self, workspace_id: str) -> Workspace:
        workspace = self._workspaces.get(workspace_id)
        workspace.undo()
        return workspace

    def reset(self, workspace_id: str) -> Workspace:
        workspace = self._workspaces.get(workspace_id)
        workspace.reset()
        return workspace