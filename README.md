# Agent veilleur PulseUp

Agent 1 du hackathon AI Agent : il surveille l'actualité sportive et alimente la base d'opportunités de PulseUp, sans intervention humaine.

## Pipeline

```
planification → config en base (thématiques, entités, sources)
  → collecte RSS (robots.txt respecté)
  → nettoyage + détection d'injection de prompt
  → reconnaissance des entités suivies (question tracée si ambiguïté)
  → dédoublonnage + fraîcheur + pré-score (sans LLM)
  → analyse LLM des N meilleurs candidats seulement (avec cache)
  → écriture via l'API + logs (sources, doutes, tokens)
```

## Installation

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Renseigner `.env` :
- `PULSEUP_API_URL` / `PULSEUP_API_TOKEN` : API fournie. Vide = mode simulé sur `data/mock_db.json`.
- `GROQ_API_KEY` : vide = analyse heuristique sans LLM.

## Lancement

```powershell
python main.py --once
python main.py
pytest
```

`--once` fait une seule exécution, sans option l'agent tourne toutes les `RUN_INTERVAL_MINUTES`.

## Ajouter une thématique

Aucune modification de code : ajouter la thématique, ses entités et ses sources en base (ou dans `data/mock_db.json` en mode simulé).

## Sécurité et sobriété

- Le contenu des articles est traité comme une donnée : texte nettoyé, motifs d'injection rejetés, balises `<article>` dans le prompt.
- Une entité ambiguë (« Racing ») crée une question au lieu d'une supposition.
- Les sujets sensibles (décès, blessure grave…) sont signalés.
- Seuls `MAX_ARTICLES_TO_LLM` articles par exécution partent au LLM, résumés tronqués, réponses en cache.
- `data/state.sqlite` garde la trace des articles traités : après un crash, l'agent reprend sans doublon.

## Structure

| Fichier | Rôle |
|---|---|
| `veilleur/api_client.py` | accès à la base via l'API (ou simulation locale) |
| `veilleur/collectors.py` | collecte des sources, contrôle robots.txt |
| `veilleur/security.py` | nettoyage, détection d'injection |
| `veilleur/filters.py` | entités, dédoublonnage, pré-score, sujets sensibles |
| `veilleur/llm.py` | analyse Groq avec cache |
| `veilleur/state.py` | reprise après crash |
| `veilleur/logs.py` | journal JSONL de chaque action |
| `veilleur/agent.py` | orchestration d'une exécution |
