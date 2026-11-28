FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY recallradar ./recallradar
COPY templates ./templates
COPY static ./static
COPY data ./data
RUN pip install --no-cache-dir .
EXPOSE 8000
CMD ["uvicorn", "recallradar.app:app", "--host", "0.0.0.0", "--port", "8000"]
