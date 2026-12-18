# 🎧 Ambient Sound Memory

Observatório acústico em tempo real para captura, classificação e análise longitudinal de sons ambientais (pássaros, trânsito, vozes, sirenes, chuva, animais, etc.).

## Arquitetura

```mermaid
flowchart LR
    A[📱 Celular / Navegador<br/>Web Audio API 16 kHz] -->|HTTPS + WSS| B[⚡ FastAPI + Uvicorn<br/>WSL 2]
    B -->|Janelas 0.975s| C[🧠 MediaPipe YAMNet<br/>521 classes]
    C -->|Eventos + dBFS| D[(🗄️ SQLite<br/>sound_memory.db)]
    D --> E[📊 Streamlit Dashboard<br/>Palco Sonoro + Relógio 24h + Analytics]


Principais Recursos
Captura móvel via navegador (HTTPS/WSS): coleta áudio em 16 kHz direto do celular na rede Wi-Fi, com metadados de sessão (local, bairro, clima, posição do microfone e duração planejada).

Classificação local em tempo real: inferência em CPU com MediaPipe YAMNet (yamnet.tflite), cálculo de volume em dBFS e agrupamento em macro-categorias.

Persistência estruturada: banco SQLite (capture_sessions e sound_events) indexado por data, hora, minuto e categoria.

Dashboard interativo em tema escuro:

Palco Sonoro (Lúdico): player contínuo em loop com ícones para cada classe sonora, equalizador proporcional ao volume e esteira navegável de amostragens.

Relógio Acústico 24h: gráfico polar mostrando o som predominante em cada hora do dia.

Análise Técnica: linha do tempo minuto a minuto, mapa de calor por hora, ranking de macro-categorias e detalhamento das classes YAMNet.

ambient-sound-memory/
├── .streamlit/config.toml   # Tema escuro nativo do Streamlit
├── app/
│   ├── dashboard.py         # Interface Streamlit (Palco Sonoro, Relógio 24h e Analytics)
│   └── visuals.py           # Mapeamento de ícones, rótulos e cores das classes YAMNet
├── src/
│   ├── config.py            # Parâmetros de áudio, caminhos e macro-categorias
│   ├── storage.py           # Camada SQLite (sessões e eventos)
│   ├── classifier.py        # Wrapper MediaPipe YAMNet + cálculo de RMS dBFS
│   └── server.py            # Backend FastAPI + endpoint WebSocket
├── static/index.html        # Cliente web mobile para captura
├── start.sh                 # Script único para subir FastAPI e Streamlit
└── pyproject.toml           # Dependências gerenciadas via uv


Instalação e Execução (WSL 2 / Linux)
1. Dependências de sistema (necessárias para o MediaPipe no Linux/WSL 2)
Bash
sudo apt update && sudo apt install -y libgles2 libegl1 libgl1 openssl
2. Ambiente Python com uv
Bash
uv sync
3. Iniciar servidor e dashboard juntos
Bash
chmod +x start.sh
./start.sh
Na primeira execução, o certificado HTTPS local (cert.pem/key.pem) e o modelo yamnet.tflite são criados/baixados automaticamente.

Acesso pelo celular no Windows 11 (WSL 2)
Configure %USERPROFILE%\.wslconfig com networkingMode=mirrored e reinicie o WSL (wsl --shutdown).

Libere a porta TCP 8000 no Hyper-V Firewall e no Firewall do Windows/antivírus.

Acesse https://<IP_WIFI_DO_PC>:8000 no navegador do celular (mesma rede Wi-Fi).


