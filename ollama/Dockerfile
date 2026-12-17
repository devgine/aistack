# Ollama avec un modèle Ministral intégré à l'image.
ARG OLLAMA_VERSION=latest
FROM ollama/ollama:${OLLAMA_VERSION}

# Modèle de base et nom sous lequel il est servi
ARG BASE_MODEL=lfm3:1.7b
ARG MINI_MODEL=nemotron-3.5-decision
# Hermes Agent exige un contexte d'au moins 64 000 tokens
ARG NUM_CTX=65536

# Hors de /root/.ollama, pour qu'un volume ne masque pas les modèles
ENV OLLAMA_MODELS=/opt/ollama/models \
    OLLAMA_CONTEXT_LENGTH=${NUM_CTX} \
    OLLAMA_KEEP_ALIVE=24h

RUN set -eu; \
    ollama serve > /tmp/ollama.log 2>&1 & pid=$!; \
    i=0; until ollama list > /dev/null 2>&1; do \
        i=$((i+1)); [ "$i" -lt 60 ] || { cat /tmp/ollama.log; exit 1; }; sleep 1; \
    done; \
    ollama pull "${BASE_MODEL}"; \
    printf 'FROM %s\nPARAMETER num_ctx %s\n' "${BASE_MODEL}" "${NUM_CTX}" > /tmp/Modelfile; \
    ollama pull "${MINI_MODEL}"; \
    printf 'FROM %s\nPARAMETER num_ctx %s\n' "${MINI_MODEL}" "${NUM_CTX}" > /tmp/Modelfile; \
    kill "$pid"; wait "$pid" || true; \
    rm -f /tmp/Modelfile /tmp/ollama.log

HEALTHCHECK --interval=15s --timeout=10s --start-period=30s --retries=5 \
    CMD ollama list > /dev/null || exit 1
