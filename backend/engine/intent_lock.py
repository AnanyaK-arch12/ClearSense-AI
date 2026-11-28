
import re


def generate_clarification(ambiguity: dict) -> dict:
    category = ambiguity.get("category")

    if category == "referential":
        reference = ambiguity.get("ambiguous_reference")
        candidates = ambiguity.get("possible_references", [])

        if len(candidates) >= 2:
            return {
                "requires_clarification": True,
                "question": f"Who does '{reference}' refer to?",
                "options": candidates,
                "ambiguity_category": category,
                "explanation": (
                    f"The reference '{reference}' has multiple "
                    "possible antecedents. I need your input "
                    "before selecting an interpretation."
                )
            }

    return {
        "requires_clarification": False,
        "question": None,
        "options": [],
        "ambiguity_category": category,
        "explanation": None
    }


def _is_negated_mention(response: str, start: int) -> bool:
    """Check whether a candidate mention is explicitly rejected."""

    preceding_text = response[:start]

    negation_pattern = (
        r"\b(?:not|don't|dont|do not|doesn't|doesnt|"
        r"didn't|didnt|never|isn't|isnt|wasn't|wasnt|"
        r"aren't|arent|was not|is not)"
        r"\s+(?:(?:mean|refer to|referring to|"
        r"talking about|speaking about|choose|select)\s+)?$"
    )

    return bool(re.search(negation_pattern, preceding_text))


def interpret_human_response(
    response: str,
    candidates: list[str]
) -> dict:
    """
    Match a human's response against known reference candidates.

    This is an explainable, rule-based interaction component.
    It does not claim to understand arbitrary natural language.
    """

    normalized_response = response.strip().casefold()

    def unclear(reason):
        return {
            "status": "unclear",
            "matched_reference": None,
            "reason": reason
        }

    if not normalized_response:
        return unclear("The response was empty.")

    if len(candidates) < 2:
        return unclear(
            "There are not enough competing references."
        )

    # Explicit candidate corrections take priority.
    for first_index, first_candidate in enumerate(candidates):
        for second_index, second_candidate in enumerate(candidates):

            if first_index == second_index:
                continue

            first_name = re.escape(first_candidate.casefold())
            second_name = re.escape(second_candidate.casefold())

            correction_pattern = (
                r"\b(?:not|don't|do not|doesn't|didn't|"
                r"never|isn't|wasn't)\s+"
                r"(?:(?:mean|refer to|choose|select)\s+)?"
                + first_name
                + r"\b.*?\b(?:but|rather|instead)\b.*?"
                + second_name
                + r"\b"
            )

            if re.search(correction_pattern, normalized_response):
                return {
                    "status": "matched",
                    "matched_reference": second_candidate,
                    "reason": (
                        "The human explicitly rejected one "
                        "candidate and identified another."
                    )
                }

    # Find candidate mentions and check whether they are negated.
    mentions = []

    for candidate in candidates:
        pattern = (
            r"(?<!\w)"
            + re.escape(candidate.casefold())
            + r"(?!\w)"
        )

        for match in re.finditer(pattern, normalized_response):
            mentions.append({
                "candidate": candidate,
                "start": match.start(),
                "negated": _is_negated_mention(
                    normalized_response,
                    match.start()
                )
            })

    positive_candidates = {
        mention["candidate"]
        for mention in mentions
        if not mention["negated"]
    }

    negated_candidates = {
        mention["candidate"]
        for mention in mentions
        if mention["negated"]
    }

    if len(positive_candidates) > 1:
        return unclear(
            "The response mentioned multiple possible references."
        )

    if len(positive_candidates) == 1:
        selected_candidate = next(iter(positive_candidates))

        if negated_candidates:
            contrast_pattern = (
                r"\b(?:but|rather|instead|i mean)\b"
            )

            if not re.search(
                contrast_pattern,
                normalized_response
            ):
                return unclear(
                    "The response contains conflicting or rejected "
                    "candidate mentions without a clear correction."
                )

        return {
            "status": "matched",
            "matched_reference": selected_candidate,
            "reason": (
                "The human explicitly rejected one or more "
                "candidates and identified another."
                if negated_candidates
                else
                "The human explicitly identified one "
                "available reference."
            )
        }

    if negated_candidates:
        return unclear(
            "The response rejected a candidate but did not clearly "
            "identify an alternative."
        )

    # Explicit ordinal corrections.
    ordinal_corrections = [
        (
            r"\bnot\s+(?:the\s+)?first\b.*?"
            r"\b(?:but|rather|instead)\b.*?"
            r"\b(?:the\s+)?second\b",
            1
        ),
        (
            r"\bnot\s+(?:the\s+)?second\b.*?"
            r"\b(?:but|rather|instead)\b.*?"
            r"\b(?:the\s+)?first\b",
            0
        )
    ]

    for pattern, index in ordinal_corrections:
        if index < len(candidates) and re.search(
            pattern,
            normalized_response
        ):
            return {
                "status": "matched",
                "matched_reference": candidates[index],
                "reason": (
                    "The human explicitly rejected one ordinal "
                    "option and selected the other."
                )
            }

    # Ordinary ordinal answers.
    ordinal_patterns = {
        0: [
            r"\bfirst\b",
            r"\bnumber\s+one\b",
            r"\boption\s+one\b"
        ],
        1: [
            r"\bsecond\b",
            r"\bnumber\s+two\b",
            r"\boption\s+two\b"
        ]
    }

    matched_ordinals = []

    for index, patterns in ordinal_patterns.items():
        if index < len(candidates) and any(
            re.search(pattern, normalized_response)
            for pattern in patterns
        ):
            matched_ordinals.append(index)

    # Only treat negation as an ordinal conflict when an ordinal
    # was actually mentioned.
    if matched_ordinals and re.search(
        r"\b(?:not|don't|do not|doesn't|didn't|never)\b",
        normalized_response
    ):
        return unclear(
            "The response contains a negated ordinal option "
            "without a clear correction."
        )

    if len(matched_ordinals) == 1:
        index = matched_ordinals[0]

        return {
            "status": "matched",
            "matched_reference": candidates[index],
            "reason": (
                "The human identified a reference "
                "using its displayed option position."
            )
        }

    if len(matched_ordinals) > 1:
        return unclear(
            "The response mentioned multiple ordinal options."
        )

    return unclear(
        "The response did not clearly identify one "
        "of the available references."
    )
