
def resolve_referential_ambiguity(
    ambiguity: dict,
    selected_reference: str
) -> dict:

    candidates = ambiguity.get("possible_references", [])
    reference = ambiguity.get("ambiguous_reference")

    # Validate the user's selection
    matched_reference = next(
        (
            candidate for candidate in candidates
            if candidate.lower() == selected_reference.strip().lower()
        ),
        None
    )

    if matched_reference is None:
        return {
            "status": "invalid_selection",
            "resolved_reference": None,
            "reason": "The selected person is not one of the available options."
        }

    return {
        "status": "resolved",
        "ambiguous_reference": reference,
        "resolved_reference": matched_reference,
        "interpretation": (
            f"The word '{reference}' refers to {matched_reference}."
        ),
        "resolution_method": "user_clarification"
    }
