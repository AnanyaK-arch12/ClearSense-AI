
def analyze_referential_context(
    sentence: str,
    context: list[str],
    possible_references: list[str]
) -> dict:

    combined_context = " ".join(context).lower()
    normalized_sentence = sentence.lower()

    if not possible_references:
        return {
            "status": "not_applicable",
            "resolved_reference": None,
            "reason": "No competing references were provided."
        }

    # Example context evidence:
    # "Only Arjun applied for the position."
    for person in possible_references:
        other_people = [
            name for name in possible_references
            if name.lower() != person.lower()
        ]

        for other in other_people:
            evidence = (
                f"only {person.lower()} applied",
                f"only {person.lower()} was interviewed",
                f"{other.lower()} was the interviewer",
                f"{other.lower()} conducted the interview"
            )

            if any(item in combined_context for item in evidence):
                return {
                    "status": "resolved",
                    "resolved_reference": person,
                    "reason": (
                        f"The conversation provides evidence "
                        f"supporting {person} as the reference."
                    )
                }

    return {
        "status": "unresolved",
        "resolved_reference": None,
        "reason": "The available context does not clearly identify the reference."
    }
