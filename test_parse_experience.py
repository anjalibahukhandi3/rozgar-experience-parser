import pytest

from parse_experience import parse_experience


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Freshers", (0.0, 0.0, True)),
        ("0-2 years", (0.0, 2.0, True)),
        ("2+ years", (2.0, None, True)),
        ("1 to 3 yrs", (1.0, 3.0, True)),
        ("up to 1 year", (0.0, 1.0, True)),
        ("6–18 months", (0.5, 1.5, True)),
        ("3 yr", (3.0, None, False)),
        ("", (None, None, None)),
    ],
)
def test_parse_experience(text, expected):
    assert parse_experience(text) == expected
