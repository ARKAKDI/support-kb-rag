# Refunds

## Issuing a refund
You can refund a payment in full or in part from the payment's page in the dashboard or with the Refunds API. You can issue several partial refunds as long as their total does not exceed the original amount.

## How long refunds take
Paylane sends the refund to the card network immediately. The customer usually sees the money back on their statement within 5 to 10 business days, depending on their bank. After the refund is sent, Paylane cannot speed it up; give the customer the refund reference (ARN) so their bank can trace it.

## Time limit for refunds
Card payments can be refunded for up to 180 days after the payment. After that, send the money to the customer another way, for example by bank transfer.

## Fees on refunded payments
Processing fees of the original payment are not returned when you refund it. Refunds themselves are free.

## Refund failures
A refund can fail if the customer's card was closed. The funds then return to your balance and the refund status changes to `failed`. Contact the customer for other payment details.
