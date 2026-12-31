FROM ubuntu:24.04 AS build
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates clang curl git libssl-dev lld
ADD https://raw.githubusercontent.com/anomalyco/blood/v0.0.27/tools/install/install.sh /tmp/install.sh
RUN useradd -m b && install -d -o b /src && chmod 644 /tmp/install.sh
USER b
ENV PATH=/home/b/.blood/bin:/usr/bin:/bin
RUN sh /tmp/install.sh --version 0.0.27
WORKDIR /src
COPY --chown=b . .
RUN blood test && blood build --release

FROM ubuntu:24.04
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libssl3t64 && rm -rf /var/lib/apt/lists/*
COPY --from=build /src/transfusarr /usr/local/bin/transfusarr
COPY assets /usr/local/share/transfusarr
RUN install -d -o 1000 -g 1000 -m 700 /data
USER 1000:1000
WORKDIR /data
VOLUME /data
EXPOSE 7475
HEALTHCHECK --interval=60s --timeout=5s --start-period=30s CMD ["transfusarr", "health"]
ENTRYPOINT ["transfusarr"]
CMD ["--listen", "0.0.0.0:7475"]
