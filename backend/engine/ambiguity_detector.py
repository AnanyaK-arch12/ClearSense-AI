
import re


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


# First rule-based syntactic ambiguity example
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
    normalized_sentence = sentence.lower().strip()

    pattern = r"\bravi told arjun that he was selected\b"

    if re.search(pattern, normalized_sentence):
        return {
            "is_ambiguous": True,
            "category": "referential",
            "ambiguous_reference": "he",
            "possible_references": [
                "Ravi",
                "Arjun"
            ]
        }

    return {
        "is_ambiguous": False,
        "category": None,
        "ambiguous_reference": None,
        "possible_references": []
    }
