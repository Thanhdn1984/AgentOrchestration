"""Email verification canonicalization and duplicate-claim guards."""

from dataclasses import dataclass, field
from typing import Dict


GMAIL_DOMAINS = {"gmail.com", "googlemail.com"}
OUTLOOK_DOMAINS = {"outlook.com", "hotmail.com", "live.com", "msn.com"}


def canonicalize_verified_email(email: str) -> str:
    """Return the provider-policy canonical form used for verified ownership.

    Gmail/Googlemail: lowercase, strip dots, strip plus tags, unify to gmail.com.
    Outlook-family: lowercase, strip plus tags, preserve dots.
    Other domains: lowercase local/domain only; no alias-specific rewrites.
    """
    if not isinstance(email, str) or email.count("@") != 1:
        raise ValueError("email must contain exactly one @")
    local, domain = (part.strip().lower() for part in email.split("@", 1))
    if not local or not domain:
        raise ValueError("email local and domain are required")
    if domain in GMAIL_DOMAINS:
        local = local.split("+", 1)[0].replace(".", "")
        domain = "gmail.com"
    elif domain in OUTLOOK_DOMAINS:
        local = local.split("+", 1)[0]
    return f"{local}@{domain}"


@dataclass
class VerifiedEmailClaims:
    """In-memory verified-email ownership index keyed by canonical address."""

    _claims: Dict[str, str] = field(default_factory=dict)

    def claim(self, user_id: str, email: str) -> str:
        canonical = canonicalize_verified_email(email)
        owner = self._claims.get(canonical)
        if owner is not None and owner != user_id:
            raise ValueError("verified email already claimed")
        self._claims[canonical] = user_id
        return canonical
