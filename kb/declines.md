# Declined payments

## Why a card is declined
Most declines come from the customer's bank, not from Paylane. The payment shows a decline code such as `insufficient_funds`, `expired_card`, `incorrect_cvc`, `do_not_honor` or `lost_card`. The bank does not always share the real reason, and `do_not_honor` is a generic code that means the bank refused without explanation.

## Soft and hard declines
A soft decline, such as `insufficient_funds` or `try_again_later`, may succeed if the payment is retried later. A hard decline, such as `lost_card`, `stolen_card` or `expired_card`, will never succeed and the customer must use another card. Do not retry hard declines: card networks charge fees for excessive retries.

## What to tell the customer
Ask the customer to contact their bank or use a different payment method. For security reasons do not tell the customer that a card was reported lost or stolen; show a generic message instead.

## Paylane fraud blocks
Payments can also be blocked by Paylane Radar, our fraud screening, with the code `blocked_by_radar`. You can review the rule that blocked it and add the customer to an allow list if the payment was legitimate.
