---
name: SeekAI
description: Answers from your documents, with the evidence hung beside them like gallery wall labels.
colors:
  gallery-green: "#1f3b33"
  gallery-green-deep: "#18302a"
  rail-ink: "#e9eeea"
  rail-ink-muted: "#b4c2ba"
  plaster: "#e4e7e2"
  plaster-line: "#cdd2cc"
  label-white: "#ffffff"
  ink: "#16181a"
  ink-secondary: "#454b44"
  ink-tertiary: "#5c635a"
  placeholder: "#687066"
  ochre: "#d9a21b"
  ochre-hover: "#e6b136"
  ochre-tint: "#f6e7c1"
  error-red: "#a3341f"
  error-tint: "#f6e1db"
typography:
  display:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "40px"
    fontWeight: 800
    lineHeight: 1.08
    letterSpacing: "-0.03em"
  headline:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "26px"
    fontWeight: 500
    lineHeight: 1.42
    letterSpacing: "-0.012em"
  headline-long:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "19px"
    fontWeight: 500
    lineHeight: 1.42
    letterSpacing: "-0.012em"
  wordmark:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 800
    lineHeight: 1.1
    letterSpacing: "-0.02em"
  title:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 700
    lineHeight: 1.5
  body:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "15px"
    fontWeight: 400
    lineHeight: 1.5
  body-small:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Archivo, system-ui, sans-serif"
    fontSize: "13.5px"
    fontWeight: 700
    lineHeight: 1
  measure:
    fontFamily: "Spline Sans Mono, ui-monospace, monospace"
    fontSize: "11.5px"
    fontWeight: 400
    letterSpacing: "-0.01em"
    fontFeature: "tnum"
rounded:
  label: "2px"
  sm: "4px"
  md: "6px"
spacing:
  xs: "8px"
  sm: "12px"
  md: "16px"
  lg: "28px"
  xl: "44px"
  gutter: "56px"
components:
  button-primary:
    backgroundColor: "{colors.ochre}"
    textColor: "{colors.ink}"
    typography: "{typography.label}"
    rounded: "{rounded.sm}"
    padding: "11px 16px"
  button-primary-hover:
    backgroundColor: "{colors.ochre-hover}"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "11px 16px"
  button-ghost-hover:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.plaster}"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.sm}"
    padding: "8px 10px"
  evidence-label:
    backgroundColor: "{colors.label-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.label}"
    padding: "15px 17px 17px"
  composer-input:
    backgroundColor: "{colors.label-white}"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "14px 16px"
    height: "52px"
  rail:
    backgroundColor: "{colors.gallery-green}"
    textColor: "{colors.rail-ink}"
    padding: "28px 24px 24px"
    width: "288px"
  suggestion-row:
    backgroundColor: "{colors.label-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "13px 16px"
  error-banner:
    backgroundColor: "{colors.error-tint}"
    textColor: "{colors.error-red}"
    rounded: "{rounded.sm}"
    padding: "12px 16px"
---

# Design System: SeekAI

## Overview

**Creative North Star: "The Gallery Wall Label"**

SeekAI is laid out like a gallery. A painted gallery-green rail runs down the left side, and a cool plaster wall fills the rest of the screen. The answer is the exhibit: it streams at large scale on the bare wall. The evidence hangs beneath it as small white wall labels. Each label carries an accession line (rank, file, page), a title, a measured similarity hairline, and an excerpt. Provenance is the decoration. Nothing on the wall competes with the exhibit except the label the visitor is currently reading.

The tone is quiet and curatorial. Density is moderate: generous wall gutters (56px), tight label interiors, and a single reserved accent. Ochre is the gallery's one spotlight. It marks the action that moves the visitor forward (upload, ask) and the evidence label in focus. Hierarchy comes from scale and weight within one sans family. A monospaced face appears only where something has been measured.

Motion is sparse and physical. Labels hang onto the wall once, with a short staggered rise. Focusing a label lifts it and dims its neighbours. A thin ink caret shows that the answer is still being written. Reduced motion removes all of it.

