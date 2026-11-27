
import argparse
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
from main import app


# Default evaluation dataset.
# The expanded dataset is used by default.
# DATASET_PATH remains configurable for tests.
DATASET_PATH = Path(__file__).with_name("dataset_expanded.json")
DEFAULT_DATASET_PATH = DATASET_PATH

client = TestClient(app)

CATEGORIES = ["lexical", "syntactic", "referential"]
RESOLUTION_STATUSES = {"resolved", "unresolved"}


def load_dataset(dataset_path=None):
    """
    Load and validate the evaluation dataset.

    If no path is provided, use DATASET_PATH.
    This also supports tests that temporarily replace DATASET_PATH.
    """

    if dataset_path is None:
        dataset_path = DATASET_PATH

    dataset_path = Path(dataset_path)

    with dataset_path.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list) or not dataset:
        raise ValueError(
            "Evaluation dataset must be a non-empty JSON list."
        )

    seen_ids = set()

    for example in dataset:

        if not isinstance(example, dict):
            raise ValueError(
                "Every dataset example must be a JSON object."
            )

        required_fields = {
            "id",
            "sentence",
            "context",
            "expected_ambiguous"
        }

        if not required_fields.issubset(example):
            missing = required_fields - example.keys()

            raise ValueError(
                f"Example is missing required fields: {sorted(missing)}"
            )

        example_id = example["id"]

        if not isinstance(example_id, str) or not example_id.strip():
            raise ValueError(
                "Every example must have a non-empty string ID."
            )

        if example_id in seen_ids:
            raise ValueError(
                f"Duplicate example ID: {example_id}"
            )

        seen_ids.add(example_id)

        if (
            not isinstance(example["sentence"], str)
            or not example["sentence"].strip()
        ):
            raise ValueError(
                f"Sentence must be a non-empty string in {example_id}"
            )

        if not isinstance(example["context"], list):
            raise ValueError(
                f"Context must be a list in {example_id}"
            )

        if not all(
            isinstance(item, str) and item.strip()
            for item in example["context"]
        ):
            raise ValueError(
                f"Every context item must be a non-empty string "
                f"in {example_id}"
            )

        if not isinstance(example["expected_ambiguous"], bool):
            raise ValueError(
                f"expected_ambiguous must be Boolean in {example_id}"
            )

        category = example.get("expected_category")

        if example["expected_ambiguous"]:
            if category not in CATEGORIES:
                raise ValueError(
                    f"Invalid or missing expected_category in {example_id}"
                )

        elif category is not None:
            raise ValueError(
                f"Clear example {example_id} must not have a category."
            )

        expected_status = example.get("expected_resolution_status")
        expected_reference = example.get("expected_reference")

        if expected_status is not None:

            if (
                not isinstance(expected_status, str)
                or expected_status not in RESOLUTION_STATUSES
            ):
                raise ValueError(
                    f"Invalid resolution status in {example_id}"
                )

            if category != "referential":
                raise ValueError(
                    f"Context-resolution example {example_id} "
                    "must have referential category."
                )

            if expected_status == "resolved":

                if (
                    not isinstance(expected_reference, str)
                    or not expected_reference.strip()
                ):
                    raise ValueError(
                        f"Resolved example {example_id} "
                        "must specify a valid expected_reference."
                    )

            elif expected_reference is not None:
                raise ValueError(
                    f"Unresolved example {example_id} "
                    "must not specify expected_reference."
                )

        elif expected_reference is not None:
            raise ValueError(
                f"Example {example_id} cannot specify expected_reference "
                "without expected_resolution_status."
            )

    return dataset


def calculate_metrics(tp, fp, fn, tn):
    """
    Calculate accuracy, precision, recall and F1 score.
    """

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
    """
    Update confusion matrix counts.
    """

    if expected and predicted:
        counts["tp"] += 1

    elif predicted and not expected:
        counts["fp"] += 1

    elif expected and not predicted:
        counts["fn"] += 1

    else:
        counts["tn"] += 1


