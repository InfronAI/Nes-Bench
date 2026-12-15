FROM python:3.13-slim-trixie@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

ENV PYTHONUNBUFFERED=1
WORKDIR /tests
COPY requirements.txt /tmp/nes-requirements.txt
RUN pip install --no-cache-dir -r /tmp/nes-requirements.txt
RUN pip install --no-cache-dir --only-binary=:all: imageio-ffmpeg==0.6.0 \
    && ln -s "$(python -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())')" /usr/local/bin/ffmpeg
COPY nes.py game.py policy.py controller_overlay.py scoring.py verify.py test.sh /tests/
COPY scenario.json /tests/
