# BidPilot server image for Railway (or any container host).
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY BidPilot/requirements-hosted.txt /tmp/requirements-hosted.txt
RUN pip install --no-cache-dir -r /tmp/requirements-hosted.txt
COPY . /app
CMD ["/bin/sh", "/app/BidPilot/deploy/run_hosted.sh"]
