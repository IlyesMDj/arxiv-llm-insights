# arXiv LLM Insights

[![CI](https://github.com/IlyesMDj/arxiv-llm-insights/actions/workflows/ci.yml/badge.svg)](https://github.com/IlyesMDj/arxiv-llm-insights/actions/workflows/ci.yml)

Recherche d'articles scientifiques sur **arXiv**. Un **LLM** (Llama 3.3 via Groq par défaut)
analyse chaque article et en extrait les **mots-clés**, une **synthèse**, le **problème**
traité, la **solution** proposée et le **thème**. Les résultats s'affichent dans un **tableau de
bord Streamlit** (filtres, statistiques, nuage de mots) et s'exportent en Excel ou CSV.

> Projet de **Management des Systèmes d'Information (MSI)** réalisé **en collaboration avec
> Thales**, en 2e année de BUT Informatique (passerelle), parcours Technologies de l'Information,
> à l'**Université Sorbonne Paris Nord**.
> Ce dépôt fusionne les trois versions du projet (`Web-Scraping-Articles-6G`, `ScrapingMSI`,
> `SAE PYTHON`), réécrites en **Clean Architecture** selon les principes **SOLID**.

## Fonctionnalités

- Recherche arXiv par mots-clés (tous obligatoires), avec année et ordre de tri
  (pertinence, plus récents, dernière mise à jour).
- Analyse LLM de chaque article, en parallèle, avec reprise automatique sur limite de débit (429).
- Tableau de bord : indicateurs, tableau interactif avec liens arXiv/PDF/DOI, fiche d'analyse
  par article, articles par année, mots-clés les plus fréquents, nuage de mots.
- Filtres par année et par texte (titre, auteur, mot-clé).
- Export Excel (`.xlsx`) et CSV (compatible Excel).
- Interface en ligne de commande pour les traitements par lot.
- Fonctionne **sans clé API** : la recherche marche, seule l'analyse LLM est désactivée.
- Tout fournisseur compatible « OpenAI Chat Completions » : Groq, OpenAI, Mistral, Ollama (local)…

## Installation

Python 3.10 ou plus récent.

```bash
git clone https://github.com/IlyesMDj/arxiv-llm-insights.git
cd arxiv-llm-insights
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS : source .venv/bin/activate)
pip install -e ".[dev]"
```

### Configuration

Copiez `.env.example` en `.env`, puis renseignez votre clé
([clé Groq gratuite](https://console.groq.com/keys)) :

```env
GROQ_API_KEY=gsk_...
```

Le fichier `.env` est ignoré par git : **aucune clé ne doit être écrite dans le code**.

| Variable | Défaut | Rôle |
|---|---|---|
| `GROQ_API_KEY` / `LLM_API_KEY` | – | Clé API (`LLM_API_KEY` est prioritaire) |
| `LLM_BASE_URL` | `https://api.groq.com/openai/v1` | API compatible OpenAI |
| `LLM_MODEL` | `llama-3.3-70b-versatile` | Modèle utilisé |
| `LLM_JSON_MODE` | `true` | Réponse JSON forcée (`false` si le fournisseur ne la gère pas) |
| `LLM_MAX_WORKERS` | `4` | Analyses LLM en parallèle |
| `HTTP_TIMEOUT_SECONDS` | `30` | Délai maximal d'une requête HTTP |

Exemple avec un modèle local [Ollama](https://ollama.com), sans clé payante :

```env
LLM_API_KEY=ollama
LLM_BASE_URL=http://localhost:11434/v1
LLM_MODEL=llama3.2
```

## Utilisation

### Tableau de bord

```bash
streamlit run app.py
```

### Ligne de commande

```bash
arxiv-insights "6g satellite" -n 10 -y 2024 -s submittedDate -o articles.xlsx
arxiv-insights "6g" --no-llm -o articles.csv        # sans analyse LLM
python -m arxiv_insights --help
```

## Architecture

```
src/arxiv_insights/
├── domain/              Entités et règles métier, sans aucune dépendance technique
│   ├── article.py         Article, ArticleInsights (immuables)
│   ├── search.py          SearchCriteria (validation), SortCriterion
│   ├── ports.py           ArticleSource, InsightExtractor (interfaces)
│   └── errors.py          Erreurs métier
├── application/         Cas d'utilisation, indépendants de l'UI et des API
│   ├── search_articles.py SearchArticles : recherche + analyse parallèle + rapport
│   ├── filters.py         ArticleFilter
│   ├── statistics.py      Articles par année, mots-clés fréquents
│   ├── table.py           Vue tabulaire commune (affichage et exports)
│   └── ports.py           ArticleExporter
├── infrastructure/      Adaptateurs vers l'extérieur
│   ├── http.py            HttpClient, RequestsHttpClient, RetryingHttpClient (décorateur)
│   ├── arxiv/             Requête arXiv, parseur Atom sécurisé (defusedxml)
│   ├── llm/               Prompt, extracteur Chat Completions, parseur de réponse
│   └── export/            Exports Excel et CSV
├── presentation/        Interfaces utilisateur
│   ├── streamlit_app.py   Tableau de bord
│   ├── cli.py             Ligne de commande
│   └── charts.py          Nuage de mots
├── config.py            Settings lus dans l'environnement / .env
└── bootstrap.py         Composition root : seul endroit qui assemble les implémentations
```

**Règle de dépendance** : `presentation → application → domain ← infrastructure`.
Le domaine ne dépend de rien. L'infrastructure implémente les ports du domaine. Seul
`bootstrap.py` connaît les classes concrètes.

### Principes SOLID

| Principe | Application dans le projet |
|---|---|
| **S** : responsabilité unique | Requête arXiv, parsing Atom, prompt, parsing de la réponse LLM, nouvelles tentatives HTTP et exports sont des classes ou modules distincts. |
| **O** : ouvert/fermé | Nouveau format d'export = nouvelle classe `ArticleExporter`. Nouveau fournisseur LLM = configuration. Nouvelle politique HTTP = nouveau décorateur de `HttpClient`. |
| **L** : substitution de Liskov | Toute implémentation de `ArticleSource` / `InsightExtractor` (réelle ou factice) est interchangeable : les tests remplacent arXiv et le LLM par des doublures. |
| **I** : ségrégation des interfaces | Ports minimaux d'une seule méthode : `search`, `extract`, `export`, `send`. |
| **D** : inversion des dépendances | `SearchArticles` dépend des ports, pas d'arXiv ni de Groq. Les adaptateurs dépendent de `HttpClient`, pas de `requests`. |

## Ce que la fusion a corrigé ou repris

| Origine | Repris | Corrigé |
|---|---|---|
| `Web-Scraping-Articles-6G` | Tableau de bord Streamlit (filtres, export, graphiques, nuage de mots), tests | Chaque interaction relançait la recherche arXiv **et** les appels LLM. L'extraction n'a plus lieu que sur validation, avec résultat en session. |
| `ScrapingMSI` | Parsing XML en mémoire, références PDF + DOI, colonnes du tableau attendu | Un appel LLM par champ (5 par article) remplacé par un seul appel structuré. |
| `SAE PYTHON` | Journalisation, délais d'attente, reprise sur 429, traitement parallèle, saisie du mot-clé et de l'année dans l'UI | Le filtre d'année s'appliquait après coup sur N résultats : il passe côté serveur (`submittedDate`). Les threads partageaient une liste non protégée et perdaient l'ordre : remplacés par un `ThreadPoolExecutor` qui préserve l'ordre. |
| Les trois | – | **Clés API en clair dans le code** : supprimées, lues dans `.env`. Analyse de la réponse LLM par numéro de ligne (fragile) : JSON imposé et parseur tolérant. Fichier `articles.xml` écrit dans le dossier courant : supprimé. Mots-clés multiples mal encodés dans l'URL : corrigé. Parsing XML sécurisé. |

## Qualité

```bash
pytest              # 124 tests, sans aucun accès réseau (doublures de test)
ruff check .        # lint
ruff format --check .
mypy                # typage strict
```

La CI GitHub Actions exécute ces vérifications sur Python 3.10 à 3.13.

## Contexte et équipe

- Projet réalisé **en collaboration avec Thales**.
- Formation : BUT Informatique en passerelle (2e année), parcours Technologies de l'Information,
  **Université Sorbonne Paris Nord**.
- Équipe 3 : Joel, Ilyes, Razi, Vincent.

Thank you to arXiv for use of its open access interoperability.
