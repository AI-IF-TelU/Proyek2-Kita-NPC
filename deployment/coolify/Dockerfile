# Dipakai docker-compose.yml di root repo (context = root).
FROM python:3.13-slim AS config
WORKDIR /src
COPY deployment/ deployment/
RUN python deployment/coolify/siapkan.py /kita

FROM ollama/ollama:0.40.22 AS ollama
COPY --from=config /kita/ /kita/
COPY deployment/coolify/mulai.sh /kita/mulai.sh
ENTRYPOINT ["/bin/sh", "/kita/mulai.sh"]

FROM python:3.13-slim AS app
WORKDIR /srv
COPY app/requirements.txt app/requirements.txt
RUN pip install --no-cache-dir -r app/requirements.txt
COPY app/ app/
COPY data/scripts/card_v2.py data/scripts/card_v2.py
COPY --from=config /kita/models.json deployment/models.json
RUN useradd --create-home kitanpc
USER kitanpc
CMD ["streamlit", "run", "app/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--browser.gatherUsageStats=false"]
