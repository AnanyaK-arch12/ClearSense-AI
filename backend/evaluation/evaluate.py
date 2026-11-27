
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from main import app

DATASET_PATH = Path(__file__).with_name("dataset.json")

client = TestClient(app)

CATEGORIES = ["lexical", "syntactic", "referential"]


def load_dataset():
    with DATASET_PATH.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list):
        raise ValueError("Evaluation dataset must be a JSON list.")

    if not dataset:
        raise ValueError("Evaluation dataset is empty.")

    for example in dataset:
        required_fields = {"id", "sentence", "expected_ambiguous"}

        if not required_fields.issubset(example):
            raise ValueError(
                f"Example is missing required fields: {example}"
            )

        category = example.get("expected_category")

        if example["expected_ambiguous"]:
            if category not in CATEGORIES:
                raise ValueError(
                    f"Invalid or missing expected_category in {example['id']}"
                )
        elif category is not None:
            raise ValueError(
                f"Clear example {example['id']} must not have a category."
            )

    return dataset


def calculate_metrics(tp, fp, fn, tn):
    total = tp + fp + fn + tn

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    accuracy = (tp + tn) / total if total else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1
    }


def update_counts(counts, expected, predicted):
    if expected and predicted:
        counts["tp"] += 1
    elif predicted and not expected:
        counts["fp"] += 1
    elif expected and not predicted:
        counts["fn"] += 1
    else:
        counts["tn"] += 1


def evaluate():
    dataset = load_dataset()

    overall = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}

    category_counts = {
        category: {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for category in CATEGORIES
    }

    print("\nCLEARSENSE AI - EVALUATION REPORT")
    print("=" * 60)

    for example in dataset:
        response = client.post(
            "/analyze",
            json={
                "sentence": example["sentence"],
                "context": example.get("context", [])
            }
        )

        response.raise_for_status()
        data = response.json()

        expected = example["expected_ambiguous"]
        predicted = data["is_ambiguous"]

        update_counts(overall, expected, predicted)

        detected_categories = {
            item["category"]
            for item in data["detected_ambiguities"]
        }

        expected_category = example.get("expected_category")

        for category in CATEGORIES:
            category_expected = category == expected_category
            category_predicted = category in detected_categories

            update_counts(
                category_counts[category],
                category_expected,
                category_predicted
            )

        print(f"\n[{example['id']}] {example['sentence']}")
        print(f"Expected: {expected} | Predicted: {predicted}")

        if expected_category:
            print(f"Expected category: {expected_category}")
            print(f"Detected categories: {sorted(detected_categories)}")

    print("\n" + "=" * 60)
    print("OVERALL METRICS")
    print("=" * 60)

    overall_metrics = calculate_metrics(
        overall["tp"],
        overall["fp"],
        overall["fn"],
        overall["tn"]
    )

    for name, value in overall_metrics.items():
        print(f"{name.replace('_', ' ').title():12}: {value:.4f}")

    print("\n" + "=" * 60)
    print("CATEGORY-WISE METRICS")
    print("=" * 60)

    for category, counts in category_counts.items():
        metrics = calculate_metrics(
            counts["tp"],
            counts["fp"],
            counts["fn"],
            counts["tn"]
        )

        print(f"\n{category.upper()}")
        print(f"  TP: {counts['tp']} | FP: {counts['fp']}")
        print(f"  FN: {counts['fn']} | TN: {counts['tn']}")

        for name, value in metrics.items():
            print(f"  {name.replace('_', ' ').title():12}: {value:.4f}")

    print("\n" + "=" * 60)
    print(f"Total examples evaluated: {len(dataset)}")


if __name__ == "__main__":
    evaluate()
