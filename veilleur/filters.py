import hashlib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from veilleur.collectors import Article

OPPORTUNITY_KEYWORDS = {
    "evenement": ["derby", "finale", "classico", "tirage", "journée", "match", "choc", "ballon d'or", "mercato", "final", "draw"],
    "anniversaire": ["anniversaire", "centenaire", "ans après", "ans jour pour jour", "years ago", "anniversary"],
    "actu_chaude": ["transfert", "record", "signe", "officiel", "retour", "exploit", "historique", "transfer", "signs"],
    "histoire_humaine": ["solidaire", "association", "parcours", "inspirant", "engagement", "charity"],
    "tendance": ["viral", "buzz", "hashtag", "mème", "meme", "trend"],
}
SENSITIVE_KEYWORDS = [
    "décès", "décédé", "mort", "meurt", "deuil", "blessure grave", "rupture des ligaments", "accident",
    "agression", "racisme", "raciste", "violence", "drame", "tragédie", "hospitalisé", "dies", "death", "racism",
]


@dataclass
class EntityMatch:
    entities: list[dict] = field(default_factory=list)
    ambiguous: list[str] = field(default_factory=list)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]", " ", text).split())


def fingerprint(article: Article) -> str:
    return hashlib.sha256(normalize(article.title).encode()).hexdigest()[:32]


def is_fresh(article: Article, max_age_hours: int) -> bool:
    if article.published_at is None:
        return True
    return datetime.now(timezone.utc) - article.published_at <= timedelta(hours=max_age_hours)


def _contains(text: str, term: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None


def match_entities(text: str, entities: list[dict]) -> EntityMatch:
    by_alias: dict[str, list[dict]] = {}
    for entity in entities:
        for alias in entity["aliases"]:
            by_alias.setdefault(alias, []).append(entity)

    found = {alias: owners for alias, owners in by_alias.items() if _contains(text, alias)}
    certain = {e["id"]: e for owners in found.values() if len(owners) == 1 for e in owners}
    result = EntityMatch(entities=list(certain.values()))

    for alias, owners in found.items():
        if len(owners) == 1:
            continue
        resolved = [e for e in owners if e["id"] in certain or any(_contains(text, c) for c in e["context"])]
        if len(resolved) == 1:
            certain.setdefault(resolved[0]["id"], resolved[0])
        else:
            result.ambiguous.append(alias)

    result.entities = list(certain.values())
    return result


def guess_type(text: str) -> str | None:
    lowered = text.lower()
    scores = {kind: sum(word in lowered for word in words) for kind, words in OPPORTUNITY_KEYWORDS.items()}
    best = max(scores, key=scores.get)
    return best if scores[best] else None


def sensitive_terms(text: str) -> list[str]:
    lowered = text.lower()
    return [word for word in SENSITIVE_KEYWORDS if word in lowered]


def prescore(article: Article, match: EntityMatch) -> int:
    text = f"{article.title} {article.summary}"
    score = 20 * len(match.entities) + (25 if guess_type(text) else 0) + (10 if article.source_trusted else 0)
    return min(score, 100)