def evaluate(dataset_path=None):
    """
    Run the ClearSense AI evaluation pipeline.
    """

    if dataset_path is None:
        dataset_path = DATASET_PATH

    dataset_path = Path(dataset_path)

    dataset = load_dataset(dataset_path)

    overall = {
        "tp": 0,
        "fp": 0,
        "fn": 0,
        "tn": 0
    }

    category_counts = {
        category: {
            "tp": 0,
            "fp": 0,
            "fn": 0,
            "tn": 0
        }
        for category in CATEGORIES
    }

    resolution_total = 0
    resolution_correct = 0

    print("\nCLEARSENSE AI - EVALUATION REPORT")
    print("=" * 60)
    print(f"Dataset: {dataset_path.name}")
    print(f"Total examples: {len(dataset)}")

    for example in dataset:

        response = client.post(
            "/analyze",
            json={
                "sentence": example["sentence"],
                "context": example["context"]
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

        print(
            f"\n[{example['id']}] {example['sentence']}"
        )

        print(
            f"Expected ambiguity: {expected} "
            f"| Predicted: {predicted}"
        )

        if expected_category:

            print(
                f"Expected category: {expected_category}"
            )

            print(
                f"Detected categories: {sorted(detected_categories)}"
            )

        expected_status = example.get(
            "expected_resolution_status"
        )

        if expected_status is not None:

            resolution_total += 1

            context_result = data.get("context_analysis") or {}

            actual_status = context_result.get("status")
            actual_reference = context_result.get(
                "resolved_reference"
            )

            correct = actual_status == expected_status

            if expected_status == "resolved":

                correct = (
                    correct
                    and actual_reference == example["expected_reference"]
                )

            if correct:
                resolution_correct += 1

            print(
                f"Expected resolution: {expected_status} "
                f"| Actual: {actual_status}"
            )

            if expected_status == "resolved":

                print(
                    f"Expected reference: {example['expected_reference']} "
                    f"| Actual: {actual_reference}"
                )

            print(
                f"Resolution result: {'PASS' if correct else 'FAIL'}"
            )

    print("\n" + "=" * 60)
    print("OVERALL AMBIGUITY DETECTION")
    print("=" * 60)

    overall_metrics = calculate_metrics(
        overall["tp"],
        overall["fp"],
        overall["fn"],
        overall["tn"]
    )

    for name, value in overall_metrics.items():

        print(
            f"{name.replace('_', ' ').title():12}: {value:.4f}"
        )

    print("\n" + "=" * 60)
    print("CATEGORY-WISE DETECTION")
    print("=" * 60)

    for category, counts in category_counts.items():

        metrics = calculate_metrics(
            counts["tp"],
            counts["fp"],
            counts["fn"],
            counts["tn"]
        )

        print(f"\n{category.upper()}")

        print(
            f"  TP: {counts['tp']} | FP: {counts['fp']}"
        )

        print(
            f"  FN: {counts['fn']} | TN: {counts['tn']}"
        )

        for name, value in metrics.items():

            print(
                f"  {name.replace('_', ' ').title():12}: {value:.4f}"
            )

    print("\n" + "=" * 60)
    print("CONTEXTUAL RESOLUTION")
    print("=" * 60)

    if resolution_total:

        resolution_accuracy = (
            resolution_correct / resolution_total
        )

        print(
            f"Resolution examples: {resolution_total}"
        )

        print(
            f"Correct outcomes:    {resolution_correct}"
        )

        print(
            f"Resolution accuracy: {resolution_accuracy:.4f}"
        )

    else:

        print(
            "No contextual resolution examples were evaluated."
        )

    print("\n" + "=" * 60)

    print(
        f"Total examples evaluated: {len(dataset)}"
    )


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Evaluate ClearSense AI using a JSON dataset."
    )

    parser.add_argument(
        "--dataset",
        type=Path,
        default=DEFAULT_DATASET_PATH,
        help="Path to the evaluation JSON dataset."
    )

    args = parser.parse_args()

    dataset_path = args.dataset.resolve()

    if not dataset_path.is_file():
        parser.error(f"Dataset file not found: {dataset_path}")

    evaluate(dataset_path)
