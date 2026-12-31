# Dashboard de retorno interno de material (dados simulados)
# Build:  docker build -t retorno-interno .
# Rodar:  docker run --rm -p 8501:8501 retorno-interno
# Depois abra http://localhost:8501
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY dados/ ./dados/
COPY sql/ ./sql/
COPY .streamlit/ ./.streamlit/

# Usuario sem privilegios; a pasta dados precisa ser gravavel
# porque o banco SQLite e gerado nela na primeira execucao.
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')" || exit 1

CMD ["streamlit", "run", "app/dashboard.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
