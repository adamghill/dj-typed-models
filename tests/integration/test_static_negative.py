"""Integration tests for static type checking (negative tests)."""

import subprocess
import sys
import tempfile
from pathlib import Path


def test_pyright_negative_cases():
    """Test that pyright catches type errors in field helper usage."""

    # Test file with intentional type errors
    test_code = """
import datetime
import decimal
import uuid
from dj_typed_models.fields import (
    Char, Integer, Float, Boolean, Decimal, Email, IPAddress,
    DateTime, Date, Time, UUID, JSON, Binary,
)

# These should cause type errors:

# 1. Wrong default type for Char
bad_char = Char(default=42)  # Should be str

# 2. Wrong default type for Integer
bad_int = Integer(default="not an int")  # Should be int

# 3. Wrong default type for Float
bad_float = Float(default="not a float")  # Should be float

# 4. Wrong default type for Boolean
bad_bool = Boolean(default="not a bool")  # Should be bool

# 5. Wrong default type for Decimal
bad_decimal = Decimal(default="not a decimal")  # Should be Decimal, int, or float

# 6. Wrong default type for Email
bad_email = Email(default=123)  # Should be str

# 7. Wrong protocol value for IPAddress
bad_ip = IPAddress(protocol="invalid", default="127.0.0.1")  # Should be "both", "IPv4", or "IPv6"

# 8. Wrong default type for DateTime
bad_datetime = DateTime(default="not a datetime")  # Should be datetime or Callable

# 9. Wrong default type for Date
bad_date = Date(default="not a date")  # Should be date or Callable

# 10. Wrong default type for Time
bad_time = Time(default="not a time")  # Should be time or Callable

# 11. Wrong default type for UUID
bad_uuid = UUID(default="not a uuid")  # Should be UUID or Callable

# 12. Wrong default type for JSON
bad_json = JSON(default="not json")  # Should be dict, list, or Callable

# 13. Wrong default type for Binary
bad_binary = Binary(default="not bytes")  # Should be bytes or Callable
"""

    # Write test code to temporary file
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(test_code)
        temp_file = f.name

    try:
        # Run pyright on the test file
        result = subprocess.run(
            [
                Path(sys.executable).parent / "pyright",
                "--pythonpath",
                sys.executable,
                "--outputjson",
                temp_file,
            ],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent.parent,
        )

        # Parse JSON output
        import json

        output = json.loads(result.stdout)

        # Check that we got type errors
        errors = output.get("generalDiagnostics", [])

        # We should have multiple type errors
        type_errors = [e for e in errors if e.get("severity") == "error"]

        print(f"Found {len(type_errors)} type errors:")
        for error in type_errors:
            print(
                f"  - {error.get('message')} (line {error.get('range', {}).get('start', {}).get('line')})"
            )

        # Assert we have the expected number of type errors
        assert len(type_errors) >= 10, f"Expected at least 10 type errors, got {len(type_errors)}"

        # Check for specific error patterns
        error_messages = [e.get("message", "") for e in type_errors]

        # Should have errors about wrong default types
        assert any("default" in msg and "type" in msg.lower() for msg in error_messages), (
            "Should have errors about default type mismatches"
        )

        # Should have error about invalid protocol value
        assert any(
            "protocol" in msg.lower() or "invalid" in msg.lower() for msg in error_messages
        ), "Should have error about invalid protocol value"

        print("✅ All expected type errors were caught by pyright")

    finally:
        # Clean up temporary file
        Path(temp_file).unlink()


def test_mypy_negative_cases():
    """Test that mypy catches type errors in field helper usage."""

    # Similar test for mypy
    test_code = """
from dj_typed_models.fields import Char, Integer, IPAddress

# These should cause type errors with mypy
bad_char = Char(default=42)  # Should be str
bad_int = Integer(default="not an int")  # Should be int
bad_ip = IPAddress(protocol="invalid", default="127.0.0.1")  # Should be Literal type
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(test_code)
        temp_file = f.name

    try:
        # Run mypy on the test file
        result = subprocess.run(
            [Path(sys.executable).parent / "mypy", "--no-error-summary", temp_file],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent.parent,
        )

        # Check that we got type errors
        error_lines = [line.strip() for line in result.stdout.split("\n") if line.strip()]

        print(f"Found {len(error_lines)} mypy errors:")
        for line in error_lines:
            print(f"  - {line}")

        # Should have at least some errors
        assert len(error_lines) > 0, "Expected mypy to find type errors"

        print("✅ MyPy also caught type errors")

    finally:
        # Clean up temporary file
        Path(temp_file).unlink()


def test_positive_cases_still_work():
    """Test that valid usage still passes type checking."""

    # Test file with correct usage
    test_code = """
import datetime
import decimal
import uuid
from dj_typed_models.fields import (
    Char, Integer, Float, Boolean, Decimal, Email, IPAddress,
    DateTime, Date, Time, UUID, JSON, Binary, ForeignKey, ManyToMany
)

# These should all pass type checking:

good_char = Char(default="valid string")
good_int = Integer(default=42)
good_float = Float(default=3.14)
good_bool = Boolean(default=True)
good_decimal = Decimal(default=decimal.Decimal("1.0"))
good_email = Email(default="test@example.com")
good_ip = IPAddress(protocol="IPv4", default="127.0.0.1")
good_datetime = DateTime(default=datetime.datetime.now)
good_date = Date(default=datetime.date.today)
good_time = Time(default=datetime.time(12, 0))
good_uuid = UUID(default=uuid.uuid4)
good_json = JSON(default={"key": "value"})
good_binary = Binary(default=b"test data")

# Callable defaults should also work
good_callable_uuid = UUID(default=uuid.uuid4)
good_callable_datetime = DateTime(default=datetime.datetime.now)

# Relationship helpers with explicit models (would need actual models in practice)
# good_fk = ForeignKey(SomeModel, on_delete=models.CASCADE)  # Should be SomeModel
# good_m2m = ManyToMany(SomeModel)  # Should be list[SomeModel]
"""

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write(test_code)
        temp_file = f.name

    try:
        # Run pyright on the test file
        result = subprocess.run(
            [
                Path(sys.executable).parent / "pyright",
                "--pythonpath",
                sys.executable,
                "--outputjson",
                temp_file,
            ],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent.parent.parent.parent,
        )

        # Parse JSON output
        import json

        output = json.loads(result.stdout)

        # Check that we have no type errors
        errors = output.get("generalDiagnostics", [])
        type_errors = [e for e in errors if e.get("severity") == "error"]

        print(f"Found {len(type_errors)} type errors in positive test:")
        for error in type_errors:
            print(
                f"  - {error.get('message')} (line {error.get('range', {}).get('start', {}).get('line')})"
            )

        # We expect 0 type errors for valid usage
        assert len(type_errors) == 0, f"Expected no type errors, got {len(type_errors)}"

        print("✅ All valid usage passed type checking")

    finally:
        # Clean up temporary file
        Path(temp_file).unlink()


if __name__ == "__main__":
    print("Testing static type checking (negative cases)...")

    try:
        test_pyright_negative_cases()
        test_mypy_negative_cases()
        test_positive_cases_still_work()

        print("\n🎉 All static typing tests passed!")

    except subprocess.CalledProcessError as e:
        print(f"❌ Type checker failed: {e}")
        print(f"stdout: {e.stdout}")
        print(f"stderr: {e.stderr}")
        raise

    except AssertionError as e:
        print(f"❌ Test assertion failed: {e}")
        raise

    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        raise
