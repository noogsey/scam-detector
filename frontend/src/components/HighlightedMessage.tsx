import type { ReactNode } from "react";

interface Range {
  start: number;
  end: number;
  kind: "flag" | "term";
}

function escapeRegex(s: string) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

// Find where each suspicious word / red-flag snippet appears in the message.
function findRanges(text: string, terms: string[], evidence: string[]): Range[] {
  const ranges: Range[] = [];
  for (const ev of evidence) {
    const i = text.toLowerCase().indexOf(ev.toLowerCase());
    if (i >= 0) ranges.push({ start: i, end: i + ev.length, kind: "flag" });
  }
  for (const term of terms) {
    // Model terms are lowercase words, possibly two words ("claim your").
    const pattern = term.split(/\s+/).map(escapeRegex).join("\\W+");
    const re = new RegExp(`\\b${pattern}\\b`, "gi");
    for (const m of text.matchAll(re)) {
      ranges.push({ start: m.index!, end: m.index! + m[0].length, kind: "term" });
    }
  }
  // Earlier first; red flags win when two highlights overlap.
  ranges.sort((a, b) => a.start - b.start || (a.kind === "flag" ? -1 : 1));
  const merged: Range[] = [];
  for (const r of ranges) {
    const last = merged[merged.length - 1];
    if (!last || r.start >= last.end) merged.push(r);
  }
  return merged;
}

export function HighlightedMessage({
  text,
  terms,
  evidence,
}: {
  text: string;
  terms: string[];
  evidence: string[];
}) {
  const parts: ReactNode[] = [];
  let pos = 0;
  for (const r of findRanges(text, terms, evidence)) {
    if (r.start > pos) parts.push(text.slice(pos, r.start));
    parts.push(
      <mark key={r.start} className={r.kind}>
        {text.slice(r.start, r.end)}
      </mark>,
    );
    pos = r.end;
  }
  parts.push(text.slice(pos));
  return <blockquote className="message-preview">{parts}</blockquote>;
}