**Key Characteristics:**
- Two-material layout: a gallery-green rail beside a plaster wall. Content cards are pure white label stock.
- Ochre is reserved for the primary action, the focused label, and the active drop target. It is never decorative.
- Archivo carries every word. Spline Sans Mono carries only measured values.
- The answer is set at exhibit scale (26px, weight 500), not in a chat bubble.
- Evidence takes the form of ranked white labels with accession lines and similarity hairlines.

## Colors

A cool, low-chroma gallery palette of painted green, plaster and white, with one warm ochre spotlight.

### Primary
- **Spotlight Ochre** (ochre): the fill of the primary button ("Upload documents", "Ask"), the full 2px border of the focused evidence label, and the dashed border of the drop zone while a file is dragged over it. Ochre Hover is its hover state. Ochre Tint highlights the matched sentence inside an opened label and text selection on the wall.

### Neutral
- **Gallery Green** (gallery-green): the painted rail that holds the wordmark, drop zone, document list and retention note. It also sets the browser theme colour. Gallery Green Deep is the darker tone of the same paint.
- **Rail Ink** (rail-ink) and **Rail Ink Muted** (rail-ink-muted): primary and secondary text on the rail. Rail Ink also fills the document extent bars.
- **Cool Plaster** (plaster): the wall behind the feed and the composer. Plaster Line is the hairline that divides the top bar, the turns and the composer.
- **Label White** (label-white): the stock for evidence labels, suggestion rows and the composer input. If it is white, it is something the visitor reads closely or writes into.
- **Gallery Ink** (ink): primary text, the ghost button stroke, similarity hairlines, the streaming caret and the focus outline.
- **Ink Secondary** (ink-secondary, 7:1 on plaster) and **Ink Tertiary** (ink-tertiary, 5:1): the question caption, excerpts and measured values, in descending order.
- **Error Red / Error Tint**: used only for the API-offline banner, failed answers and indexing errors. They sit on top of the world and are never decorative.

### Named Rules
**The One Spotlight Rule.** Ochre marks only the primary action, the focused evidence label and the live drop target, plus its tint for highlighted text. If a second element on screen wants ochre, it does not get it.

**The Label Stock Rule.** White is reserved for things that are read closely or written into: evidence labels, suggestion rows and the composer. Panels, the top bar and the feed stay plaster.

## Typography

**Display / Body Font:** Archivo (self-hosted variable, 400–800), with a system-ui fallback
**Measure Font:** Spline Sans Mono (self-hosted variable, 400–500), with a ui-monospace fallback

**Character:** Archivo is a sturdy grotesque that reads like museum signage at 800 and like plain label copy at 400. Spline Sans Mono is the accession clerk: tabular, small and slightly tightened.

### Hierarchy
- **Display** (800, 40px, 1.08, -0.03em, balanced): the welcome headline on an empty wall only. It drops to 27px below 960px.
- **Headline / Exhibit** (500, 26px, 1.42, max 46ch): the streamed answer. Long answers step down to 19px at 64ch. Refusals use 22px in ink-secondary. On mobile the sizes are 20px and 17px.
- **Wordmark** (800, 22px, -0.02em): "SeekAI" on the rail.
- **Title** (700, 15px): evidence label titles (section or page). The invitation label uses 17px.
- **Body** (400, 15px, 1.5): base text, the question caption (600, ink-secondary) and suggestions (500).
- **Body Small** (400, 13.5px, 1.55): label excerpts, rail copy and notes.
- **Label** (700, 13–14px): button text, the "Documents" heading, the evidence toggle.
- **Measure** (mono 400, 11.5–12px, tabular): accession lines, similarity scores, chunk counts, indexing seconds, stage timings and the session/top-k/cut-off line.

### Named Rules
**The Measured Value Rule.** Spline Sans Mono appears only on values the system measured or assigned: counts, scores, milliseconds, ranks and accession lines. Prose, headings and buttons are always Archivo.

**The Scale-and-Weight Rule.** Hierarchy is made with size and weight inside one family. Nothing is set in uppercase, letter-spaced eyebrow styles, or coloured title text.

## Layout

A two-column application shell: a fixed 288px rail and a fluid main column (`minmax(0, 1fr)`) at full viewport height. The main column stacks a top bar (18px/56px padding), an optional error banner, a scrolling feed (40px top, 56px side gutters, content capped at 1040px) and a composer pinned to the bottom. The rail is a vertical flex stack with a 28px gap, and its footer is pushed down with `margin-top: auto`.

