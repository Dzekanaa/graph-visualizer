"""Graph container."""

from __future__ import annotations

from collections import deque
from typing import Iterable

from api.exceptions import DuplicateIdError, EdgeNotFoundError, NodeNotFoundError
from api.model.edge import Edge
from api.model.node import Node


class Graph:
    """A directed or undirected graph.

    Directedness belongs to the whole graph. Multiple edges between the same
    nodes and self-loops are allowed. Cyclic, acyclic and disconnected graphs
    are all supported.
    """

    def __init__(self, directed: bool = True) -> None:
        self._directed = directed
        self._nodes_by_id: dict[str, Node] = {}
        self._edges_by_id: dict[str, Edge] = {}

    # ------------------------------------------------------------ access
    def is_directed(self) -> bool:
        return self._directed

    def nodes(self) -> list[Node]:
        return list(self._nodes_by_id.values())

    def edges(self) -> list[Edge]:
        return list(self._edges_by_id.values())

    def get_node(self, node_id: str) -> Node:
        try:
            return self._nodes_by_id[node_id]
        except KeyError:
            raise NodeNotFoundError(f"Node '{node_id}' not found") from None

    def get_edge(self, edge_id: str) -> Edge:
        try:
            return self._edges_by_id[edge_id]
        except KeyError:
            raise EdgeNotFoundError(f"Edge '{edge_id}' not found") from None

    # --------------------------------------------------------- mutation
    def add_node(self, node: Node) -> None:
        if node.id in self._nodes_by_id:
            raise DuplicateIdError(f"Node '{node.id}' already exists")
        self._nodes_by_id[node.id] = node

    def add_edge(self, edge: Edge) -> None:
        """Add an edge. Both endpoints must already be nodes of this graph."""
        if edge.id in self._edges_by_id:
            raise DuplicateIdError(f"Edge '{edge.id}' already exists")
        for endpoint in (edge.source, edge.target):
            if self._nodes_by_id.get(endpoint.id) is not endpoint:
                raise NodeNotFoundError(
                    f"Endpoint '{endpoint.id}' of edge '{edge.id}' is not in the graph"
                )
        self._edges_by_id[edge.id] = edge

    def remove_node(self, node_id: str) -> None:
        """Remove a node together with all edges attached to it."""
        node = self.get_node(node_id)
        incident = [
            edge_id
            for edge_id, edge in self._edges_by_id.items()
            if edge.source is node or edge.target is node
        ]
        for edge_id in incident:
            del self._edges_by_id[edge_id]
        del self._nodes_by_id[node_id]

    def remove_edge(self, edge_id: str) -> None:
        self.get_edge(edge_id)  # raises EdgeNotFoundError
        del self._edges_by_id[edge_id]

    # ---------------------------------------------------------- queries
    def neighbors(self, node_id: str) -> list[Node]:
        """Nodes reachable over one edge.

        Directed graph: targets of outgoing edges.
        Undirected graph: nodes on the other end of any attached edge.
        A node with a self-loop is its own neighbor.
        """
        node = self.get_node(node_id)
        found: dict[str, Node] = {}
        for edge in self._edges_by_id.values():
            if edge.source is node:
                found.setdefault(edge.target.id, edge.target)
            if not self._directed and edge.target is node:
                found.setdefault(edge.source.id, edge.source)
        return list(found.values())

    def is_connected(self) -> bool:
        """True if the graph is (weakly) connected; edge direction is ignored.

        An empty graph is considered connected.
        """
        if not self._nodes_by_id:
            return True
        adjacency: dict[str, set[str]] = {nid: set() for nid in self._nodes_by_id}
        for edge in self._edges_by_id.values():
            adjacency[edge.source.id].add(edge.target.id)
            adjacency[edge.target.id].add(edge.source.id)

        start = next(iter(self._nodes_by_id))
        visited = {start}
        queue = deque([start])
        while queue:
            for other in adjacency[queue.popleft()]:
                if other not in visited:
                    visited.add(other)
                    queue.append(other)
        return len(visited) == len(self._nodes_by_id)

    def has_cycle(self) -> bool:
        """True if the graph contains a cycle (self-loops and parallel edges
        in an undirected graph count as cycles)."""
        return (
            self._has_cycle_directed()
            if self._directed
            else self._has_cycle_undirected()
        )

    def _has_cycle_directed(self) -> bool:
        # Kahn's algorithm: if not every node can be removed, there is a cycle.
        in_degree = {nid: 0 for nid in self._nodes_by_id}
        outgoing: dict[str, list[str]] = {nid: [] for nid in self._nodes_by_id}
        for edge in self._edges_by_id.values():
            in_degree[edge.target.id] += 1
            outgoing[edge.source.id].append(edge.target.id)

        queue = deque(nid for nid, deg in in_degree.items() if deg == 0)
        processed = 0
        while queue:
            current = queue.popleft()
            processed += 1
            for target in outgoing[current]:
                in_degree[target] -= 1
                if in_degree[target] == 0:
                    queue.append(target)
        return processed != len(self._nodes_by_id)

    def _has_cycle_undirected(self) -> bool:
        # Union-find: an edge joining two already connected nodes closes a cycle.
        parent = {nid: nid for nid in self._nodes_by_id}

        def find(x: str) -> str:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for edge in self._edges_by_id.values():
            root_a, root_b = find(edge.source.id), find(edge.target.id)
            if root_a == root_b:
                return True
            parent[root_a] = root_b
        return False

    def subgraph(self, nodes: Iterable[Node]) -> Graph:
        """New graph with the given nodes.

        Node (and edge) objects are shared with the original graph. An edge is
        kept only if both of its endpoints are kept. Raises NodeNotFoundError
        if a node does not belong to this graph.
        """
        kept: dict[str, Node] = {}
        for node in nodes:
            if self._nodes_by_id.get(node.id) is not node:
                raise NodeNotFoundError(f"Node '{node.id}' is not in this graph")
            kept[node.id] = node

        sub = Graph(self._directed)
        for node in self._nodes_by_id.values():  # keep original order
            if node.id in kept:
                sub.add_node(node)
        for edge in self._edges_by_id.values():
            if edge.source.id in kept and edge.target.id in kept:
                sub.add_edge(edge)
        return sub

    def __repr__(self) -> str:
        kind = "directed" if self._directed else "undirected"
        return (
            f"Graph({kind}, nodes={len(self._nodes_by_id)}, "
            f"edges={len(self._edges_by_id)})"
        )
