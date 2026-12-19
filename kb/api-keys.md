# API keys

## Test and live keys
Every Paylane account has two pairs of API keys: test keys (prefixed `sk_test_` and `pk_test_`) and live keys (prefixed `sk_live_` and `pk_live_`). Test keys only work with test card numbers and never move real money. Live keys are available after your account is verified. Use the secret key (`sk_`) only on your server; the publishable key (`pk_`) is safe to use in the browser or a mobile app.

## Rotating a secret key
Go to Developers > API keys and choose Roll key. You can keep the old key active for up to 7 days so you have time to deploy the new one. If you think a key has leaked, roll it with an expiry of "now" and check the request log for calls you do not recognise.

## Restricted keys
A restricted key only has the permissions you select, for example read-only access to payments for a reporting tool. Restricted keys start with `rk_live_`. Use them for third-party integrations instead of sharing your full secret key.

## Authentication errors
A 401 response means the key is missing, mistyped or has been rolled. A 403 response means the key is valid but does not have permission for that endpoint, which usually happens with restricted keys. Test keys called against live objects return 404.
