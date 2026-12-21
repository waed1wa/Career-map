FROM python:3.12-slim
ARG TARGETARCH
RUN pip install --no-cache-dir zstandard==0.23.0
COPY install.py .
RUN python install.py "$TARGETARCH" && minio --version && mkdir /data && chown 10001 /data
USER 10001
ENV HOME=/tmp
ENTRYPOINT ["minio"]
