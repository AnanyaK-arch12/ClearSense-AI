
from .nlp_pipeline import extract_reference_candidates, get_nlp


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


LEXICAL_CONTEXT = {
    "bank": {
        0: {
            "deposit", "money", "account", "loan",
            "cash", "withdraw", "teller"
        },
        1: {
            "river", "water", "shore", "stream",
            "lake", "flood", "current"
        }
    },
    "bat": {
        0: {
            "fly", "wing", "cave", "nocturnal", "animal"
        },
        1: {
            "baseball", "cricket", "ball",
            "swing", "pitch", "player"
        }
    },
    "crane": {
        0: {
            "construction", "lift", "building",
            "machine", "load", "worker"
        },
        1: {
            "bird", "wing", "nest",
            "beak", "feather", "wildlife"
        }
    },
    "match": {
        0: {
            "team", "score", "player",
            "game", "opponent", "tournament",
            "draw", "league", "championship"
        },
        1: {
            "flame", "fire", "candle",
            "strike", "burn", "light"
        }
    },
    "light": {
        0: {
            "brightness", "lamp", "sun", "dark",
            "illuminate", "glow", "turn", "switch",
            "bulb", "electricity", "flashlight", "room"
        },
        1: {
            "bag", "box", "weight",
            "carry", "heavy", "luggage"
        }
    }
}


EXPECTED_POS = {
    "bank": {"NOUN"},
    "bat": {"NOUN"},
    "crane": {"NOUN"},
    "match": {"NOUN"},
    "light": {"NOUN", "ADJ"}
}


def detect_lexical_ambiguity(sentence: str) -> dict:
    nlp = get_nlp()
    doc = nlp(sentence)

    detected_words = []
    unresolved_count = 0

    for index, token in enumerate(doc):
        word = token.lemma_.lower()

        if word not in LEXICAL_AMBIGUOUS_WORDS:
            continue

        if token.pos_ not in EXPECTED_POS[word]:
            continue

        nearby_tokens = [
            nearby_token.lemma_.lower()
            for nearby_token in doc[
                max(0, index - 4): min(len(doc), index + 5)
            ]
            if not nearby_token.is_punct
            and nearby_token.i != index
        ]

        if word == "light" and token.pos_ == "ADJ":
            selected_sense = 1
            context_scores = [0, 1]

        else:
            scores = []

            for sense_index in range(2):
                clues = LEXICAL_CONTEXT[word][sense_index]

                score = sum(
                    1
                    for nearby_word in nearby_tokens
                    if nearby_word in clues
                )

                scores.append(score)

            context_scores = scores

            if scores[0] > scores[1]:
                selected_sense = 0
            elif scores[1] > scores[0]:
                selected_sense = 1
            else:
                selected_sense = None

        is_ambiguous = selected_sense is None

        if is_ambiguous:
            unresolved_count += 1

        detected_words.append({
            "word": token.text.lower(),
            "interpretations": LEXICAL_AMBIGUOUS_WORDS[word],
            "is_ambiguous": is_ambiguous,
            "resolved_interpretation": (
                LEXICAL_AMBIGUOUS_WORDS[word][selected_sense]
                if selected_sense is not None else None
            ),
            "context_scores": {
                "interpretation_1": context_scores[0],
                "interpretation_2": context_scores[1]
            }
        })

    return {
        "is_ambiguous": unresolved_count > 0,
        "category": "lexical" if unresolved_count > 0 else None,
        "detected_words": detected_words
    }


