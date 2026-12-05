import pytest
from validators import ValidationError, validate_status, validate_title


def test_validators():
    assert validate_title("  Hello  ") == "Hello"
    with pytest.raises(ValidationError):
        validate_title("   ")
    assert validate_status("completed") == "completed"
    with pytest.raises(ValidationError):
        validate_status("unknown")
