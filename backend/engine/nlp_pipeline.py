
import spacy
from functools import lru_cache


@lru_cache(maxsize=1)
def get_nlp():
    """
    Load the English NLP model once and reuse it.
    """
    return spacy.load("en_core_web_sm")


def analyze_text(sentence: str) -> dict:
    """
    Analyse a sentence and return its linguistic structure.
    """
    nlp = get_nlp()
    doc = nlp(sentence)

    tokens = []

    for token in doc:
        if token.is_punct:
            continue

        tokens.append({
            "text": token.text,
            "lemma": token.lemma_,
            "pos": token.pos_,
            "tag": token.tag_,
            "dependency": token.dep_,
            "head": token.head.text
        })

    entities = [
        {
            "text": entity.text,
            "label": entity.label_
        }
        for entity in doc.ents
    ]

    return {
        "sentence": sentence,
        "tokens": tokens,
        "entities": entities
    }


def extract_reference_candidates(sentence: str) -> dict:
    """
    Extract possible noun references and pronouns using spaCy.
    """
    nlp = get_nlp()
    doc = nlp(sentence)

    candidates = []
    pronouns = []

    for chunk in doc.noun_chunks:

        # Exclude noun phrases containing pronouns,
        # such as "their assignments".
        if any(token.pos_ == "PRON" for token in chunk):
            continue

        candidates.append({
            "text": chunk.text,
            "root": chunk.root.text,
            "pos": chunk.root.pos_,
            "dependency": chunk.root.dep_,
            "position": chunk.root.i
        })

    for token in doc:
        if token.pos_ == "PRON":
            pronouns.append({
                "text": token.text,
                "lemma": token.lemma_,
                "dependency": token.dep_,
                "position": token.i,
                "tag": token.tag_
            })

    return {
        "sentence": sentence,
        "candidate_references": candidates,
        "pronouns": pronouns
    }
