FROM ghcr.io/astral-sh/uv:0.13.14 AS uv
FROM node:22-bookworm-slim AS node
FROM mcr.microsoft.com/devcontainers/python:3.12-bookworm

USER root

COPY --from=uv /uv /uvx /usr/local/bin/

COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules/npm /usr/local/lib/node_modules/npm
RUN ln -sf /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && npm install --global @openai/codex \
    && codex --version

ENV VIRTUAL_ENV=/opt/venv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

COPY pyproject.toml uv.lock /tmp/livemotion/
RUN uv sync --locked --project /tmp/livemotion --python 3.12 --no-python-downloads --no-cache \
    && uv pip check \
    && python -c "import ipykernel, matplotlib, mplsoccer, notebook, numpy, pandas, shap, sklearn; from statsbombpy import sb" \
    && chown -R vscode:vscode "${VIRTUAL_ENV}"
