FROM python:3.15-alpine@sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apk update && apk upgrade --no-cache && rm -rf /var/cache/apk/* \
    && (python -m pip uninstall -y pip setuptools || true) \
    && rm -rf /usr/local/lib/python*/ensurepip \
    && addgroup -g 10001 -S appgroup && adduser -u 10001 -S appuser -G appgroup

WORKDIR /app
COPY worker.py .
RUN chown -R 10001:10001 /app

USER 10001:10001

CMD ["python", "worker.py"]
