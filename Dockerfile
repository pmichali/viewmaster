FROM python:3.13-slim-trixie

# Fault handler dumps traceback on seg faults
# Unbuffered sends stdout/stderr to log vs buffering
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONFAULTHANDLER=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONPATH=/code \
    PATH="/code/.venv/bin:$PATH"

# The system library that psycopg 3 needs; Django uses that driver when it is installed
RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv

WORKDIR /code

# Dependencies first, so that this layer is reused when only the source changes.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-default-groups

COPY README.txt LICENSE ./
COPY scripts/runserver.bash ./scripts/
COPY movie_library/ ./movie_library/
RUN chmod +x /code/scripts/runserver.bash

# Gunicorn; nginx, in the same pod, serves port 80
EXPOSE 8080

CMD ["/code/scripts/runserver.bash"]
