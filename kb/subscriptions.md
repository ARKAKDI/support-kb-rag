# Subscriptions and recurring billing

## Creating a subscription
A subscription charges a customer automatically every billing period using a saved payment method. Create a product and a price, then create a subscription for the customer. The first payment usually requires 3D Secure; later charges are merchant-initiated and are normally exempt.

## Failed renewal payments
When a renewal payment fails, Smart Retries tries the card again up to 4 times over 2 weeks at times when it is most likely to succeed. The subscription status changes to `past_due`. If all retries fail, the subscription is cancelled or marked unpaid, depending on your settings.

## Expired and replaced cards
The card account updater automatically updates saved card details when the customer's bank issues a new card, which prevents many failed renewals.

## Cancelling a subscription
You can cancel a subscription immediately or at the end of the current billing period. Cancelling does not refund the current period automatically; issue a refund separately if needed.
