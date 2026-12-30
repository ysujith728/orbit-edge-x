# Live Head only. Workers stay native so they can reach cameras.
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
COPY requirements/dashboard-integration.txt ./requirements/
RUN pip install --no-cache-dir -r requirements/dashboard-integration.txt \
    && useradd --create-home orbit
COPY shared ./shared
COPY src ./src
COPY orbit_edge ./orbit_edge
COPY examples ./examples
USER orbit
EXPOSE 8765
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8765/v1/snapshot', timeout=2)"]
ENTRYPOINT ["python", "-m", "orbit_edge.live", "head", "--lan"]
CMD ["--topology", "examples/two-phones.json"]
