# Graph Visualizer

An extensible platform for loading graphs from different data sources and displaying them in different ways. Data sources and visualizers are **plugins** that the platform discovers at runtime, so new ones can be added without changing the platform.

Project for the Software Components (SOK) course.

## Team

**Team name:** `Tim 12`

| Member | GitHub |
|---|---|
| `Nikola Pesic` | [Dzekanaa](https://github.com/Dzekanaa) |
| `Nikola Andjelkovic` | [`andjelkovic-sv38`](https://github.com/andjelkovic-sv38) |
| `Relja Pilipovic` | [`reljapilipovic`](https://github.com/reljapilipovic) |

## Features (Checkpoint 1)

- **Graph model:** directed and undirected graphs with typed node and edge attributes (`int`, `str`, `float`, `date`). Cyclic and disconnected graphs, self-loops and parallel edges are supported.
- **Plugin API:** abstract `DataSourcePlugin` (reads a source and returns a `Graph`) and `VisualizerPlugin` (renders a `Graph` to HTML).
- **Plugin discovery:** installed plugins are found through Python entry points (groups `graph.data_source` and `graph.visualizer`) and communicate with the platform only through the API.
- **Search:** case-insensitive text search over attribute names and values. The result is a subgraph.
- **Filter:** a single condition `<attribute> <comparator> <value>`, for example `age >= 30` or `born < 1999-01-01`. Comparators: `==`, `!=`, `>`, `>=`, `<`, `<=`. The value is converted to the type of the attribute. The result is a subgraph.
- **Successive operations:** search and filter can be applied one after another, with undo and reset back to the original graph.

## Requirements

- Python **3.10 or newer**
- Git


## Installation

All commands are run from the **repository root**. Do the steps in order.

### 1. Clone the repository

```bash
git clone https://github.com/Dzekanaa/graph-visualizer.git
cd graph-visualizer
```

### 2. Create and activate a virtual environment

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```
On Ubuntu/Debian, if `venv` is missing: `sudo apt install python3-venv`.

**Windows (PowerShell)**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows (cmd)**
```bat
py -m venv .venv
.venv\Scripts\activate.bat
```

The prompt now starts with `(.venv)`.

### 3. Install development dependencies

```bash
pip install -r requirements.txt
```

### 4. Install the components

Install the components **in this order**, because later ones depend on earlier ones. The commands are the same on every operating system.

| # | Folder | Description | Install command |
|---|---|---|---|
| 1 | `api` | Graph model and plugin API | `pip install -e ./api --config-settings editable_mode=compat` |
| 2 | `platform` | Core: plugin discovery, workspaces, search and filter | `pip install -e ./platform --config-settings editable_mode=compat` |
| 3 | `data_source_plugin-1` | JSON data source (social network) \* | `pip install -e ./data_source_plugin-1 --config-settings editable_mode=compat` |
| 4 | `data_source_plugin-2` | CSV data source (flights) \* | `pip install -e ./data_source_plugin-2 --config-settings editable_mode=compat` |
| 5 | `simple_visualizer` | Simple visualizer \* | `pip install -e ./simple_visualizer --config-settings editable_mode=compat` |
| 6 | `block_visualizer` | Block visualizer \* | `pip install -e ./block_visualizer --config-settings editable_mode=compat` |
| 7 | `graph_explorer` | Django web application \* | `pip install -r graph_explorer/requirements.txt` |

\* Added in later checkpoints. Skip components whose folder does not exist yet.

`-e` installs a component in editable mode, so code changes apply without reinstalling. `editable_mode=compat` is needed because the `api` folder in the repository root would otherwise hide the installed `api` package.

Plugins are registered through entry points when they are installed. If you change a plugin's `pyproject.toml` (name, entry points), run its install command again.

### 5. Verify the installation

```bash
python -c "from api.model import Graph, Node, Edge; print(Graph(directed=False))"
```

Expected output: `Graph(undirected, nodes=0, edges=0)`

## Running the tests

Run from the repository root with the virtual environment active.

```bash
# all tests
python -m pytest

# one component
python -m pytest api/tests -v
python -m pytest platform/tests -v
```

The platform tests use **stub plugins** (a fake data source and a fake visualizer) to verify that the platform finds plugins and communicates with them.

## Running the application

> Available once `graph_explorer` is implemented (later checkpoint).

```bash
python graph_explorer/manage.py runserver
```

Then open <http://127.0.0.1:8000/>.

## Project structure

```
graph-visualizer/
├── api/                      # Graph model and plugin API (installable library)
│   ├── api/
│   │   ├── exceptions.py     # Graph and plugin exceptions
│   │   ├── model/            # Graph, Node, Edge, attribute types
│   │   └── plugin/           # Plugin, DataSourcePlugin, VisualizerPlugin,
│   │                         # PluginParameter, ValueConverter
│   ├── tests/                # Unit tests of the graph model
│   └── pyproject.toml
├── platform/                 # Core (installable library, depends on api)
│   ├── graph_core/           # PluginLoader, PluginRegistry, GraphService,
│   │                         # Workspace, SearchQuery, FilterQuery
│   ├── tests/                # Search/filter tests, plugin communication
│   │                         # tests with stub plugins
│   └── pyproject.toml
├── data_source_plugin-1/     # JSON data source plugin
├── data_source_plugin-2/     # CSV data source plugin
├── simple_visualizer/        # Simple visualizer plugin
├── block_visualizer/         # Block visualizer plugin
├── graph_explorer/           # Django web application
├── docs/                     # Class diagram (.puml source and image)
├── requirements.txt          # Development dependencies
└── README.md
```

Dependencies: plugins depend only on `api`. `platform` depends only on `api` and finds plugins at runtime through entry points. `graph_explorer` depends on `platform` and on whatever plugins are installed in the virtual environment.

## Plugins

Plugins register themselves in their `pyproject.toml` under one of two entry point groups:

```toml
[project.entry-points."graph.data_source"]
my-source = "my_package.module:MyDataSourcePlugin"

[project.entry-points."graph.visualizer"]
my-visualizer = "my_package.module:MyVisualizerPlugin"
```

A data source extends `DataSourcePlugin` (`parameters()`, `load(params) -> Graph`), a visualizer extends `VisualizerPlugin` (`render(graph) -> str`). See the class diagram in `docs/`.

## Development workflow

- One GitHub issue per task, all attached to the milestone.
- One branch per issue: `feature-<name>` or `bugfix-<name>`, merged into `main` through a pull request.
- Every commit message starts with the issue number, for example `#2 Add Node class with typed attributes`.
