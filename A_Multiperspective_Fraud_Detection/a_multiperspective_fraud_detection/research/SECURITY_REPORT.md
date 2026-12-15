# Security assessment

The original source contained a shared provider login and Django secret. The SQL dump and Git history may retain sensitive values and personal data. Treat these as exposed, restrict their distribution, rotate real credentials, review existing staff accounts and invalidate historic sessions before production. The original dump was intentionally left untouched.

Remote_User 0008 widens password storage and hashes existing plaintext without forcing a reset. It preserves existing transaction tables and retires obsolete models in migration state only. A fresh database and a SQLite 0007 replay passed. Provider login now requires an active Django staff account. Review access is role-based. Superuser approval controls model changes. Registration checks model fields, minimum password length and duplicate usernames at application level. Passwords are never rendered.

CSRF, session rotation, POST logout, session expiry, authenticated APIs, per-IP throttles, strict field and file limits, owner checks, private HMAC-verified model paths and generated-only result CSV fields reduce exposure. The old XLS writer writes strings as literal cells. Configure FRAUD_HTTPS=1 only behind HTTPS. Keep the signing key separate from backups accessible to other users.

Remaining work includes independent penetration testing, shared rate limits, infrastructure request caps, retention and encryption policy, multi-host locks, staff MFA, audit log tamper protection and duplicate username reconciliation before adding a database uniqueness constraint. Legacy templates still reference third-party assets. MySQL migration behavior and production configuration remain unverified.
