FROM node:22-bookworm-slim AS build
RUN package="opencode-linux-$(node -p process.arch)" \
    && npm install --prefix /build --ignore-scripts --no-audit --no-fund "$package@1.19.6" \
    && cp "/build/node_modules/$package/bin/opencode" /opencode \
    && test "$(/opencode --version)" = "1.19.6"

FROM debian:bookworm-slim
COPY --from=build /opencode /usr/local/bin/opencode
USER 1000:1000
ENTRYPOINT ["/usr/local/bin/opencode"]
