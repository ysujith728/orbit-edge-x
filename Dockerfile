# Live Head with its dashboard. Workers stay native so they can reach cameras.
FROM node:24-slim AS dashboard
WORKDIR /dashboard
COPY dashboard/package.json dashboard/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY dashboard/index.html dashboard/tsconfig.json dashboard/vite.config.ts ./
COPY dashboard/src ./src
RUN npx vite build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
COPY requirements/dashboard-integration.txt ./requirements/
RUN pip install --no-cache-dir -r requirements/dashboard-integration.txt \
    && useradd --create-home orbit \
    && install -d -o orbit /app/runtime
COPY shared ./shared
COPY src ./src
COPY orbit_edge ./orbit_edge
COPY examples ./examples
COPY --from=dashboard /dashboard/dist ./dashboard/dist
VOLUME /app/runtime
USER orbit
EXPOSE 8765
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8765/v1/snapshot', timeout=2)"]
ENTRYPOINT ["python", "-m", "orbit_edge.live", "head", "--lan"]
CMD ["--topology", "examples/two-phones.json"]
