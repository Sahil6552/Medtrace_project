FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
RUN useradd -m localapp && mkdir /records && chown localapp /records
COPY app.py documents.py extraction.py features.py lab.py tagger.py profiles.py launcher.py ./
COPY web/ ./web/
COPY examples/ ./examples/
COPY models/ ./models/
ENV MEDTRACE_DB=/records/scans.db PYTHONDONTWRITEBYTECODE=1
USER localapp
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/',timeout=3)"
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
