import json

from veilleur.collectors import Article
from veilleur.config import MOCK_DB
from veilleur.filters import fingerprint, match_entities, sensitive_terms

ENTITIES = json.loads(MOCK_DB.read_text(encoding="utf-8"))["entities"]


def names(match):
    return sorted(e["name"] for e in match.entities)


def article(title):
    return Article(title, "", "", "", True, "football", None)


def test_racing_alone_is_ambiguous():
    match = match_entities("Victoire du Racing ce week-end", ENTITIES)
    assert match.ambiguous == ["Racing"]
    assert match.entities == []


def test_racing_resolved_by_context():
    match = match_entities("Le Racing s'impose à la Meinau", ENTITIES)
    assert names(match) == ["RC Strasbourg Alsace"]
    assert match.ambiguous == []


def test_acronym_is_case_sensitive():
    assert match_entities("om nom nom", ENTITIES).entities == []
    assert names(match_entities("L'OM gagne le derby", ENTITIES)) == ["Olympique de Marseille"]


def test_fingerprint_ignores_case_and_accents():
    assert fingerprint(article("Le PSG gagne à Lens !")) == fingerprint(article("le psg gagne a lens"))


def test_sensitive_terms():
    assert sensitive_terms("Décès d'un ancien joueur") == ["décès"]
