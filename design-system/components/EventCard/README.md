# EventCard

The core unit of the site: one plan with its category, title, when and where, and three quick facts.

- The order never changes: category tag, title (Fredoka 22px), date and time, then place and comarca, then badges (age, price, indoor/outdoor).
- **Art:** use the source's photo if it has one (no identifiable children). Otherwise use the brand pattern (a castell of discs) in the category colour on its `*-soft` background, with the enxaneta in `posta`.
- The whole card is one link to the plan page. Hover lifts nothing; focus shows the `focus` ring.
- Width is 300px in grids and full width in mobile lists. Gap between cards is `space-5`.
- What the consumer provides: category key, title, start date and time, place, comarca, age range, price, indoor/outdoor, and an optional image.
