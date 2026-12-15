// Minimal, safe Markdown for LLM answers: paragraphs, bullet and numbered
// lists, **bold**, *italic* and `code`. Builds React elements, never raw HTML.

function cleanup(text) {
  return (
    text
      // gpt-oss sometimes cites as 【file.md】 — render as a plain parenthetical
      .replace(/【([^】]+)】/g, " ($1)")
      // narrow no-break spaces read as gaps in Archivo
      .replace(/[  ]/g, " ")
  );
}

function inline(text, keyPrefix) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|\s?\[\d{1,2}\])/g);
  return parts.map((part, i) => {
    const key = `${keyPrefix}-${i}`;
    // v2 citation marker "[2]": points at evidence label 02
    const cite = part.match(/^\s?\[(\d{1,2})\]$/);
    if (cite)
      return (
        <span key={key} className="cite mono" title={`Evidence ${cite[1].padStart(2, "0")}`}>
          {cite[1].padStart(2, "0")}
        </span>
      );
    if (/^\*\*[^*]+\*\*$/.test(part)) return <strong key={key}>{part.slice(2, -2)}</strong>;
    if (/^`[^`]+`$/.test(part)) return <code key={key}>{part.slice(1, -1)}</code>;
    if (/^\*[^*\s][^*]*\*$/.test(part)) return <em key={key}>{part.slice(1, -1)}</em>;
    return part;
  });
}

function toBlocks(text) {
  const blocks = [];
  for (const raw of cleanup(text).split("\n")) {
    const line = raw.trimEnd();
    if (/^\s*\|?\s*:?-{3,}/.test(line)) continue; // table separator row
    const bullet = line.match(/^\s*[-*•]\s+(.*)$/);
    const numbered = line.match(/^\s*\d+[.)]\s+(.*)$/);
    const tableRow = line.trim().startsWith("|") ? line.split("|").map((c) => c.trim()).filter(Boolean).join(" · ") : null;
    const last = blocks[blocks.length - 1];

    if (bullet || numbered) {
      const type = bullet ? "ul" : "ol";
      const item = (bullet || numbered)[1];
      if (last && last.type === type) last.items.push(item);
      else blocks.push({ type, items: [item] });
    } else if (tableRow) {
      blocks.push({ type: "p", text: tableRow });
    } else if (line.trim() === "") {
      blocks.push({ type: "break" });
    } else if (last && last.type === "p" && !last.closed) {
      last.text += " " + line.trim();
    } else {
      blocks.push({ type: "p", text: line.trim() });
    }
    if (line.trim() === "" && last) last.closed = true;
  }
  const out = blocks.filter((b) => b.type !== "break");
  // A one-item list is just a sentence: don't hang a lone bullet at exhibit scale.
  return out.map((b) => (b.type !== "p" && b.items.length === 1 ? { type: "p", text: b.items[0] } : b));
}

export default function Markdown({ text, children }) {
  const blocks = toBlocks(text || "");
  return (
    <>
      {blocks.map((b, i) => {
        const isLast = i === blocks.length - 1;
        if (b.type === "ul" || b.type === "ol") {
          const List = b.type;
          return (
            <List key={i}>
              {b.items.map((item, j) => (
                <li key={j}>
                  {inline(item, `${i}-${j}`)}
                  {isLast && j === b.items.length - 1 && children}
                </li>
              ))}
            </List>
          );
        }
        return (
          <p key={i}>
            {inline(b.text, `${i}`)}
            {isLast && children}
          </p>
        );
      })}
      {blocks.length === 0 && children}
    </>
  );
}
