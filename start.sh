#!/usr/bin/env bash
set -e

cd "$(dirname "$0")"

if [[ ! -f "cert.pem" || ! -f "key.pem" ]]; then
  echo "Gerando certificado HTTPS local..."
  openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"
fi

LAN_IP=$(hostname -I | awk '{print $1}')

cleanup() {
  echo ""
  echo "Encerrando FastAPI e Streamlit..."
  kill "$FASTAPI_PID" "$STREAMLIT_PID" 2>/dev/null || true
  wait "$FASTAPI_PID" "$STREAMLIT_PID" 2>/dev/null || true
  echo "Encerrado."
  exit 0
}

trap cleanup INT TERM

echo "=========================================="
echo "  Ambient Sound Memory — Iniciando..."
echo "=========================================="
echo "  Celular (HTTPS): https://${LAN_IP}:8000"
echo "  PC (FastAPI)   : https://localhost:8000"
echo "  Dashboard      : http://localhost:8501"
echo "  Pressione Ctrl+C para encerrar ambos."
echo "=========================================="

uv run uvicorn src.server:app \
  --host 0.0.0.0 \
  --port 8000 \
  --ssl-keyfile key.pem \
  --ssl-certfile cert.pem &
FASTAPI_PID=$!

uv run streamlit run app/dashboard.py --server.headless true &
STREAMLIT_PID=$!

wait

