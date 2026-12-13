from datetime import datetime, timedelta, timezone

import pytest

from app.core.ratelimit import RateLimiter
from app.core.security import (
    PasswordPolicyError,
    TokenError,
    create_access_token,
    decode_access_token,
    generate_temporary_password,
    hash_one_time_token,
    hash_password,
    new_one_time_token,
    tokens_match,
    validate_password_policy,
    verify_password,
)
from tests.fakes import FakeClock
from tests.tokens import forge, tamper_payload, unsigned

NOW = datetime(2026, 12, 14, 12, 0, 0, tzinfo=timezone.utc)
UID = "665f1c2e8f1b2a3c4d5e6f70"


# ----------------------------------------------------------------- password policy and hashing
@pytest.mark.parametrize("password", ["Short1", "alllettersnodigits", "12345678", "", "abc 12"])
def test_weak_passwords_are_rejected(password):
    with pytest.raises(PasswordPolicyError):
        validate_password_policy(password)


def test_policy_accepts_8_chars_with_letter_and_number():
    assert validate_password_policy("abcdefg1") == "abcdefg1"


def test_policy_rejects_over_72_bytes_and_counts_bytes_not_characters():
    assert validate_password_policy("a1" + "x" * 70)
    with pytest.raises(PasswordPolicyError):
        validate_password_policy("a1" + "x" * 71)
    with pytest.raises(PasswordPolicyError):
        validate_password_policy("a1" + "é" * 36)  # 74 bytes, 38 characters


def test_policy_error_message_never_contains_the_password():
    try:
        validate_password_policy("secretvalue")
    except PasswordPolicyError as exc:
        assert "secretvalue" not in str(exc)


def test_hash_verifies_and_is_salted():
    h1, h2 = hash_password("Correct1pass", 4), hash_password("Correct1pass", 4)
    assert h1 != h2 and h1.startswith("$2")
    assert verify_password("Correct1pass", h1) and verify_password("Correct1pass", h2)
    assert not verify_password("Wrong1pass", h1)
    assert "Correct1pass" not in h1


def test_verify_never_raises_on_bad_input():
    h = hash_password("Correct1pass", 4)
    assert verify_password("x" * 200, h) is False  # over 72 bytes
    assert verify_password("Correct1pass", "not-a-hash") is False
    assert verify_password("", h) is False


def test_hashing_refuses_over_long_passwords_instead_of_truncating():
    with pytest.raises(PasswordPolicyError):
        hash_password("a1" + "x" * 80, 4)


def test_temporary_passwords_meet_the_policy_and_differ():
    values = {generate_temporary_password() for _ in range(20)}
    assert len(values) == 20
    for v in values:
        validate_password_policy(v)


# ----------------------------------------------------------------- one-time tokens
def test_one_time_tokens_are_long_unique_and_hashed_with_sha256():
    a, b = new_one_time_token(), new_one_time_token()
    assert a != b and len(a) >= 40
    h = hash_one_time_token(a)
    assert len(h) == 64 and h != a and tokens_match(h, hash_one_time_token(a))
    assert not tokens_match(h, hash_one_time_token(b))


# ----------------------------------------------------------------- JWT
def test_token_contains_required_claims_and_expires_in_the_configured_time(make_settings):
    s = make_settings()
    issued = create_access_token(user_id=UID, role="teacher", settings=s, now=NOW)
    claims = decode_access_token(issued.access_token, s, NOW)
    assert claims.sub == UID and claims.role == "teacher"
    assert claims.exp - claims.iat == 3600 == issued.expires_in
    assert len(claims.jti) == 32


def test_each_token_has_a_unique_jti(make_settings):
    s = make_settings()
    jtis = {create_access_token(user_id=UID, role="teacher", settings=s, now=NOW).claims.jti for _ in range(10)}
    assert len(jtis) == 10


def test_token_expires_by_the_injected_clock_not_the_system_clock(make_settings):
    s = make_settings()
    token = create_access_token(user_id=UID, role="teacher", settings=s, now=NOW).access_token
    decode_access_token(token, s, NOW + timedelta(minutes=59))
    with pytest.raises(TokenError) as info:
        decode_access_token(token, s, NOW + timedelta(minutes=61))
    assert info.value.reason == "Expired"


