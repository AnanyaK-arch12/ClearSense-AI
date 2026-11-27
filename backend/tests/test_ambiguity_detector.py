
from backend.engine.ambiguity_detector import (
    detect_lexical_ambiguity,
    detect_syntactic_ambiguity,
    detect_referential_ambiguity,
)


# -----------------------------
# Lexical ambiguity tests
# -----------------------------

def test_financial_bank_is_resolved():
    result = detect_lexical_ambiguity(
        "I deposited money in the bank."
    )

    assert result["is_ambiguous"] is False
    assert result["detected_words"][0]["resolved_interpretation"] == (
        "A financial institution"
    )


def test_river_bank_is_resolved():
    result = detect_lexical_ambiguity(
        "We sat beside the river bank."
    )

    assert result["is_ambiguous"] is False
    assert result["detected_words"][0]["resolved_interpretation"] == (
        "Land beside a river"
    )


def test_bank_without_context_is_ambiguous():
    result = detect_lexical_ambiguity("I saw a bank.")

    assert result["is_ambiguous"] is True
    assert result["category"] == "lexical"
    assert result["detected_words"][0]["resolved_interpretation"] is None


def test_light_as_low_weight_is_resolved():
    result = detect_lexical_ambiguity("This bag is light.")

    assert result["is_ambiguous"] is False
    assert result["detected_words"][0]["resolved_interpretation"] == (
        "Something that is not heavy"
    )


# -----------------------------
# Syntactic ambiguity tests
# -----------------------------

def test_known_syntactic_ambiguity_is_detected():
    result = detect_syntactic_ambiguity(
        "I saw the man with the telescope."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "syntactic"
    assert len(result["interpretations"]) == 2


def test_unmatched_sentence_has_no_syntactic_ambiguity():
    result = detect_syntactic_ambiguity(
        "The students completed their assignments."
    )

    assert result["is_ambiguous"] is False


def test_instrument_with_phrase_is_detected():
    result = detect_syntactic_ambiguity(
        "She hit the thief with a stick."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "syntactic"
    assert len(result["interpretations"]) == 2


def test_book_with_cover_is_not_ambiguous():
    result = detect_syntactic_ambiguity(
        "I bought a book with a blue cover."
    )

    assert result["is_ambiguous"] is False


def test_subject_with_phrase_is_not_ambiguous():
    result = detect_syntactic_ambiguity(
        "The girl with the red bag smiled."
    )

    assert result["is_ambiguous"] is False


def test_companionship_with_phrase_is_not_ambiguous():
    result = detect_syntactic_ambiguity(
        "He ate dinner with his family."
    )

    assert result["is_ambiguous"] is False


def test_chicken_ready_to_eat_is_ambiguous():
    result = detect_syntactic_ambiguity(
        "The chicken is ready to eat."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "syntactic"
    assert len(result["interpretations"]) == 2


def test_fish_ready_to_eat_is_ambiguous():
    result = detect_syntactic_ambiguity(
        "The fish is ready to eat."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "syntactic"
    assert len(result["interpretations"]) == 2


def test_lamb_ready_to_eat_is_ambiguous():
    result = detect_syntactic_ambiguity(
        "The lamb is ready to eat."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "syntactic"
    assert len(result["interpretations"]) == 2


def test_student_ready_to_take_exam_is_not_ambiguous():
    result = detect_syntactic_ambiguity(
        "The student is ready to take the exam."
    )

    assert result["is_ambiguous"] is False


# -----------------------------
# Referential ambiguity tests
# -----------------------------

def test_competing_pronoun_references_are_detected():
    result = detect_referential_ambiguity(
        "Ravi told Arjun that he was selected."
    )

    assert result["is_ambiguous"] is True
    assert result["category"] == "referential"
    assert result["ambiguous_reference"] == "he"
    assert result["possible_references"] == ["Ravi", "Arjun"]


def test_single_candidate_does_not_trigger_ambiguity():
    result = detect_referential_ambiguity(
        "Ravi said that he was selected."
    )

    assert result["is_ambiguous"] is False


def test_singular_pronoun_with_two_candidates_is_ambiguous():
    result = detect_referential_ambiguity(
        "Ravi told Arjun that he was selected."
    )

    assert result["is_ambiguous"] is True
    assert result["possible_references"] == ["Ravi", "Arjun"]


def test_explicit_name_does_not_trigger_pronoun_ambiguity():
    result = detect_referential_ambiguity(
        "Ravi told Arjun that Arjun was selected."
    )

    assert result["is_ambiguous"] is False


def test_possessive_pronoun_with_single_candidate_is_not_ambiguous():
    result = detect_referential_ambiguity(
        "The students completed their assignments."
    )

    assert result["is_ambiguous"] is False


def test_coordinated_group_is_recognized_as_single_reference():
    result = detect_referential_ambiguity(
        "Ravi and Arjun said they were selected."
    )

    assert result["is_ambiguous"] is False
