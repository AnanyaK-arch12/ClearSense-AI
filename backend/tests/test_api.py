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
    assert data["resolution"]["resolution_method"] == "user_clarification"