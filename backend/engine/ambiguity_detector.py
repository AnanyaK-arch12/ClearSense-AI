
import re

from .nlp_pipeline import extract_reference_candidates


LEXICAL_AMBIGUOUS_WORDS = {
    "bank": [
        "A financial institution",
        "Land beside a river"
    ],
    "bat": [
        "An animal that flies at night",
        "Equipment used in sports"
    ],
    "crane": [
        "A machine used for lifting heavy objects",
        "A large bird"
    ],
    "match": [
        "A competition between opponents",
        "A small stick used to produce a flame"
    ],
    "light": [
        "Brightness that allows us to see",
        "Something that is not heavy"
    ]
}


def detect_lexical_ambiguity(sentence: str) -> dict:
    words = sentence.lower().split()
    detected_words = []

    for word in words:
        cleaned_word = word.strip(".,!?;:\"'()")

        if cleaned_word in LEXICAL_AMBIGUOUS_WORDS:
            detected_words.append({
                "word": cleaned_word,
                "interpretations": LEXICAL_AMBIGUOUS_WORDS[cleaned_word]
            })

    return {
        "is_ambiguous": len(detected_words) > 0,
        "category": "lexical" if detected_words else None,
        "detected_words": detected_words
    }


def detect_syntactic_ambiguity(sentence: str) -> dict:
    normalized_sentence = sentence.lower().strip()

    pattern = r"\bi saw the man with the telescope\b"

    if re.search(pattern, normalized_sentence):
        return {
            "is_ambiguous": True,
            "category": "syntactic",
            "interpretations": [
                "I used a telescope to see the man.",
                "I saw a man who had a telescope."
            ]
        }

    return {
        "is_ambiguous": False,
        "category": None,
        "interpretations": []
    }


def detect_referential_ambiguity(sentence: str) -> dict:
    extracted = extract_reference_candidates(sentence)

    candidates = extracted["candidate_references"]
    pronouns = extracted["pronouns"]

    ambiguous_pronouns = []

    for pronoun in pronouns:

        # Only consider candidate noun phrases before the pronoun.
        possible_candidates = [
            candidate
            for candidate in candidates
            if candidate["position"] < pronoun["position"]
        ]

        # Exclude candidates with a clearly incompatible
        # grammatical number when spaCy provides evidence.
        pronoun_tag = pronoun.get("tag", "")

        if pronoun_tag in ("PRP", "PRP$"):
            compatible_candidates = [
                candidate
                for candidate in possible_candidates
                if candidate["root"] != "they"
            ]
        else:
            compatible_candidates = possible_candidates

        possible_references = [
            candidate["text"]
            for candidate in compatible_candidates
        ]

        if len(possible_references) >= 2:
            ambiguous_pronouns.append({
                "reference": pronoun["text"],
                "possible_references": possible_references,
                "dependency": pronoun["dependency"],
                "position": pronoun["position"]
            })

    return {
        "is_ambiguous": len(ambiguous_pronouns) > 0,
        "category": (
            "referential" if ambiguous_pronouns else None
        ),
        "ambiguous_references": ambiguous_pronouns,
        "ambiguous_reference": (
            ambiguous_pronouns[0]["reference"]
            if ambiguous_pronouns else None
        ),
        "possible_references": (
            ambiguous_pronouns[0]["possible_references"]
            if ambiguous_pronouns else []
        )
    }
