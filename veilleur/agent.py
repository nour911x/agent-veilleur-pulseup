from veilleur.api_client import PulseUpAPI, get_api
from veilleur.collectors import Article, collect
from veilleur.config import MAX_ARTICLE_AGE_HOURS, MAX_ARTICLES_TO_LLM
from veilleur.filters import EntityMatch, fingerprint, is_fresh, match_entities, prescore, sensitive_terms
from veilleur.llm import Analyzer
from veilleur.logs import RunLogger
from veilleur.security import clean, find_injection
from veilleur.state import State


def gather(api: PulseUpAPI, log: RunLogger) -> tuple[list[Article], dict[str, list[dict]]]:
    articles, entities = [], {}
    for theme in api.active_themes():
        name = theme["name"]
        entities[name] = api.entities(name)
        for source in api.sources(name):
            try:
                found = collect(source)
                articles.extend(found)
                log.log("collecte", f"{len(found)} articles", sources=[source["url"]])
            except Exception as error:
                log.log("collecte_echec", str(error), sources=[source["url"]])
    return articles, entities


def shortlist(articles: list[Article], entities: dict[str, list[dict]], api: PulseUpAPI, state: State, log: RunLogger):
    candidates, batch = [], set()
    for article in articles:
        article.title, article.summary = clean(article.title, 200), clean(article.summary)
        key = fingerprint(article)
        if key in batch or state.status(key) or not is_fresh(article, MAX_ARTICLE_AGE_HOURS):
            continue
        batch.add(key)

        injection = find_injection(f"{article.title} {article.summary}")
        if injection:
            state.mark(key, "rejected", article.url)
            log.log("rejet_injection", f"instruction cachée détectée : « {injection} »", sources=[article.url])
            continue

        match = match_entities(f"{article.title} {article.summary}", entities.get(article.theme, []))
        if match.ambiguous and not match.entities:
            question = f"L'article « {article.title} » cite « {', '.join(match.ambiguous)} » : de quelle entité suivie s'agit-il ?"
            api.create_question({"fingerprint": key, "question": question, "source_url": article.url})
            state.mark(key, "question", article.url)
            log.log("question", "entité ambiguë, demande de confirmation", sources=[article.url], unclear=question)
            continue
        if not match.entities:
            continue

        if api.opportunity_exists(key):
            state.mark(key, "done", article.url)
            continue
        candidates.append((prescore(article, match), key, article, match))

    candidates.sort(key=lambda c: c[0], reverse=True)
    skipped = len(candidates) - MAX_ARTICLES_TO_LLM
    if skipped > 0:
        log.log("filtrage", f"{skipped} candidats écartés avant le LLM (score de pré-filtrage trop bas)")
    return candidates[:MAX_ARTICLES_TO_LLM]


def build_opportunity(key: str, article: Article, match: EntityMatch, analysis: dict) -> dict:
    terms = sensitive_terms(f"{article.title} {article.summary}")
    return {
        "fingerprint": key,
        "theme": article.theme,
        "type": analysis["type"],
        "title": article.title,
        "summary": article.summary,
        "angle": analysis.get("angle"),
        "entities": [e["name"] for e in match.entities],
        "score": analysis["score"],
        "score_reason": analysis.get("score_reason"),
        "sensitive": bool(analysis.get("sensitive")) or bool(terms),
        "sensitive_reason": analysis.get("sensitive_reason") or (", ".join(terms) if terms else None),
        "facts": analysis.get("facts", []),
        "source_name": article.source_name,
        "source_url": article.url,
        "source_trusted": article.source_trusted,
        "published_at": article.published_at.isoformat() if article.published_at else None,
    }


def run_once() -> None:
    api, state, log, analyzer = get_api(), State(), RunLogger(), Analyzer()
    log.log("demarrage", "exécution planifiée")

    articles, entities = gather(api, log)
    for _, key, article, match in shortlist(articles, entities, api, state, log):
        names = [e["name"] for e in match.entities]
        analysis, tokens, cached = analyzer.analyze(key, article.title, article.summary, names)

        if analysis.get("unclear"):
            api.create_question({"fingerprint": key, "question": analysis["unclear"], "source_url": article.url})
            state.mark(key, "question", article.url)
            log.log("question", "information floue signalée par le LLM", sources=[article.url], unclear=analysis["unclear"], tokens=tokens)
            continue

        opportunity = build_opportunity(key, article, match, analysis)
        api.create_opportunity(opportunity)
        state.mark(key, "done", article.url)
        log.log(
            "opportunite",
            f"{opportunity['type']} score {opportunity['score']} : {opportunity['score_reason']}",
            sources=[article.url],
            tokens=tokens,
            cached=cached,
            sensitive=opportunity["sensitive"],
        )

    log.log("fin", f"total tokens consommés : {log.tokens}")
