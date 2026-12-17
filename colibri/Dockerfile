# syntax=docker/dockerfile:1

FROM python:3.12-slim AS weights
ARG HF_REPO=Kreuzzelg/qwen36-35b-a3b-colibri-i4-gs64
ARG HF_REVISION=main
RUN pip install --no-cache-dir huggingface_hub
# Téléchargement puis répartition en lots de ~5 Go (GHCR limite chaque couche à 10 Go)
RUN <<'SH'
set -eu
hf download "$HF_REPO" --revision "$HF_REVISION" --local-dir /dl
rm -rf /dl/.cache
test -f /dl/config.json
mkdir -p /parts/1 /parts/2 /parts/3 /parts/4 /parts/5 /parts/6 /parts/7 /parts/8
max=5000000000; part=1; used=0
for f in /dl/*; do
  s=$(du -sb "$f" | cut -f1)
  if [ "$used" -gt 0 ] && [ $((used + s)) -gt "$max" ]; then
    part=$((part + 1)); used=0
  fi
  [ "$part" -le 8 ] || { echo "Modele trop gros : ajouter des lots"; exit 1; }
  mv "$f" "/parts/$part/"
  used=$((used + s))
done
du -sh /parts/*
SH

FROM chartavellas/colibri:latest
COPY --link --from=weights /parts/1/ /model/
COPY --link --from=weights /parts/2/ /model/
COPY --link --from=weights /parts/3/ /model/
COPY --link --from=weights /parts/4/ /model/
COPY --link --from=weights /parts/5/ /model/
COPY --link --from=weights /parts/6/ /model/
COPY --link --from=weights /parts/7/ /model/
COPY --link --from=weights /parts/8/ /model/

ENV COLI_CTX=8192 \
    COLI_NGEN=1024
EXPOSE 8080
ENTRYPOINT ["/bin/bash", "-lc", "exec ./coli web --model /model --host 0.0.0.0 --port 8080 --allowed-host '*' --auto-tier --ctx \"$COLI_CTX\" --ngen \"$COLI_NGEN\" --no-browser"]
CMD []
