ARG SCRUTINY_VERSION=v0.11.0-collector@sha256:1f7fdf5309fdf29f9c5acc9e93eb6e862f6b7a69052d4fbc871de82f1d6b2f78
ARG MICROCHECK_VERSION=1.4.0@sha256:c9f79cd408626de7c10f2d487d67339f49adf0ba61dde96ede65343269db1f85

FROM ghcr.io/tarampampam/microcheck:${MICROCHECK_VERSION} AS microcheck

FROM ghcr.io/analogj/scrutiny:${SCRUTINY_VERSION}

# Add a static HTTP probe for the configured Scrutiny API.
COPY --from=microcheck /bin/httpcheck /bin/httpcheck
