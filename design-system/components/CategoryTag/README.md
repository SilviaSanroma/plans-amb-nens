# CategoryTag

One tag per plan names its category, using that category's soft background and ink text.

| Key | Label | Background / text |
|---|---|---|
| `cultura` | Cultura | `lila-soft` / `lila-ink` |
| `natura` | Natura | `pi-soft` / `pi-ink` |
| `platja` | Platja i aigua | `mar-soft` / `mar-ink` |
| `esport` | Esport | `posta-soft` / `posta-ink` |
| `festes` | Festes i fires | `sol-soft` / `sol-ink` |
| `tallers` | Tallers i lectura | `ametller-soft` / `ametller-ink` |

- Always show the label text, never just the dot.
- Use one category per plan. If a source gives several, pick the first that matches this list.
- Markup: `<span class="pp-tag pp-tag--natura">Natura</span>`, or `PetitsPlans.classFor("natura")`.
