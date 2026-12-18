# 🎧 Ambient Sound Memory

Observatório acústico em tempo real para captura, classificação e análise longitudinal de sons ambientais (pássaros, trânsito, vozes, sirenes, chuva, animais, etc.).

## Arquitetura

```mermaid
flowchart LR
    A[📱 Celular / Navegador<br/>Web Audio API 16 kHz] -->|HTTPS + WSS| B[⚡ FastAPI + Uvicorn<br/>WSL 2]
    B -->|Janelas 0.975s| C[🧠 MediaPipe YAMNet<br/>521 classes]
    C -->|Eventos + dBFS| D[(🗄️ SQLite<br/>sound_memory.db)]
    D --> E[📊 Streamlit Dashboard<br/>Palco Sonoro + Relógio 24h + Analytics]

    