import hashlib
import hmac
import json
import re
from datetime import datetime, timedelta, timezone
from functools import lru_cache

import dns.exception
import dns.resolver

from app.core.config import settings
from app.models.user import User


DISPOSABLE_EMAIL_DOMAINS = {
    "10minutemail.com",
    "dispostable.com",
    "fakeinbox.com",
    "guerrillamail.com",
    "mailinator.com",
    "sharklasers.com",
    "tempmail.com",
    "temp-mail.org",
    "yopmail.com",
}


def email_domain(email: str) -> str:
    return email.rsplit("@", 1)[-1].lower()


def verification_token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@lru_cache(maxsize=512)
def _domain_mail_configuration(domain: str) -> bool | None:
    """Check domain-level routing only; DNS cannot prove an individual mailbox exists."""
    resolver = dns.resolver.Resolver()
    resolver.lifetime = 2
    try:
        resolver.resolve(domain, "MX")
        return True
    except dns.resolver.NXDOMAIN:
        return False
    except dns.resolver.NoAnswer:
        try:
            resolver.resolve(domain, "A")
            return True
        except dns.resolver.NXDOMAIN:
            return False
        except dns.resolver.NoAnswer:
            try:
                resolver.resolve(domain, "AAAA")
                return True
            except dns.resolver.NXDOMAIN:
                return False
            except dns.resolver.NoAnswer:
                return False
            except dns.exception.DNSException:
                return None
        except dns.exception.DNSException:
            return None
    except dns.exception.DNSException:
        return None


def domain_can_receive_email(email: str) -> bool | None:
    return _domain_mail_configuration(email_domain(email))


def registration_fingerprint(client_ip: str | None) -> str | None:
    if not client_ip:
        return None
    return hmac.new(
        settings.SECRET_KEY.encode("utf-8"),
        client_ip.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def assess_account_risk(
    email: str,
    *,
    recent_same_fingerprint: int = 0,
    failed_attempts: int = 0,
    fraudulent_requests: int = 0,
    policy_violations: int = 0,
    verified: bool = False,
    mail_domain_configured: bool | None = None,
) -> tuple[int, str, list[str], str]:
    domain = email_domain(email)
    signals: list[str] = []
    score = 0

    if domain in DISPOSABLE_EMAIL_DOMAINS:
        score += 20
        signals.append("disposable_email_domain")
    if not verified:
        score += 10
        signals.append("email_not_verified")
    if mail_domain_configured is False:
        score += 10
        signals.append("email_domain_not_configured_for_delivery")
    if len(domain.split(".")) > 3 or re.search(r"-{2,}|^\d+\.\d+$", domain):
        score += 10
        signals.append("unusual_email_domain_pattern")
    if recent_same_fingerprint >= 2:
        score += 20
        signals.append("multiple_recent_registrations_from_same_network")
    if failed_attempts >= 3:
        score += min(30, (failed_attempts - 2) * 10)
        signals.append("repeated_failed_email_verification")
    if fraudulent_requests:
        score += min(40, fraudulent_requests * 20)
        signals.append("confirmed_fraudulent_requests")
    if policy_violations:
        score += min(40, policy_violations * 20)
        signals.append("confirmed_policy_violations")

    score = min(score, 100)
    if policy_violations or fraudulent_requests >= 2:
        level = "HIGH_RISK"
    elif score >= 40:
        level = "HIGH_RISK"
    elif score >= 20:
        level = "MEDIUM_RISK"
    else:
        level = "LOW_RISK"

    review_signals = {
        "disposable_email_domain",
        "unusual_email_domain_pattern",
        "multiple_recent_registrations_from_same_network",
        "repeated_failed_email_verification",
    }
    review_status = (
        "UNDER_ADMIN_REVIEW"
        if level == "HIGH_RISK" or review_signals.intersection(signals)
        else "NOT_REQUIRED"
    )
    return score, level, signals, review_status


def update_user_risk(
    user: User,
    recent_same_fingerprint: int = 0,
    mail_domain_configured: bool | None = None,
) -> None:
    if mail_domain_configured is not None:
        user.email_domain_configured = mail_domain_configured
    elif user.email_domain_configured is not None:
        mail_domain_configured = user.email_domain_configured
    score, level, signals, review_status = assess_account_risk(
        user.email,
        recent_same_fingerprint=recent_same_fingerprint,
        failed_attempts=user.verification_failed_attempts or 0,
        fraudulent_requests=user.fraudulent_request_count or 0,
        policy_violations=user.confirmed_policy_violations or 0,
        verified=user.is_verified,
        mail_domain_configured=mail_domain_configured,
    )
    user.risk_score = score
    user.risk_level = "SUSPENDED" if user.review_status == "SUSPENDED" else level
    user.risk_signals = json.dumps(signals)
    if user.review_status not in ("APPROVED", "REJECTED", "SUSPENDED"):
        user.review_status = review_status


def recent_registration_count(db, fingerprint: str | None) -> int:
    if not fingerprint:
        return 0
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    return (
        db.query(User)
        .filter(
            User.registration_fingerprint == fingerprint,
            User.created_at >= since,
        )
        .count()
    )
