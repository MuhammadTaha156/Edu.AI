"""Authentication policy constants (implementation_plan.md 6.5 and 4.4.2). Change here, not inline."""

# Password policy
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_BYTES = 72  # bcrypt limit; longer passwords are rejected, never silently truncated

# Tokens
JWT_ALGORITHM = "HS256"  # pinned: tokens signed with any other algorithm are rejected
JWT_LEEWAY_SECONDS = 30

# One-time tokens (random, stored only as SHA-256 hashes)
RESET_TOKEN_MINUTES = 30
VERIFICATION_TOKEN_HOURS = 24
VERIFICATION_MAX_ATTEMPTS = 5  # wrong passwords on the verification page before the token is voided
TEMP_PASSWORD_DAYS = 7  # admin-issued temporary passwords expire

# Login throttle
LOGIN_MAX_FAILURES = 5
LOGIN_LOCK_MINUTES = 15

# Rate limits: (max events, window seconds)
RATE_LOGIN_IP = (30, 300)
RATE_REGISTER_IP = (10, 3600)
RATE_REGISTER_CODE = (5, 3600)
RATE_FORGOT_IP = (10, 3600)
RATE_FORGOT_EMAIL = (3, 3600)
RATE_VERIFY_IP = (20, 3600)
RATE_RESET_IP = (20, 3600)

ROLES = ("admin", "teacher", "student")
ACCOUNT_STATUSES = ("active", "pending_verification", "inactive")
ADMIN_CREATABLE_ROLES = ("teacher", "admin")
