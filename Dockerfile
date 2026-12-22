# Imagem única para o job do dia D e para o painel (o comando muda no docker-compose.yml).
# Sem segredo na imagem: o token do Kaggle entra só por variável de ambiente, na hora de rodar.
FROM python:3.12-slim

# curl e unzip: usados por scripts/baixar_dados.sh. libgomp1: o LightGBM exige e não traz no pacote.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl unzip ca-certificates libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Container sem root. Os diretórios de dados e resultados já nascem do usuário "app", e os volumes
# nomeados do compose herdam esse dono.
RUN useradd --create-home --uid 10001 app
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app src ./src
COPY --chown=app:app app ./app
COPY --chown=app:app scripts ./scripts
RUN mkdir -p /app/data /app/resultados && chown app:app /app/data /app/resultados

USER app
ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    RESULTADOS_DIR=/app/resultados \
    DADOS_DIR=/app/data/extraido

EXPOSE 8501
CMD ["streamlit", "run", "app/painel.py", "--server.port=8501", "--server.address=0.0.0.0", "--browser.gatherUsageStats=false"]
