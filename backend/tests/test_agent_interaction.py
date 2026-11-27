
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


SENTENCE = "Ravi told Arjun that he was selected."


def test_human_response_resolves_reference_by_name():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "Arjun was the person selected.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "resolved"
    assert data["resolved_reference"] == "Arjun"
    assert data["turn_count"] == 1
    assert data["next_question"] is None


def test_unclear_response_triggers_follow_up():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "I am not sure.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "needs_clarification"
    assert data["resolved_reference"] is None
    assert data["next_question"] is not None
    assert "Ravi" in data["next_question"]
    assert "Arjun" in data["next_question"]


def test_response_mentioning_both_candidates_is_not_resolved():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "Both Ravi and Arjun.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "needs_clarification"
    assert data["resolved_reference"] is None


def test_ordinal_response_identifies_first_candidate():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "The first person.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "resolved"
    assert data["resolved_reference"] == "Ravi"


def test_agent_stops_after_maximum_clarification_turns():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "I still don't know.",
            "conversation_history": [],
            "turn_count": 2
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "max_turns_reached"
    assert data["resolved_reference"] is None
    assert data["turn_count"] == 3
    assert data["options"] == ["Ravi", "Arjun"]


def test_interaction_rejects_sentence_without_referential_ambiguity():
    response = client.post(
        "/interact",
        json={
            "sentence": "The sun is bright.",
            "human_response": "The sun.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "no_referential_ambiguity"


def test_interaction_preserves_previous_conversation_history():
    previous_history = [
        {
            "role": "agent",
            "content": "Who does 'he' refer to?"
        }
    ]

    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "I am not sure.",
            "conversation_history": previous_history,
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    history = data["conversation_history"]

    assert history[0]["role"] == "agent"
    assert history[0]["content"] == "Who does 'he' refer to?"
    assert history[1]["role"] == "human"
    assert history[2]["role"] == "agent"


def test_interaction_does_not_exceed_three_turns():
    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "Arjun.",
            "conversation_history": [],
            "turn_count": 3
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "max_turns_reached"
    assert data["turn_count"] == 3
    assert data["resolved_reference"] is None
    assert data["options"] == ["Ravi", "Arjun"]


def test_interaction_history_is_limited_to_ten_messages():
    previous_history = [
        {
            "role": "agent" if index % 2 == 0 else "human",
            "content": f"Previous message {index}"
        }
        for index in range(10)
    ]

    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "I am not sure.",
            "conversation_history": previous_history,
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data["conversation_history"]) == 10
    assert data["conversation_history"][-1]["role"] == "agent"


def test_early_response_has_consistent_fields():
    response = client.post(
        "/interact",
        json={
            "sentence": "The sun is bright.",
            "human_response": "The sun.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "no_referential_ambiguity"
    assert data["turn_count"] == 0
    assert data["resolved_reference"] is None
    assert data["interpretation"] is None
    assert data["next_question"] is None
    assert data["options"] == []


def test_interaction_with_insufficient_candidates_has_consistent_fields(
    monkeypatch
):
    def mock_referential_detection(sentence):
        return {
            "is_ambiguous": True,
            "possible_references": ["Ravi"]
        }

    monkeypatch.setattr(
        "main.detect_referential_ambiguity",
        mock_referential_detection
    )

    response = client.post(
        "/interact",
        json={
            "sentence": SENTENCE,
            "human_response": "Ravi.",
            "conversation_history": [],
            "turn_count": 0
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "no_clarification_required"
    assert data["turn_count"] == 0
    assert data["resolved_reference"] is None
    assert data["interpretation"] is None
    assert data["next_question"] is None
    assert data["options"] == ["Ravi"]


def test_negated_candidate_is_not_selected():
    from engine.intent_lock import interpret_human_response

    result = interpret_human_response(
        "I don't mean Ravi.",
        ["Ravi", "Arjun"]
    )

    assert result["status"] == "unclear"
    assert result["matched_reference"] is None


def test_explicit_candidate_correction_selects_second_candidate():
    from engine.intent_lock import interpret_human_response

    result = interpret_human_response(
        "Not Ravi, but Arjun.",
        ["Ravi", "Arjun"]
    )

    assert result["status"] == "matched"
    assert result["matched_reference"] == "Arjun"


def test_negated_ordinal_does_not_select_first_candidate():
    from engine.intent_lock import interpret_human_response

    result = interpret_human_response(
        "Not the first person.",
        ["Ravi", "Arjun"]
    )

    assert result["status"] == "unclear"
    assert result["matched_reference"] is None


def test_ordinal_correction_selects_second_candidate():
    from engine.intent_lock import interpret_human_response

    result = interpret_human_response(
        "Not the first person, but the second.",
        ["Ravi", "Arjun"]
    )

    assert result["status"] == "matched"
    assert result["matched_reference"] == "Arjun"
