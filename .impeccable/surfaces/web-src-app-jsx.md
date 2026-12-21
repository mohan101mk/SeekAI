---
version: 1
slug: "web-src-app-jsx"
primary_target: "web/src/App.jsx"
related_targets: ["web/src/styles.css"]
---

# SeekAI web app — chat with documents

Scope: the single-page React app in `web/` (upload, document list, streamed Q&A, evidence). Mode: Operate.
Audience: people verifying answers from their own documents, and technical viewers watching a live demo who want the pipeline evidence on demand.
Task: upload documents → ask → read the grounded answer → open the evidence → see honest refusal when nothing qualifies.
Constraints: standard web controls; answer leads, internals one interaction away; no invented claims; every state (empty, uploading, indexing error, streaming, refusal, API offline) legible on a shared screen.

## Direction contract

THESIS: Each answer is shown as the exhibit, and its evidence hangs beneath it as white wall labels with accession lines. This refuses the category default of a centred bubble column with grey source chips.

OWN-WORLD: Gallery-green painted rail (#1F3B33) beside a cool plaster wall (#E4E7E2). Evidence and inputs sit on pure white label stock, with ink #16181A. Ochre (#D9A21B) is reserved for the primary action and the focused evidence label only. Archivo carries all text; Spline Sans Mono appears only on measured values (accession lines, scores, milliseconds). Hierarchy comes from scale and weight; no badges, no decorative borders, no one-sided bars.

STORY: The visitor drops in a document and sees its extent as a bar proportional to its chunk count. They ask, and the answer streams at exhibit scale. Opening the evidence hangs ranked labels (file, section/page, similarity as a measured hairline, excerpt), and focusing one dims the rest. When nothing clears the cut-off, the refusal is a designed, calm state that says the LLM was not called.

FIRST VIEWPORT: A 288px green rail on the left holds the wordmark and tagline, the upload drop zone with an ochre "Upload documents" button, the document list with proportional bars and mono stats, and a retention note with "Clear documents" at the foot. On the right, a top bar carries the page title and a mono line with the session, active retrieval mode, context size and configured similarity cut-off. The feed shows the question caption, the answer at about 26px weight 500, a row of white evidence labels, and a mono timing line. The composer is pinned at the bottom: a white input and an ochre "Ask" button. With no documents, the feed invites uploading or loading the bundled sample handbook.

FORM: Grounded candidate 3 of 7 (museum wall labels and provenance records); seed:4bed2776f1c9e0ed. Signature interaction: focusing an evidence label raises it with a full ochre outline and dims its siblings. Motion grammar: labels hang in once with a short staggered rise (opacity plus 6px, 220ms, exponential ease-out) when the answer finishes; streaming text shows a thin ink caret; reduced motion removes both.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
