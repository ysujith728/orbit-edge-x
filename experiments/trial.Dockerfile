# Only the packages. The repository and the clip are mounted read-only by isolated_trials.py.
FROM python:3.12-slim
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir "ultralytics>=8.3,<9" psutil==7.2.2 pydantic==2.13.4 aiohttp paho-mqtt==2.2.0 "numpy>=2,<3" \
 && pip uninstall -y opencv-python && pip install --no-cache-dir "opencv-python-headless>=4.10,<5"
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 YOLO_CONFIG_DIR=/tmp/yolo
WORKDIR /repo
