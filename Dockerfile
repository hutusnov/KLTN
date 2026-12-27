FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2 AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
FROM base AS build
WORKDIR /build
COPY requirements.lock pyproject.toml ./
RUN pip wheel --only-binary=:all: -r requirements.lock -w /wheels
COPY src/netpolguard/ src/netpolguard/
RUN pip wheel --no-deps -w /wheels .

FROM base
ARG TARGETARCH
ADD --checksum=sha256:9efe8d3facb23e1618cba36fb1c4e15ac9dc3ed5a2c2e18109e4a66b2bac12dc https://dl.k8s.io/release/v1.33.0/bin/linux/amd64/kubectl /usr/local/bin/kubectl
RUN --mount=type=bind,from=build,source=/wheels,target=/wheels \
    test "$TARGETARCH" = amd64 && chmod 0755 /usr/local/bin/kubectl && \
    pip install --no-cache-dir --no-index --find-links=/wheels netpolguard && pip check
ENV HOME=/tmp
WORKDIR /work
USER 65532:65532
ENTRYPOINT ["netpolguard"]
CMD ["--help"]
