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

## Bot simple (alternative légère à Hermes)

Relaie les messages privés Telegram à Ollama, avec un prompt court et la réponse affichée au fil
de la génération. Aucun outil d'agent. L'historique (10 messages) est perdu au redémarrage.

1. Créer un second bot avec `@BotFather` et renseigner `SIMPLE_BOT_TOKEN` dans `.env`.
2. Lancer :

```bash
docker compose stop hermes-agent
docker compose --profile bot up -d --build ollama telegram-bot
docker compose --profile bot logs -f telegram-bot
```

Commande `/reset` : nouvelle conversation.

Le bot et Hermes utilisent des tailles de contexte différentes : les faire tourner en alternance
oblige Ollama à recharger le modèle. Comparer les deux avec un seul actif à la fois.

## Interface web (Open WebUI)

```bash
docker compose --profile web up -d ollama open-webui
docker compose --profile web logs -f open-webui
```

Ouvrir `http://localhost:3000` sur la VM, ou depuis un autre poste après avoir ouvert un tunnel :

```bash
ssh -L 3000:localhost:3000 utilisateur@IP_DE_LA_VM
```

Le premier compte créé est l'administrateur. Choisir le modèle `ministral-hermes`.
Sur CPU, désactiver la génération automatique des titres, tags et questions de suivi.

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
