// Small, safe Markdown renderer: it only creates React elements, never raw HTML.
function inline(text) {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`|https?:\/\/[^\s)]+)/g).map((part, i) => {
    if (/^\*\*[^*]+\*\*$/.test(part)) return <strong key={i}>{part.slice(2, -2)}</strong>;
    if (/^`[^`]+`$/.test(part)) return <code key={i}>{part.slice(1, -1)}</code>;
    if (/^https?:\/\//.test(part)) return <a key={i} href={part} target="_blank" rel="noreferrer">{part}</a>;
    return part;
  });
}

export default function Markdown({ text }) {
  const blocks = [];
  let list = null;
  let code = null;
  for (const line of text.split("\n")) {
    if (line.trim().startsWith("```")) {
      if (code) { blocks.push({ type: "code", lines: code }); code = null; } else { code = []; list = null; }
      continue;
    }
    if (code) { code.push(line); continue; }
    const bullet = line.match(/^\s*[-*•]\s+(.*)/);
    const number = line.match(/^\s*(\d+)[.)]\s+(.*)/);
    if (bullet || number) {
      const type = bullet ? "ul" : "ol";
      if (list?.type !== type) {
        list = { type, start: number ? Number(number[1]) : undefined, items: [] };
        blocks.push(list);
      }
      list.items.push(bullet ? bullet[1] : number[2]);
      continue;
    }
    list = null;
    const heading = line.match(/^#{1,4}\s+(.*)/);
    if (heading) blocks.push({ type: "h", text: heading[1] });
    else if (line.trim()) blocks.push({ type: "p", text: line.trim() });
  }
  if (code) blocks.push({ type: "code", lines: code });

  return blocks.map((block, i) => {
    if (block.type === "code") return <pre key={i}><code>{block.lines.join("\n")}</code></pre>;
    if (block.type === "h") return <h4 key={i}>{inline(block.text)}</h4>;
    if (block.type === "p") return <p key={i}>{inline(block.text)}</p>;
    const List = block.type;
    return <List key={i} start={block.start}>{block.items.map((item, n) => <li key={n}>{inline(item)}</li>)}</List>;
  });
}
