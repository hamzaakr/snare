# Runner/wiki image for the lab range. Build context: lab/runner.
FROM python:3.15-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY pyproject.toml ./
COPY snare_lab ./snare_lab
RUN pip install .
USER 65534:65534
CMD ["python", "-m", "snare_lab.agent_worker"]
