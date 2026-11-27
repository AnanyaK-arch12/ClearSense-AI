
import json

import pytest

import evaluation.evaluate as evaluation_module


def write_dataset(tmp_path, data):
    dataset_path = tmp_path / "dataset.json"

    dataset_path.write_text(
        json.dumps(data),
        encoding="utf-8"
    )

    evaluation_module.DATASET_PATH = dataset_path


def valid_example():
    return {
        "id": "TEST-01",
        "sentence": "I saw a bank.",
        "context": [],
        "expected_ambiguous": True,
        "expected_category": "lexical"
    }


def test_load_valid_dataset(tmp_path):
    write_dataset(tmp_path, [valid_example()])

    dataset = evaluation_module.load_dataset()

    assert len(dataset) == 1
    assert dataset[0]["id"] == "TEST-01"


def test_empty_dataset_is_rejected(tmp_path):
    write_dataset(tmp_path, [])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_missing_context_is_rejected(tmp_path):
    example = valid_example()
    del example["context"]

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_invalid_sentence_is_rejected(tmp_path):
    example = valid_example()
    example["sentence"] = ""

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_non_boolean_ambiguity_is_rejected(tmp_path):
    example = valid_example()
    example["expected_ambiguous"] = "false"

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_duplicate_ids_are_rejected(tmp_path):
    first = valid_example()
    second = valid_example()

    write_dataset(tmp_path, [first, second])

    with pytest.raises(ValueError, match="Duplicate example ID"):
        evaluation_module.load_dataset()


def test_invalid_category_is_rejected(tmp_path):
    example = valid_example()
    example["expected_category"] = "semantic"

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_resolved_example_requires_reference(tmp_path):
    example = valid_example()

    example.update({
        "expected_category": "referential",
        "expected_resolution_status": "resolved"
    })

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_unresolved_example_cannot_have_reference(tmp_path):
    example = valid_example()

    example.update({
        "expected_category": "referential",
        "expected_resolution_status": "unresolved",
        "expected_reference": "Ravi"
    })

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()


def test_context_items_must_be_non_empty_strings(tmp_path):
    example = valid_example()
    example["context"] = ["Valid context", ""]

    write_dataset(tmp_path, [example])

    with pytest.raises(ValueError):
        evaluation_module.load_dataset()
