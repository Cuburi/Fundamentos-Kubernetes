FROM alpine:3.25@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
RUN apk add --no-cache git git-daemon
USER 10001:10001
WORKDIR /tmp
CMD ["sh", "-ec", "tar xzf /src/git.tar.gz && exec git -c safe.directory=/tmp/kubecafe.git daemon --reuseaddr --export-all --base-path=/tmp --port=9418 /tmp/kubecafe.git"]