Turns are separated by a plaster hairline with 36px/44px vertical rhythm. Evidence labels sit in an auto-fill grid (`minmax(260px, 1fr)`) with a 16px gap and wrap across rows as needed. The welcome state is capped at 720px with 6vh of top air.

Below 960px the shell becomes a single column: the rail sits on top (max 42vh, 16px padding, tagline and drop copy hidden), side gutters shrink to 16px, the top bar and composer hint are hidden, and labels go to one column.

Spacing steps that recur: 8, 12, 16, 28, 44 and 56px.

## Elevation & Depth

Depth is mostly tonal: rail paint, wall plaster and white label stock. Shadows are soft, ambient and ink-tinted. They exist only to make white stock read as hung on the wall, and they grow with interaction.

### Shadow Vocabulary
- **Hung** (`box-shadow: 0 1px 2px rgba(22, 24, 26, 0.07)`): an evidence label at rest. Suggestion rows use the same shadow at 0.06.
- **Hover lift** (`box-shadow: 0 6px 18px rgba(22, 24, 26, 0.09)`): a label under the pointer. Suggestions use `0 4px 14px rgba(22,24,26,0.08)`.
- **Focused** (`box-shadow: 0 10px 28px rgba(22, 24, 26, 0.12)` plus `translateY(-2px)`): the label being read.

### Named Rules
**The Hung-Not-Floating Rule.** Shadows are diffuse and tinted with gallery ink, never hard-edged or offset. Only white label stock casts them. The rail, top bar and composer are flat.

## Shapes

Corners are nearly square, and the radius grows with how much a surface is handled. Labels and highlights use 2px (printed card stock). Buttons, suggestion rows and banners use 4px. The drop zone and the composer input use 6px. Borders are functional only: the 1.5px ink stroke of the ghost button, the 1.5px dashed drop zone, full-width plaster or rail hairlines between rows and turns, and the 2px ochre border of a focused label, which runs the full perimeter. Data takes the form of flat bars: document extent bars (4px, 2px radius) and similarity hairlines (3px, square).

Icons are one authored set on a 24px grid with a 1.75 stroke and round caps and joins, rendered at 16–18px in currentColor.

## Components

### Buttons
Short, solid and confident. Each button pairs bold text with a functional icon.
- **Shape:** gently squared (4px), weight 700, 14px text, 11px/16px padding, 8px icon gap.
- **Primary:** an ochre fill with ink text. Hover moves to Ochre Hover, and disabled drops to 0.45 opacity. There is one primary per region: "Upload documents" on the rail and "Ask" in the composer, which grows to 52px tall at 15px.
- **Ghost:** transparent with a 1.5px ink stroke. On hover it inverts to an ink fill with plaster text. It is used for "Load sample" and for "Stop" while an answer streams.
- **Quiet:** ink-secondary text with no fill, 600 weight. On hover it gets a 6% ink wash.
- **Link button (rail):** rail-ink text with a translucent underline that becomes solid on hover.
- **Focus:** a 2px ink outline with a 2px offset on the wall, and an ochre outline on the rail.

### Evidence Label (signature)
A white wall label for each retrieved passage.
- **Anatomy:** an accession line in mono (rank `01 · file · p. N`, tertiary ink), a 700 title, a similarity row (mono score with a 3px plaster track and an ink fill proportional to the score), and an excerpt clamped to 4 lines.
- **Stock:** white, 2px corners, 15/17/17px padding, Hung shadow, with a transparent 2px border reserved for focus.
- **Hang-in:** on mount, labels rise 6px and fade in over 220ms with `cubic-bezier(0.16, 1, 0.3, 1)`, staggered 0, 50 and 100ms. The animation plays once and holds `backwards` only, so dimming can still act.
- **Focus (signature interaction):** clicking or pressing Enter raises the label (`translateY(-2px)`, Focused shadow) with a full 2px ochre border. Its siblings dim to 0.45 opacity. The excerpt opens to the full chunk (max 300px, scrollable, edges faded by a mask) and scrolls to the verified quote or closest matched sentence, which is highlighted in Ochre Tint. Escape or a second click releases it.
- **Invitation variant:** on the empty wall the same label device presents the bundled sample handbook with a ghost "Load sample" button.

