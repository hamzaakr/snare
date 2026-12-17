# Next.js standalone image for the `ui` service.
FROM node:26-slim AS base
ENV NEXT_TELEMETRY_DISABLED=1
# Node 25+ no longer bundles corepack; install the pnpm major used by CI.
RUN npm install -g pnpm@10 && npm cache clean --force
WORKDIR /app

FROM base AS deps
COPY frontend/package.json frontend/pnpm-lock.yaml frontend/pnpm-workspace.yaml ./
RUN pnpm install --frozen-lockfile

FROM base AS build
COPY --from=deps /app/node_modules ./node_modules
COPY frontend/ ./
RUN pnpm run build

FROM node:26-slim AS ui
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 HOSTNAME=0.0.0.0 PORT=3000
WORKDIR /app
RUN groupadd --system --gid 10001 snare && useradd --system --uid 10001 --gid snare --home /app snare
COPY --from=build --chown=snare:snare /app/.next/standalone ./
COPY --from=build --chown=snare:snare /app/.next/static ./.next/static
COPY --from=build --chown=snare:snare /app/public ./public
USER snare
EXPOSE 3000
CMD ["node", "server.js"]
