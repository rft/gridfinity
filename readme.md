# gridfinity

Parametric Gridfinity models built with [build123d](https://github.com/gumyr/build123d) / [CadQuery](https://github.com/CadQuery/cadquery), previewed live in VS Code via [OCP CAD Viewer](https://github.com/bernhard-42/vscode-ocp-cad-viewer).

## Prerequisites

- [Nix](https://nixos.org/download) with flakes enabled
- [direnv](https://direnv.net/) (optional, but recommended for automatic shell activation)
- [VS Code](https://code.visualstudio.com/) with the **OCP CAD Viewer** extension (see below)

## Setup

### 1. Enter the dev shell with Nix

The project is pinned via [flake.nix](flake.nix) + [devenv.nix](devenv.nix). This provides Python 3.12, [uv](https://github.com/astral-sh/uv), and all native libraries (`mesa`, `libGL`, etc.) required by the CAD kernel.

```bash
nix develop --impure
```

On first run, `uv sync` will install the Python dependencies from [pyproject.toml](pyproject.toml) into `.devenv/state/venv/`.

### 2. (Recommended) direnv for auto-activation

With direnv installed, you can have the dev shell load automatically whenever you `cd` into the project.

Create a `.envrc` in the project root:

```bash
echo "use flake --impure" > .envrc
direnv allow
```

Now the environment activates on entering the directory and unloads on leaving. VS Code will pick up the Python interpreter from the activated shell if you launch `code .` from inside it (or install the [direnv extension](https://marketplace.visualstudio.com/items?itemName=mkhl.direnv)).

### 3. Install the OCP CAD Viewer extension

To view the generated 3D models inside VS Code:

1. Open the Extensions panel (`Ctrl+Shift+X`).
2. Search for **OCP CAD Viewer** (publisher: *bernhard-42*), or install from the marketplace: <https://marketplace.visualstudio.com/items?itemName=bernhard-42.ocp-cad-viewer>.
3. Open the OCP CAD Viewer sidebar and click **Open Viewer** to start the preview server.
4. Run a model script — calls to `show()` / `show_object()` from `ocp_vscode` will render in the viewer panel.

## Usage

With the dev shell active and the viewer open:

```bash
uv run python path/to/model.py
```

The model will appear in the OCP CAD Viewer panel. Edit and re-run to iterate.
