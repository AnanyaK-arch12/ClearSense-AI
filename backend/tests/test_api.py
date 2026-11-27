
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200


def test_analyze_detects_lexical_ambiguity():
    response = client.post(
        "/analyze",
        json={
            "sentence": "I saw a bank.",
            "context": []
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["is_ambiguous"] is True
    assert any(
        item["category"] == "lexical"
        for item in data["detected_ambiguities"]
    )


def test_analyze_requests_referential_clarification():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": []
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["clarification"]["requires_clarification"] is True
    assert data["clarification"]["options"] == ["Ravi", "Arjun"]


def test_analyze_resolves_using_context():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": ["Only Arjun applied for the position."]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["resolution"]["status"] == "resolved"
    assert data["resolution"]["resolved_reference"] == "Arjun"
    assert data["resolution"]["resolution_method"] == "context"


def test_resolve_uses_user_selection():
    response = client.post(
        "/resolve",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "selected_reference": "Ravi"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["resolution"]["status"] == "resolved"
    assert data["resolution"]["resolved_reference"] == "Ravi"
    assert data["resolution"]["resolution_method"] == "explicit_user_selection"


def test_analyze_does_not_resolve_conflicting_context():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": [
                "Only Arjun applied for the position.",
                "Ravi received the offer."
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["context_analysis"]["status"] == "unresolved"
    assert data["resolution"] is None
    assert data["clarification"]["requires_clarification"] is True

    assert set(
        data["context_analysis"]["conflicting_references"]
    ) == {"Ravi", "Arjun"}


def test_analyze_resolves_when_only_one_candidate_has_evidence():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": [
                "Only Arjun applied for the position.",
                "Ravi was the interviewer."
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["context_analysis"]["status"] == "resolved"
    assert data["resolution"]["resolved_reference"] == "Arjun"
    assert data["clarification"] is None


def test_analyze_recognizes_alternative_exclusive_evidence():
    expressions = [
        "Arjun alone applied for the position.",
        "Nobody except Arjun applied for the position.",
        "Arjun was the sole applicant."
    ]

    for expression in expressions:
        response = client.post(
            "/analyze",
            json={
                "sentence": "Ravi told Arjun that he was selected.",
                "context": [expression]
            }
        )

        assert response.status_code == 200

        data = response.json()

        assert data["context_analysis"]["status"] == "resolved"
        assert data["resolution"]["resolved_reference"] == "Arjun"


def test_analyze_detects_conflict_with_alternative_evidence():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": [
                "Arjun was the sole applicant.",
                "Ravi received the offer."
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["context_analysis"]["status"] == "unresolved"
    assert set(
        data["context_analysis"]["conflicting_references"]
    ) == {"Ravi", "Arjun"}
    assert data["clarification"]["requires_clarification"] is True


def test_analyze_resolves_selection_email_context():
    response = client.post(
        "/analyze",
        json={
            "sentence": "Ravi told Arjun that he was selected.",
            "context": [
                "Arjun received the selection email."
            ]
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["is_ambiguous"] is True

    assert data["context_analysis"]["status"] == "resolved"
    assert (
        data["context_analysis"]["resolved_reference"]
        == "Arjun"
    )

    assert data["resolution"]["status"] == "resolved"
    assert data["resolution"]["resolved_reference"] == "Arjun"
    assert data["resolution"]["resolution_method"] == "context"

    assert data["clarification"] is None

    assert any(
        item["reference"] == "Arjun"
        and item["evidence"] == "arjun received the selection email"
        for item in data["context_analysis"]["evidence"]
    )


# Whitespace-only input validation tests


def test_analyze_rejects_whitespace_only_sentence():
    response = client.post(
        "/analyze",
        json={
            "sentence": "   ",
            "context": []
        }
    )

    assert response.status_code == 422


def test_resolve_rejects_whitespace_only_sentence():
    response = client.post(
        "/resolve",
        json={
            "sentence": "   ",
            "selected_reference": "Ravi"
        }
    )

    assert response.status_code == 422


def test_interact_rejects_whitespace_only_sentence():
    response = client.post(
        "/interact",
        json={
            "sentence": "   ",
            "human_response": "Ravi"
        }
    )

    assert response.status_code == 422
