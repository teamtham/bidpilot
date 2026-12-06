# BidPilot server image for Railway (or any container host).
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
# QwenWork's gateway answers system curl with JSON (see qwenwork_api._use_curl).
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY BidPilot/requirements-hosted.txt /tmp/requirements-hosted.txt
RUN pip install --no-cache-dir -r /tmp/requirements-hosted.txt
COPY . /app
CMD ["/bin/sh", "/app/BidPilot/deploy/run_hosted.sh"]
