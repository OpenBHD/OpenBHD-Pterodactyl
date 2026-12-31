FROM docker.io/library/debian:bookworm-slim@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c AS base

FROM base AS builder
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl g++ make \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /build
RUN curl -fsSL --retry 3 --proto '=https' \
    https://codeload.github.com/OpenBHD/OpenBHD-Server/tar.gz/a71dee955f6484021e74223c61723865a6e0ae4c -o server.tar.gz \
    && echo 'c8e27ac5e5575292a75c280b23ba2aee3511361d812b59dc6a2ba11c6dab828b  server.tar.gz' | sha256sum -c - \
    && mkdir server && tar -xzf server.tar.gz --strip-components=1 -C server
RUN curl -fsSL --retry 3 --proto '=https' \
    https://codeload.github.com/OpenBHD/OpenBHD/tar.gz/6d273572835ab00250c7c3a6092933d6fb161547 -o engine.tar.gz \
    && echo '9f18b722742606fa5edf8d2876ef7692fce22ef075c5333f6243fde85de78810  engine.tar.gz' | sha256sum -c - \
    && mkdir engine && tar -xzf engine.tar.gz --strip-components=1 -C engine
WORKDIR /build/server
RUN sh host/build.sh ../engine

FROM base AS runtime
LABEL org.opencontainers.image.source="https://github.com/OpenBHD/OpenBHD-Pterodactyl" \
      org.opencontainers.image.licenses="MIT"
RUN apt-get update && apt-get install -y --no-install-recommends python3 libstdc++6 tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 --user-group --shell /usr/sbin/nologin container
WORKDIR /opt/openbhd
COPY --from=builder /build/server/dist/openbhd-host ./dist/openbhd-host
COPY --from=builder /build/server/control.py /build/server/rotation.py ./
COPY --from=builder /build/server/LICENSE ./LICENSE.server
COPY --from=builder /build/engine/LICENSE ./LICENSE.engine
COPY LICENSE entrypoint.py ./
ENV USER=container HOME=/home/container OPENBHD_SANDBOX=report
WORKDIR /home/container
USER container
EXPOSE 17480/tcp
ENTRYPOINT ["/usr/bin/python3", "-IBu", "/opt/openbhd/entrypoint.py"]
