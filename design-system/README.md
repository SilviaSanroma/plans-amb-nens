# Petits Plans — brand book

**Petits Plans** is a website that gathers plans for families with children across Catalonia, and only Catalonia. It pulls together open data: cultural agendas, library storytimes, festes majors, fairs, beaches, parks and nature spaces. Parents can answer the Saturday-morning question in one look: *què fem avui?*

- **Tagline:** *Plans petits, records grans.*
- **Descriptor (for search and social):** *Plans amb infants a tot Catalunya.*
- **Audience:** mainly parents of toddlers (0–3) and families with school-age children (3–12). They're tired, short on time and often holding a phone in one hand and a child in the other.
- **Personality:** playful but minimal. It's warm and light, never loud, with soft pastels on lots of cream space, one rounded display face and very few elements per screen.

---

## 1. Content fundamentals

### Language
- **Catalan first, always.** All interface copy is in Catalan. Spanish or English can be added later as translations, never mixed into the same screen.
- Talk to parents with **tu**: *"Troba plans a prop teu"*, not *"Trobi plans"*.
- Say **infants**, **canalla** or **menuts**, never "nens" alone (it reads as boys only). *"Plans amb infants"*, *"per a la canalla"*.

### Voice
Warm, brief and practical. The facts a parent needs come first: **when, where, which ages, how much.** Charm comes second, and only in small doses.

| Do | Don't |
|---|---|
| Contacontes a la biblioteca · Dissabte 11.30 h · 3–6 anys · Gratuït | ¡¡Una experiència màgica i inoblidable per als teus fills!! |
| Avui no hi ha plans a prop. Prova d'ampliar la distància. | Ups! 😢 No hem trobat res! |
| Plans per a dies de pluja | Plans INDOOR |

- Sentence case everywhere, buttons included: *"Veure el pla"*, not *"VEURE EL PLA"*.
- No exclamation marks in the interface. At most one per screen in editorial text.
- No emoji in the interface. Category colour and icons do that job.
- Buttons start with a verb: *Veure el pla*, *Com arribar-hi*, *Afegir al calendari*.

### Formats (Catalan conventions)
- **Dates:** *dissabte 6 de desembre*; short form *ds. 6 des.* Weekdays and months are lowercase.
- **Times:** 24-hour with a point: *11.30 h*, *de 17 a 19 h*.
- **Prices:** *Gratuït*, *5 €*, *3,50 €* (comma decimals, space before €).
- **Ages:** *0–3 anys*, *A partir de 6 anys*, *Totes les edats* (with an en dash).
- **Places:** official Catalan names and the **comarca**, the geography parents use: *Blanes · la Selva*, *Vielha e Mijaran · Aran*.

### Sources
Every plan links to the original source and names it (*Font: Agenda Cultural de Catalunya*). This is a promise of trust, and the open data licences require it.

---

## 2. Visual foundations

### The idea: l'enxaneta
In a **castell** (human tower), the smallest child, the *enxaneta*, climbs to the very top. That's the brand in one image: the little ones get to the top of the plans. The logo and the brand pattern are a stack of circles (a castell seen as dots), with the top dot always in coral `posta`. It's specific to Catalonia without using flags or political symbols.

### Colour: a Catalan landscape in pastels
Each colour comes from a place, and each one also maps to one **category**, so a parent learns the colour code without being told.

| Token | Where it comes from | Category | Pin / art | Background | Text on background |
|---|---|---|---|---|---|
| `posta` | Sunset on the Costa Brava | Esport | `posta` | `posta-soft` | `posta-ink` |
| `mar` | The Mediterranean | Platja i aigua | `mar` | `mar-soft` | `mar-ink` |
| `pi` | Pine forests, Montseny, Pyrenees | Natura | `pi` | `pi-soft` | `pi-ink` |
| `sol` | Mediterranean sun, festes de carrer | Festes i fires | `sol` | `sol-soft` | `sol-ink` |
| `ametller` | Almond blossom in February | Tallers i lectura | `ametller` | `ametller-soft` | `ametller-ink` |
| `lila` | Lavender, evening theatre lights | Cultura | `lila` | `lila-soft` | `lila-ink` |

