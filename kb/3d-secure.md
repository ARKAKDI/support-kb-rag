# 3D Secure and strong customer authentication

## When 3D Secure is required
Under strong customer authentication (SCA) rules, most online card payments in the EEA and UK must be authenticated with 3D Secure. Paylane requests 3D Secure automatically when the card issuer requires it. Exemptions such as low-value payments under €30 and merchant-initiated recurring payments can skip it.

## Frictionless and challenge flows
In the frictionless flow the issuer approves the payment using data in the background, with no extra step for the customer. In the challenge flow the customer confirms the payment in their banking app or with a one-time code.

## Liability shift
When a payment is successfully authenticated with 3D Secure, liability for fraud disputes usually moves from you to the card issuer. You can still receive disputes for other reasons, such as product not received.

## Failed authentication
If the customer fails or abandons the challenge, the payment is declined with the code `authentication_failed`. Ask the customer to try again and to check that their banking app is up to date. Repeated failures for many customers at once can mean an issuer outage; check the status page.
