# Rate limits and API errors

## Rate limits
Live mode allows up to 100 read and 100 write requests per second per account. Test mode allows 25 requests per second. Requests over the limit return status 429 `rate_limited`.

## Handling 429 responses
Retry 429 responses with exponential backoff and jitter. If you see many 429s, cache objects you read often and use webhooks instead of polling the API for status changes.

## Server errors
A 500, 502 or 503 response means the problem is on our side. Retry with the same idempotency key so the request is not duplicated. Check the status page for ongoing incidents before contacting support.

## Request IDs
Every response includes a `Request-Id` header. Include it when you contact support about an API problem so we can find the request in our logs.
