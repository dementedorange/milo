FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY milo ./milo
RUN pip install --no-cache-dir .
COPY persona.md ./
ENV MILO_MEMORY_PATH=/data/memory
VOLUME /data
CMD ["python", "-m", "milo", "bot"]