def test_a_little_clock_skew_is_tolerated_but_not_a_lot(make_settings):
    s = make_settings()
    token = create_access_token(user_id=UID, role="teacher", settings=s, now=NOW + timedelta(seconds=20)).access_token
    decode_access_token(token, s, NOW)  # issued 20 s "in the future": within the 30 s leeway
    far = create_access_token(user_id=UID, role="teacher", settings=s, now=NOW + timedelta(minutes=5)).access_token
    with pytest.raises(TokenError):
        decode_access_token(far, s, NOW)


def test_not_before_pushes_iat_forward_so_a_fresh_token_survives_its_own_invalidation(make_settings):
    s = make_settings()
    nb = int(NOW.timestamp()) + 1
    issued = create_access_token(user_id=UID, role="teacher", settings=s, now=NOW, not_before_epoch=nb)
    assert issued.claims.iat == nb
    assert issued.claims.exp == nb + 3600


def test_wrong_secret_is_rejected(make_settings):
    s = make_settings()
    token = forge(s, sub=UID, secret="x" * 40)
    with pytest.raises(TokenError):
        decode_access_token(token, s, datetime.now(timezone.utc))


@pytest.mark.filterwarnings("ignore:The HMAC key")  # the test deliberately signs with a 40-byte key
@pytest.mark.parametrize("alg", ["HS384", "HS512"])
def test_other_hmac_algorithms_are_rejected_even_with_the_right_secret(make_settings, alg):
    s = make_settings()
    with pytest.raises(TokenError):
        decode_access_token(forge(s, sub=UID, alg=alg), s, datetime.now(timezone.utc))


def test_alg_none_is_rejected(make_settings):
    s = make_settings()
    with pytest.raises(TokenError):
        decode_access_token(unsigned(s, sub=UID), s, datetime.now(timezone.utc))


def test_tampered_payload_is_rejected(make_settings):
    s = make_settings()
    good = forge(s, sub=UID, role="teacher")
    with pytest.raises(TokenError):
        decode_access_token(tamper_payload(good, role="admin"), s, datetime.now(timezone.utc))


@pytest.mark.parametrize("overrides", [{"iss": "someone-else"}, {"aud": "another-app"}])
def test_wrong_issuer_or_audience_is_rejected(make_settings, overrides):
    s = make_settings()
    with pytest.raises(TokenError):
        decode_access_token(forge(s, sub=UID, **overrides), s, datetime.now(timezone.utc))


@pytest.mark.parametrize("claim", ["sub", "jti", "iat", "exp", "iss", "aud"])
def test_each_required_claim_must_be_present(make_settings, claim):
    s = make_settings()
    with pytest.raises(TokenError):
        decode_access_token(forge(s, sub=UID, drop=(claim,)), s, datetime.now(timezone.utc))


@pytest.mark.parametrize("bad", ["", "abc", "a.b.c", "not a token", "a" * 500])
def test_garbage_is_rejected(make_settings, bad):
    with pytest.raises(TokenError):
        decode_access_token(bad, make_settings(), datetime.now(timezone.utc))


@pytest.mark.parametrize("overrides", [{"sub": 12345}, {"exp": "soon"}, {"iat": "yesterday"}, {"jti": 99}])
def test_claims_of_the_wrong_type_are_rejected(make_settings, overrides):
    s = make_settings()
    token = forge(s, sub=UID, **overrides) if "sub" not in overrides else forge(s, **overrides)
    with pytest.raises(TokenError):
        decode_access_token(token, s, datetime.now(timezone.utc))


# ----------------------------------------------------------------- rate limiter
def test_rate_limiter_blocks_after_the_limit_and_recovers_after_the_window():
    clock = FakeClock()
    limiter = RateLimiter("t", 3, 60, clock)
    assert [limiter.hit("k")[0] for _ in range(3)] == [True, True, True]
    allowed, retry = limiter.hit("k")
    assert allowed is False and 1 <= retry <= 61
    assert limiter.hit("other")[0] is True  # keys are independent
    clock.advance(seconds=61)
    assert limiter.hit("k")[0] is True


def test_rate_limiter_does_not_grow_without_bound():
    clock = FakeClock()
    limiter = RateLimiter("t", 1, 10, clock)
    for i in range(100):
        limiter.hit(f"key-{i}")
    clock.advance(seconds=11)
    limiter.hit("fresh")
    assert len(limiter._events) <= 2
