# Badge

Small facts about a plan: age, price, indoor or outdoor, and status.

- Neutral (`surface-sunk` with `ink` text) is the default for age, price, *Interior* and *Exterior*.
- *Gratuït* uses `pi-soft` with `pi-ink`. It's the one fact parents scan for first.
- *Cancel·lat* uses an `error` outline. It's never filled and never used for anything else.
- Format text with `PetitsPlans.ageLabel(min, max)` and `PetitsPlans.priceLabel(eur)`, which follow the Catalan conventions in the brand book.
