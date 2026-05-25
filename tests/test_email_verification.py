import pytest

from src.common.email_verification import VerifiedEmailClaims, canonicalize_verified_email


def test_gmail_case_dot_and_plus_variants_canonicalize():
    assert canonicalize_verified_email("First.Last+tag@GoogleMail.com") == "firstlast@gmail.com"


def test_rejects_duplicate_gmail_alias_claim_for_different_user():
    claims = VerifiedEmailClaims()
    claims.claim("user-1", "first.last@gmail.com")
    with pytest.raises(ValueError, match="already claimed"):
        claims.claim("user-2", "firstlast+other@googlemail.com")


def test_allows_same_user_to_reverify_same_canonical_email():
    claims = VerifiedEmailClaims()
    assert claims.claim("user-1", "Name+old@gmail.com") == "name@gmail.com"
    assert claims.claim("user-1", "n.a.m.e+new@googlemail.com") == "name@gmail.com"


def test_outlook_plus_alias_rejected_but_dots_preserved():
    claims = VerifiedEmailClaims()
    claims.claim("user-1", "first.last+tag@outlook.com")
    with pytest.raises(ValueError):
        claims.claim("user-2", "FIRST.LAST@outlook.com")
    assert claims.claim("user-2", "firstlast@outlook.com") == "firstlast@outlook.com"


def test_generic_domain_only_case_normalized_not_plus_or_dot_aliasing():
    claims = VerifiedEmailClaims()
    claims.claim("user-1", "First.Last+tag@example.com")
    assert claims.claim("user-2", "first.last@example.com") == "first.last@example.com"


@pytest.mark.parametrize("email", ["", "no-at", "a@@b.com", "@example.com", "name@"])
def test_invalid_email_rejected(email):
    with pytest.raises(ValueError):
        canonicalize_verified_email(email)
