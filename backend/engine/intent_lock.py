
def generate_clarification(ambiguity: dict) -> dict:

    category = ambiguity.get("category")

    if category == "referential":
        reference = ambiguity.get("ambiguous_reference")
        candidates = ambiguity.get("possible_references", [])

        if len(candidates) >= 2:
            options = candidates

            return {
                "requires_clarification": True,
                "question": (
                    f"Who does '{reference}' refer to?"
                ),
                "options": options,
                "ambiguity_category": category
            }

    return {
        "requires_clarification": False,
        "question": None,
        "options": [],
        "ambiguity_category": category
    }
