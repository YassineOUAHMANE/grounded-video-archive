FROM python:3.12-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data
COPY static ./static
RUN pip install --no-cache-dir .

ENV ARCHIVE_DATA=/app/data/archive.json
EXPOSE 8000
CMD ["uvicorn", "grounded_video_archive.app:app", "--host", "0.0.0.0", "--port", "8000"]
