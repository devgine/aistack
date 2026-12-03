# aistack

Agent IA auto-hébergé : [Ollama](https://ollama.com) avec Ministral 3 3B intégré à l'image,
[Hermes Agent](https://hermes-agent.nousresearch.com) et Telegram.

```
Telegram  <-->  hermes-agent  -->  ollama (ministral-hermes)
```

## Prérequis

- Docker et le plugin Compose
- CPU avec AVX2 (VM KVM : type de CPU `host`)
- Environ 8 Go de RAM libre et 20 Go de disque (estimation)

## Image

Le workflow `.github/workflows/docker-publish.yml` construit, teste et pousse
`ghcr.io/devgine/aistack/ollama-ministral` (push sur `main`, tag `v*` ou lancement manuel).

Après la première publication, l'image est privée. Pour la rendre publique : page du package,
**Package settings > Change visibility > Public** (irréversible).

## Telegram

1. Dans Telegram, écrire à `@BotFather`, envoyer `/newbot` et copier le token.
2. Récupérer son identifiant numérique auprès de `@userinfobot`.
3. Renseigner le fichier `.env` :

```bash
cp .env.example .env
chmod 600 .env
nano .env
```

## Démarrage

```bash
docker compose pull          # ou : docker compose build ollama
docker compose up -d
docker compose logs -f hermes-agent
```

Écrire ensuite au bot sur Telegram.

## Vérifications

```bash
docker compose exec ollama ollama run ministral-hermes "Bonjour"
docker compose exec ollama ollama ps
```

## Changer de modèle

```bash
docker compose build --build-arg BASE_MODEL=ministral-3:8b ollama
docker compose up -d
```

## Limites

- Sur CPU, la première réponse de l'agent peut prendre plusieurs minutes : son prompt système est long.
- Un modèle 3B reste fragile pour l'usage d'outils.
- Hermes peut exécuter des commandes dans son conteneur : ne mettre dans
  `TELEGRAM_ALLOWED_USERS` que des personnes de confiance.