Rules:
- **Cream is the hero.** `surface` covers most of every screen. Pastels are accents: one category colour per card, never a rainbow card.
- **`posta` is the brand colour.** It's used for the primary button (one per view), the enxaneta and the selected map pin. Text on it is `on-posta` (dark), **never white**, because white on pastels fails contrast.
- **Text on pastels is always the matching `*-ink`** or `ink`. Never put `ink-muted` on a pastel.
- **Don't use red and yellow together as a pair** (to avoid evoking the senyera) or other political symbols. The brand is for every family in Catalonia.
- Both themes are designed: *Clar* (default) and *Fosc*. In dark mode, pastels stay bright and their backgrounds go deep and muted.

### Typography
- **Fredoka** (`--font-display`, weights 500–600) is round and friendly. Use it for titles and the wordmark only, never for body text.
- **Nunito** (`--font-sans`, 400/600/700) is rounded, clear and legible at small sizes. Use it for everything else.
- Both are free Google Fonts and both cover every Catalan character: à è é í ï ò ó ú ü ç and the *l·l* middle dot.
- Minimum text size is **12px** (`caption`). Body text is **16px** on mobile; don't make it smaller.

### Shape and space
- **Round, but calm.** Buttons, chips and tags are pills (`radius-full`). Cards use `radius-lg`. Nothing is sharp-cornered.
- One shadow only: `shadow-card`. Elsewhere, use borders (`line`) or nothing.
- Generous space: 16px page margins on mobile, 24px between cards. When in doubt, add space, not elements.

### Brand pattern: stacked discs
Discs stacked like a castell (4·3·2·1), drawn in one category colour with `surface` cut-outs. Use it for empty states, event cards without a photo, social posts and the hero. Keep it to one pattern per screen.

### Imagery
- Prefer **places** (the beach, the library, the forest path) over children's faces.
- **Never** use identifiable photos of children without explicit consent. Use backs, hands, feet, or illustration.
- When a source has no image, use the brand pattern in the category colour, not stock photography.

---

## 3. Iconography
- Rounded line icons with a **2px stroke** and round caps and joins, at 20px or 24px. Draw them in `ink`, or in the `*-ink` colour on a category background.
- A set like *Phosphor (Regular)* or *Lucide* fits. Pick one and use only that one.
- Core icons: calendar, map pin, clock, euro, child/age, sun (exterior), house (interior), umbrella (*dies de pluja*), heart (saved), share.

---

## 4. Accessibility
- Text contrast is at least **4.5:1** in both themes. Every `*-ink` on its `*-soft` meets this.
- Controls have a visible border (`line-strong`, 3:1) and a 3px `focus` ring.
- Touch targets are at least 44px tall for buttons and 36px for chips.
- Category is never shown by colour alone. Every tag and pin also has a label or icon.

---

## 5. Using this system (for Claude Code and other builders)

- Colours, spacing, radii and type come from `tokens.json` as CSS custom properties (`var(--posta)`, `var(--space-4)`, `var(--font-display)`). Never hard-code a hex value.
- Load the fonts from Google Fonts: Fredoka 500;600 and Nunito 400;600;700.
- Components (see Components) are static HTML and CSS in `components/bundle.css` with the `pp-` prefix. `window.PetitsPlans` in `components/bundle.js` gives the category map and Catalan formatters (`priceLabel`, `ageLabel`).
- The category key in the data (`cultura`, `natura`, `platja`, `esport`, `festes`, `tallers`) picks the colour trio.

## Status
This is **version 1**, a starting direction. The logo is a concept, not a final mark. Before it goes on anything printed, check that the name and the .cat domain are free (OEPM / EUIPO) and refine the mark with a designer if needed.
