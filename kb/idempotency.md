# Idempotent requests

## Why use idempotency keys
Network errors can leave you unsure whether a request reached Paylane. Send an `Idempotency-Key` header with every POST request; if you retry with the same key, Paylane returns the result of the first request instead of creating a second payment.

## How keys work
A key is any unique string up to 255 characters, such as a UUID or your order ID. Keys are stored for 24 hours. Results, including errors with status 500, are saved for the key, so a retry returns the same response.

## Conflict errors
A 409 `idempotency_conflict` error means the same key was reused with different parameters, or the first request with that key is still being processed. Use a new key for a new operation and wait for the first request to finish before retrying.
