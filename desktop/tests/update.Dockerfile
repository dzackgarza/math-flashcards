ARG OFFLINE_IMAGE
FROM ${OFFLINE_IMAGE}
RUN apt-get update \
    && apt-get install --yes --no-install-recommends libglib2.0-bin libgtk-3-0 libwebkit2gtk-4.1-0 strace \
    && rm -r /var/lib/apt/lists
