# LiveMotion
AI-powered adaptive sports replays with what-if analysis

## Python environment

Run `uv sync --locked` from the repository root to install the shared Python
dependencies. Start Jupyter with `uv run --locked jupyter notebook`.

For a standalone script, declare its dependencies in the file:

```sh
uv add --script script.py pandas matplotlib
uv run script.py
```

The first command writes the dependency metadata at the top of the script.
Scripts with inline metadata run in their own environment. For scripts that
use the shared project dependencies, run `uv run --locked script.py`.
