# FilterChip

Toggle chips for the filters parents use most: when, where, age, price and indoor or outdoor.

- Off: `surface-raised` with a `line-strong` border. On: `ink` fill with `surface` text. State is carried by `aria-pressed`, never by colour alone.
- Keep the standard set and order: *Avui · Aquest cap de setmana · A prop meu · age (0–3 / 3–6 / 6–12 anys) · Gratuït · Dies de pluja*.
- Lay them out in one horizontally scrolling row on mobile; never wrap them into more than two rows.
- Markup: `<button class="pp-chip" aria-pressed="true">`.
