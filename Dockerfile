FROM python:3.11.14-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DEMANDOS_STATE=/data
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* \
 && useradd -m planner && mkdir /data && chown planner /data
WORKDIR /opt/demandos
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY app app
COPY web web
USER planner
EXPOSE 8061
HEALTHCHECK --interval=15s --timeout=4s --start-period=30s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8061/api/v1/health/ready',timeout=3)"
CMD ["python","-m","uvicorn","app.main:app","--host","0.0.0.0","--port","8061","--no-access-log"]