def detect_syntactic_ambiguity(sentence: str) -> dict:
    nlp = get_nlp()
    doc = nlp(sentence)

    # Pattern 1: Adjective + infinitive construction.
    # Example: The chicken is ready to eat.

    edible_subjects = {
        "chicken",
        "fish",
        "turkey",
        "duck",
        "rabbit",
        "lamb"
    }

    for token in doc:
        if token.pos_ != "ADJ":
            continue

        if token.lemma_.lower() != "ready":
            continue

        subject = next(
            (
                child for child in token.head.children
                if child.dep_ in ("nsubj", "nsubjpass")
            ),
            None
        )

        infinitive = next(
            (
                child for child in token.children
                if child.pos_ == "VERB"
                and child.dep_ in ("xcomp", "ccomp")
            ),
            None
        )

        if subject is None or infinitive is None:
            continue

        if subject.lemma_.lower() not in edible_subjects:
            continue

        if infinitive.lemma_.lower() != "eat":
            continue

        subject_phrase = doc[
            subject.left_edge.i:subject.right_edge.i + 1
        ].text

        return {
            "is_ambiguous": True,
            "category": "syntactic",
            "interpretations": [
                f"{subject_phrase.capitalize()} is ready to eat something.",
                f"{subject_phrase.capitalize()} is ready to be eaten."
            ]
        }

    # Pattern 2: Instrument or noun-attachment ambiguity.

    instrument_verbs = {
        "hit", "strike", "cut", "open",
        "break", "write", "draw", "attack"
    }

    for token in doc:

        if token.dep_ != "prep" or token.lower_ != "with":
            continue

        prepositional_object = [
            child for child in token.children
            if child.dep_ == "pobj"
        ]

        if not prepositional_object:
            continue

        object_token = prepositional_object[0]

        object_phrase = doc[
            object_token.left_edge.i:
            object_token.right_edge.i + 1
        ].text

        attached_token = token.head

        if (
            attached_token.dep_ in ("dobj", "obj")
            and attached_token.head.pos_ == "VERB"
        ):
            return {
                "is_ambiguous": True,
                "category": "syntactic",
                "interpretations": [
                    f"The speaker used {object_phrase} to perform the action.",
                    f"The {attached_token.text} had {object_phrase}."
                ]
            }

        if (
            attached_token.pos_ == "VERB"
            and attached_token.lemma_.lower() in instrument_verbs
        ):
            direct_objects = [
                child for child in attached_token.children
                if child.dep_ in ("dobj", "obj")
                and child.pos_ in ("NOUN", "PROPN")
            ]

            if not direct_objects:
                continue

            direct_object = direct_objects[0]

            return {
                "is_ambiguous": True,
                "category": "syntactic",
                "interpretations": [
                    f"The speaker used {object_phrase} to perform the action.",
                    f"The {direct_object.text} had {object_phrase}."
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

    doc = get_nlp()(sentence)

    candidate_by_position = {
        candidate["position"]: candidate
        for candidate in candidates
    }

    ambiguous_pronouns = []

    for pronoun in pronouns:
        pronoun_position = pronoun["position"]

        possible_candidates = [
            candidate
            for candidate in candidates
            if candidate["position"] < pronoun_position
        ]

        if not possible_candidates:
            continue

        pronoun_lemma = pronoun.get("lemma", "").lower()

        if pronoun_lemma == "they":

            possible_positions = {
                candidate["position"]
                for candidate in possible_candidates
            }

            coordinated_groups = {}

            for candidate in possible_candidates:
                token = doc[candidate["position"]]

                if token.dep_ != "conj":
                    continue

                head_position = token.head.i

                if head_position not in possible_positions:
                    continue

                coordinated_groups.setdefault(
                    head_position, []
                ).append(candidate)

            group_references = []
            grouped_positions = set()

            for head_position, members in coordinated_groups.items():
                head_candidate = candidate_by_position.get(
                    head_position
                )

                if head_candidate is None:
                    continue

                group_members = [
                    head_candidate["text"]
                ]

                grouped_positions.add(head_position)

                for member in members:
                    group_members.append(member["text"])
                    grouped_positions.add(member["position"])

                group_references.append({
                    "text": " and ".join(group_members),
                    "position": head_position
                })

            plural_candidates = []

            for candidate in possible_candidates:
                position = candidate["position"]

                if position in grouped_positions:
                    continue

                token = doc[position]

                if "Plur" in token.morph.get("Number"):
                    plural_candidates.append(candidate)

            compatible_candidates = (
                group_references + plural_candidates
            )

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
                "position": pronoun_position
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
