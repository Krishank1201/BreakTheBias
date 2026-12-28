from pathlib import Path

from scripts.validate_repository_integrity import ROOT, validate_repository_integrity


def test_repository_integrity_validator_passes():
    result = validate_repository_integrity(ROOT)
    assert result["status"] == "PASS", f"Integrity errors: {result['errors']}"
    assert result["error_count"] == 0


def test_gitattributes_and_gitignore_present():
    assert (ROOT / ".gitattributes").is_file()
    assert (ROOT / ".gitignore").is_file()
    assert (ROOT / "Round1_Prompt_Review.zip").is_file()
