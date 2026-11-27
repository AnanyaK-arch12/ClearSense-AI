
import re


def analyze_referential_context(
    sentence: str,
    context: list[str],
    possible_references: list[str]
) -> dict:
    """
    Analyse contextual evidence for possible pronoun references.

    Resolves only when exactly one candidate has supporting evidence.
    """

    if not possible_references:
        return {
            "status": "not_applicable",
            "resolved_reference": None,
            "confidence": 0.0,
            "evidence": [],
            "conflicting_references": [],
            "reason": "No competing references were provided."
        }

    if not context:
        return {
            "status": "unresolved",
            "resolved_reference": None,
            "confidence": 0.0,
            "evidence": [],
            "conflicting_references": [],
            "reason": "No additional context was provided."
        }

    combined_context = re.sub(
        r"\s+",
        " ",
        " ".join(context).lower()
    )

    exclusive_patterns = [
        "only {person} applied",
        "{person} alone applied",
        "nobody except {person} applied",
        "no one except {person} applied",
        "{person} was the sole applicant",
        "{person} was the only applicant",
        "only {person} submitted an application",
        "{person} alone submitted an application",
        "nobody except {person} submitted an application",
        "no one except {person} submitted an application",
        "{person} was the only person who applied",
        "{person} was the only one who applied"
    ]

    supporting_patterns = [
        "{person} was the candidate",
        "{person} received the offer",
        "{person} got the position",
        "{person} was promoted",
        "{person} completed the task",
        "{person} was responsible",
        "only {person} was interviewed",
        "only {person} was selected",
        "the offer was given to {person}",
        "the position was offered to {person}",

        # Selection-related contextual evidence
        "{person} received the selection email",
        "{person} got the selection email",
        "the selection email was sent to {person}",
        "{person} was sent the selection email",
        "{person} was notified of the selection",
        "{person} was informed about the selection",
        "{person} received the selection notification"
    ]

    evidence_found = []
    supported_references = []

    for person in possible_references:
        normalized_person = person.lower()
        person_has_evidence = False

        pattern_groups = [
            ("exclusive", exclusive_patterns),
            ("supporting", supporting_patterns)
        ]

        for evidence_type, patterns in pattern_groups:
            for pattern in patterns:
                evidence_text = pattern.format(
                    person=normalized_person
                )

                evidence_pattern = (
                    r"(?<!\w)"
                    + re.escape(evidence_text)
                    + r"(?!\w)"
                )

                if re.search(evidence_pattern, combined_context):
                    person_has_evidence = True

                    evidence_found.append({
                        "reference": person,
                        "evidence": evidence_text,
                        "type": evidence_type
                    })

        if person_has_evidence:
            supported_references.append(person)

    if len(supported_references) > 1:
        return {
            "status": "unresolved",
            "resolved_reference": None,
            "confidence": 0.0,
            "evidence": evidence_found,
            "conflicting_references": supported_references,
            "reason": (
                "Contextual evidence supports multiple candidates. "
                "User clarification is required."
            )
        }

    if len(supported_references) == 1:
        resolved_person = supported_references[0]

        return {
            "status": "resolved",
            "resolved_reference": resolved_person,
            "confidence": 0.70,
            "evidence": evidence_found,
            "conflicting_references": [],
            "reason": (
                f"Contextual evidence supports {resolved_person}. "
                "No competing candidate has matching evidence."
            )
        }

    return {
        "status": "unresolved",
        "resolved_reference": None,
        "confidence": 0.0,
        "evidence": [],
        "conflicting_references": [],
        "reason": (
            "The available context does not provide enough "
            "distinct evidence to select one reference."
        )
    }
