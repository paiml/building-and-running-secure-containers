FROM python:3.13.18-slim-trixie
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir uv==0.9.18 && uv sync --frozen --no-dev
RUN rm -rf secrets
RUN useradd --uid 1000 app && mkdir /data && chown app /data
USER 1000
ENV HOST=0.0.0.0 DB_PATH=/data/notes.db
EXPOSE 8303
CMD [".venv/bin/python", "app.py"]
