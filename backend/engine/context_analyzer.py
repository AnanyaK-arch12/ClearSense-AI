
def analyze_referential_context(
    sentence: str,
    context: list[str],
    possible_references: list[str]
) -> dict:
    """
    Analyse contextual evidence for possible pronoun references.
    """

    if not possible_references:
        return {
            "status": "not_applicable",
            "resolved_reference": None,
            "confidence": 0.0,
            "evidence": [],
            "reason": "No competing references were provided."
        }

    if not context:
        return {
            "status": "unresolved",
            "resolved_reference": None,
            "confidence": 0.0,
            "evidence": [],
            "reason": "No additional context was provided."
        }

    combined_context = " ".join(context).lower()

    evidence_patterns = [
        "only {person} applied",
        "only {person} was interviewed",
        "only {person} was selected",
        "{person} was the candidate",
        "{person} received the offer",
        "{person} got the position",
        "{person} was promoted",
        "{person} completed the task",
        "{person} was responsible"
    ]

    scores = {
        person: 0
        for person in possible_references
    }

    evidence_found = []

    for person in possible_references:
        normalized_person = person.lower()

        for pattern in evidence_patterns:
            evidence_text = pattern.format(
                person=normalized_person
            )

            if evidence_text in combined_context:
                scores[person] += 1

                evidence_found.append({
                    "reference": person,
                    "evidence": evidence_text,
                    "type": "supporting"
                })

    ranked_references = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    highest_score = ranked_references[0][1]

    second_score = (
        ranked_references[1][1]
        if len(ranked_references) > 1
        else 0
    )

    # Resolve only when one candidate has unique evidence.
    if highest_score > second_score and highest_score > 0:

        resolved_person = ranked_references[0][0]

        # This is a heuristic score, not calibrated probability.
        confidence = min(
            0.95,
            0.60 + 0.10 * (highest_score - second_score)
        )

        return {
            "status": "resolved",
            "resolved_reference": resolved_person,
            "confidence": round(confidence, 2),
            "evidence": evidence_found,
            "reason": (
                f"Contextual evidence supports {resolved_person} "
                "more strongly than the other candidates."
            )
        }

    return {
        "status": "unresolved",
        "resolved_reference": None,
        "confidence": 0.0,
        "evidence": evidence_found,
        "reason": (
            "The available context does not provide enough "
            "distinct evidence to select one reference."
        )
    }
