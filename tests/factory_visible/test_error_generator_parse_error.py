# Test file for the new parse_error function in functions/error_generator/app.py
# Interface: parse_error() - raises ValueError with 'parsing error' message when parsing fails

import pytest
from functions.error_generator.app import parse_error


def test_parse_error_raises_valueerror_with_static_non_numeric_input():
    """Calling parse_error with a non-numeric static string raises ValueError."""
    with pytest.raises(ValueError) as exc_info:
        parse_error()
    
    # Verify the exception message contains 'parsing error'
    assert 'parsing error' in str(exc_info.value).lower()


def test_parse_error_raises_python_valueerror_not_custom_exception():
    """The raised exception is Python's built-in ValueError."""
    with pytest.raises(ValueError) as exc_info:
        parse_error()
    
    # Confirm it's the built-in ValueError, not a subclass
    assert type(exc_info.value) is ValueError


def test_parse_error_message_indicates_parsing_failure():
    """The ValueError message clearly identifies it as a parsing error."""
    with pytest.raises(ValueError) as exc_info:
        parse_error()
    
    message = str(exc_info.value)
    # Should contain keywords indicating parsing failure
    assert any(keyword in message.lower() for keyword in ['parsing', 'invalid', 'literal'])


def test_parse_error_with_static_input_constant():
    """The function uses a hard-coded non-numeric string as input."""
    # The function should consistently fail with the same static input
    with pytest.raises(ValueError) as exc_info:
        parse_error()
    
    # Verify the exception is raised consistently
    with pytest.raises(ValueError):
        parse_error()


def test_parse_error_does_not_return_error_object():
    """The function raises an exception, not a returned error object."""
    # If no exception is raised, this test would fail
    try:
        parse_error()
        assert False, "Expected ValueError to be raised, but function returned normally"
    except ValueError:
        pass  # Expected behavior
    except Exception as e:
        assert False, f"Expected ValueError, got {type(e).__name__}: {e}"
