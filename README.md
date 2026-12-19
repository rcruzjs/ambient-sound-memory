# 🎧 Ambient Sound Memory

Observatório acústico em tempo real para captura, classificação e análise longitudinal de sons ambientais (pássaros, trânsito, vozes, sirenes, chuva, animais, etc.).

## 🏗️ Arquitetura

```mermaid
flowchart LR
    subgraph Cliente["📱 Cliente Móvel (Wi-Fi)"]
        A["Navegador Mobile<br/>static/index.html<br/>Web Audio API (16 kHz)"]
    end

    subgraph Backend["⚡ Backend Local (WSL 2 — Porta 8000)"]
        B["FastAPI + Uvicorn<br/>src/server.py<br/>HTTPS + WebSocket"]
        C["MediaPipe YAMNet<br/>src/classifier.py<br/>yamnet.tflite (521 classes)<br/>+ Cálculo RMS dBFS"]
    end

    subgraph Dados["🗄️ Persistência"]
        D[("SQLite<br/>data/sound_memory.db<br/>capture_sessions<br/>sound_events")]
    end

    subgraph Frontend["📊 Visualização (Porta 8501)"]
        E["Streamlit Dashboard<br/>app/dashboard.py + app/visuals.py<br/>Palco Sonoro • Relógio 24h • Analytics"]
    end

    A -->|"Áudio PCM 16 kHz (WSS)"| B
    B -->|"Janelas ~0.975s"| C
    C -->|"Classes + Score + dBFS"| D
    B -.->|"Feedback ao vivo (dBFS + Badges)"| A
    D -->|"Consultas SQL"| E



# 🎧 Ambient Sound Memory

Observatório acústico em tempo real para captura, classificação e análise longitudinal de sons ambientais (pássaros, trânsito, motos, vozes, sirenes, chuva, animais, entre outros) rodando localmente com **MediaPipe YAMNet**, **FastAPI**, **SQLite** e **Streamlit**.

---

## ✨ Recursos do Projeto

### 1. Captura Móvel em Tempo Real (HTTPS / WebSocket)
- **Cliente web responsivo (`static/index.html`):** funciona direto no navegador do celular (sem precisar instalar aplicativo), usando a Web Audio API com *downsampling* para **16 kHz** em tempo real.
- **Metadados completos por sessão:** registra nome da sessão, local exato, bairro, tipo de ambiente, posição do microfone, clima, observações e duração planejada (ou parada manual).
- **Retorno ao vivo na tela do celular:** exibe medidor de intensidade sonora (**dBFS**), categorias detectadas a cada janela de ~0,975s e mantém a tela ativa via *Wake Lock*.

### 2. Classificação Acústica Local e Persistência
- **Inferência local em CPU (`src/classifier.py`):** usa o modelo **MediaPipe YAMNet (`yamnet.tflite`, 521 classes)** com download automático na primeira execução e cálculo de energia sonora em **RMS dBFS**.
- **Agrupamento em Macro-categorias (`src/config.py`):** consolida as classes brutas do YAMNet em grupos analíticos (`Passaros_Natureza`, `Transito_Pesado`, `Motos_Carros`, `Buzinas_Alertas`, `Emergencia`, `Vozes_Humanas`, `Animais_Domesticos`, `Outros`).
- **Banco de dados SQLite (`data/sound_memory.db`):** estrutura relacional com `capture_sessions` e `sound_events`, indexada por sessão, data, hora, minuto e macro-categoria para consultas históricas rápidas.

### 3. Dashboard Interativo em Tema Escuro Unificado
- **🎬 Palco Sonoro (Lúdico):** player animado em circulação contínua (loop) da data/hora inicial até a final da captura, exibindo ícone representativo do som dominante, equalizador proporcional ao dBFS, sons secundários simultâneos, controle de velocidade (`0.5x` a `8x`), barra clicável e esteira navegável de amostragens.
- **🕰️ Relógio Acústico 24h:** gráfico polar que distribui as 24 horas do dia em círculo, destacando o volume de detecções e o ícone do som predominante em cada faixa horária.
- **📊 Análise Técnica:** cartões de KPI, linha do tempo minuto a minuto, mapa de calor por hora do dia, ranking de macro-categorias, tabela detalhada das classes YAMNet com ícones e histórico de sessões.
- **Mapeamento Visual em 3 Camadas (`app/visuals.py`):** atribui ícone, rótulo em português e cor temática para todas as famílias de sons do YAMNet (correspondência exata + regras por palavra-chave + fallback por macro-categoria).

---

## 📁 Estrutura de Diretórios

```text
ambient-sound-memory/
├── .streamlit/
│   └── config.toml          # Tema escuro nativo do Streamlit
├── app/
│   ├── dashboard.py         # Dashboard completo (Palco Sonoro, Relógio 24h e Análise Técnica)
│   └── visuals.py           # Mapeamento de ícones, rótulos em PT-BR e cores por classe YAMNet
├── src/
│   ├── __init__.py
│   ├── config.py            # Parâmetros de áudio (16 kHz), caminhos e macro-categorias
│   ├── storage.py           # Camada SQLite (tabelas capture_sessions e sound_events)
│   ├── classifier.py        # Wrapper MediaPipe YAMNet + cálculo de RMS dBFS
│   └── server.py            # Backend FastAPI (API REST + WebSocket de captura)
├── static/
│   └── index.html           # Interface web mobile para gravação e envio do áudio
├── data/                    # (gerado em runtime / ignorado no Git) sound_memory.db
├── models/                  # (gerado em runtime / ignorado no Git) yamnet.tflite
├── start.sh                 # Script único para subir FastAPI (HTTPS) e Streamlit juntos
├── pyproject.toml           # Dependências e metadados gerenciados via uv
├── .gitignore               # Ignora .venv, banco SQLite, modelo .tflite e certificados SSL
└── README.md