FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt /tmp/nes-requirements.txt
RUN pip install --no-cache-dir -r /tmp/nes-requirements.txt
COPY nes.py game.py play.py policy.py controller_overlay.py /app/
COPY scenario.json /app/
RUN useradd --create-home --shell /bin/bash agent \
    && chown -R agent:agent /app \
    && install -d -o agent -g agent /logs/artifacts /logs/agent
