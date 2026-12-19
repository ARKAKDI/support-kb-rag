# Webhooks

## Setting up an endpoint
Add an HTTPS endpoint in Developers > Webhooks and choose the events you want, for example `payment.succeeded`, `refund.failed` or `dispute.created`. Your endpoint must return a 2xx status within 10 seconds; do slow work in a background job.

## Verifying signatures
Every webhook includes a `Paylane-Signature` header with a timestamp and an HMAC-SHA256 signature of the raw request body, made with your endpoint's signing secret. Compute the signature yourself and compare it before trusting the event. Reject events whose timestamp is more than 5 minutes old to prevent replay attacks.

## Retries and missed events
If your endpoint fails or times out, Paylane retries the event with exponential backoff for up to 3 days. After that the event is marked as failed but you can still resend it from the dashboard or fetch it with the Events API for 30 days.

## Duplicate and out-of-order events
Your endpoint may receive the same event more than once and events can arrive out of order. Store the event ID and skip events you have already processed, and check the object's current status with the API instead of relying on the order of events.