### Rail Document List
Each row shows the document name (600, 14.5px), a 4px extent bar proportional to its chunk count against the largest document (it grows from the left in 520ms), and a mono stat line (pages, chunks, seconds to index). While indexing, a 30% segment of the bar sweeps across. Failed rows are struck through with an error line in a pale red.

### Drop Zone
A 1.5px dashed rail-ink border (35% alpha) with 6px corners and 18px padding. While a file is dragged over it, the border turns ochre and the zone gets an 8% ochre wash.

### Inputs / Fields
- **Composer:** a white textarea with a 1.5px cool-grey border and 6px corners, 14/16px padding, 16px text, growing from 52px to 160px. Focus changes the border to ink with no glow. Disabled sets the background to a pale plaster.
- **Placeholder:** `placeholder` grey.

### Suggestion Rows
These are full-width white rows (4px corners, 13/16px padding, 500 weight) with a right-aligned tertiary "why" note. On hover the row gets an ink border and the hover-lift shadow.

### Claim Check (v2)
A single quiet line under the exhibit, in body-small ink-secondary: "`1/1` claim checked against the source and by a second model · confidence `0.98` (answers below `0.50` are withheld)" (the "and by a second model" clause appears only when the critic ran), with the measured values in mono. If any claims were removed, a quiet underlined "`n` removed" link expands a list of struck-through claims, each with its reason in ink-tertiary. It is never a badge or a coloured status. Citation markers in the answer render as small raised mono accession numbers (`01`) that match the evidence labels, not bracketed `[1]`. Refusal notes name the safeguard that fired.

### Evaluation Page (`#/evals`)
This is the same shell: the rail lists reports like documents (label, then a mono line with set · n · model), and the wall carries the analysis. Every figure sits on white label stock with the Hung shadow.
- **Stat tiles:** a 700 title, the v2 value at 44px/800 (proportional figures), a mono line with v2 and its interval and legacy, and a tertiary note on n.
- **Pipelines by emphasis, not hue:** v2 is gallery ink and legacy is a mid grey (`#858d85`, a mark colour only, never text). There is always a legend and direct labels. Ochre is not used for data.
- **Charts:** dot-and-interval rows (1.5px whiskers, 10px dots with a 2px white ring) and a 2px risk–coverage line with a crosshair tooltip (an ink tooltip with plaster text). Solid hairline grid in `#e6e9e5` and mono tick labels. Charts lay out in measured pixels, so text never scales with the viewBox. Each chart has a "Show as table" twin or is a table.
- **Tables:** hairline rows, mono numbers right-aligned, and the headline run underlined rather than coloured.

### Streaming and Thinking
While an answer streams, a 2px ink caret blinks in steps at 900ms. Before the first token, a "thinking" line shows a 28px plaster track with an ink segment sweeping across it.

## Do's and Don'ts

### Do:
- **Do** set the answer at exhibit scale (26px, 500) on bare plaster, and step down to 19px only for long answers.
- **Do** present retrieved evidence as white labels with a mono accession line, a 700 title, a measured similarity hairline and an excerpt.
- **Do** keep ochre to one primary action per region, the focused label and the live drop target.
- **Do** use Spline Sans Mono, with tabular numerals, for every count, score, rank and timing.
- **Do** cast only soft, ink-tinted shadows from white label stock, and let them grow with interaction.
- **Do** strip all motion under `prefers-reduced-motion`. The indexing bar then shows as a static full bar at 0.6 opacity.

### Don't:
- **Don't** use badges, pills, chips or coloured status tags. State is carried by text, weight and the label device.
- **Don't** add decorative borders or one-sided accent stripes. Hairline dividers, button strokes and the full-perimeter focus border are the only lines.
- **Don't** put answers in chat bubbles or centre the feed into a message column.
- **Don't** set prose, headings or buttons in the mono face.
- **Don't** use hard-edged or offset shadows.
- **Don't** introduce a second accent hue. Error red appears only on genuine failures.
