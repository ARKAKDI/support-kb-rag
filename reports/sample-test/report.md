# Retrieval eval (test split, 32 queries)

| Pipeline | hit@1 | recall@3 | recall@5 | mrr@10 | ndcg@10 | ms/query |
|---|---|---|---|---|---|---|
| `bm25` | 0.812 | 0.891 | 0.922 | 0.873 | 0.876 | 0.04 |
| `dense:hashing` | 0.594 | 0.797 | 0.906 | 0.734 | 0.782 | 0.11 |
| `dense:lsa` | 0.688 | 0.797 | 0.875 | 0.784 | 0.802 | 0.08 |
| `hybrid:lsa` | 0.750 | 0.875 | 0.922 | 0.833 | 0.843 | 0.17 |
| `hybrid:hashing` | 0.750 | 0.875 | 0.953 | 0.845 | 0.858 | 0.18 |
| `hybrid:hashing>lexical` | 0.812 | 0.875 | 0.922 | 0.874 | 0.874 | 1.29 |

## Misses at recall@5: `bm25`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: disputes#responding-to-a-dispute, declines#soft-and-hard-declines, fees#currency-conversion
- **t22** "how long is an idempotency key valid" — expected idempotency#how-keys-work; top 3: api-keys#authentication-errors, idempotency#why-use-idempotency-keys, idempotency#conflict-errors
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, subscriptions#creating-a-subscription, 3d-secure#when-3d-secure-is-required

## Misses at recall@5: `dense:hashing`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: refunds#refund-failures, declines#what-to-tell-the-customer, 3d-secure#frictionless-and-challenge-flows
- **t13** "do small payments need sca" — expected 3d-secure#when-3d-secure-is-required; top 3: refunds#issuing-a-refund, declines#paylane-fraud-blocks, refunds#fees-on-refunded-payments
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, team-security#closing-your-account, payout-failures#why-a-payout-fails

## Misses at recall@5: `dense:lsa`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: disputes#responding-to-a-dispute, payout-schedule#standard-payout-schedule, currencies#presentment-currencies
- **t13** "do small payments need sca" — expected 3d-secure#when-3d-secure-is-required; top 3: verification#what-we-need-to-verify, team-security#team-roles, payout-failures#payouts-paused-by-paylane
- **t22** "how long is an idempotency key valid" — expected idempotency#how-keys-work; top 3: idempotency#why-use-idempotency-keys, api-keys#authentication-errors, rate-limits#server-errors
- **t24** "customer's card expired and the subscription keeps failing" — expected subscriptions#expired-and-replaced-cards, subscriptions#failed-renewal-payments; top 3: refunds#refund-failures, subscriptions#expired-and-replaced-cards, declines#why-a-card-is-declined
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, subscriptions#creating-a-subscription, 3d-secure#when-3d-secure-is-required

## Misses at recall@5: `hybrid:lsa`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: disputes#responding-to-a-dispute, payout-schedule#standard-payout-schedule, fees#currency-conversion
- **t22** "how long is an idempotency key valid" — expected idempotency#how-keys-work; top 3: api-keys#authentication-errors, idempotency#why-use-idempotency-keys, idempotency#conflict-errors
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, subscriptions#creating-a-subscription, 3d-secure#when-3d-secure-is-required

## Misses at recall@5: `hybrid:hashing`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: disputes#responding-to-a-dispute, declines#what-to-tell-the-customer, refunds#refund-failures
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, subscriptions#creating-a-subscription, 3d-secure#when-3d-secure-is-required

## Misses at recall@5: `hybrid:hashing>lexical`

- **t03** "customer claims they never made this purchase, how do I fight it" — expected disputes#responding-to-a-dispute, disputes#what-a-dispute-is; top 3: disputes#responding-to-a-dispute, declines#soft-and-hard-declines, declines#what-to-tell-the-customer
- **t22** "how long is an idempotency key valid" — expected idempotency#how-keys-work; top 3: idempotency#why-use-idempotency-keys, api-keys#authentication-errors, rate-limits#server-errors
- **t32** "volume discount for big merchants" — expected fees#custom-pricing; top 3: verification#ongoing-checks, subscriptions#creating-a-subscription, 3d-secure#when-3d-secure-is-required
