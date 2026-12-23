import type { FlagItem } from "./types";

export interface HighlightSegment {
  text: string;
  highlighted: boolean;
}

interface Range {
  start: number;
  end: number;
}

function mergeRanges(ranges: Range[]): Range[] {
  if (ranges.length === 0) {
    return [];
  }
  const sorted = [...ranges].sort((a, b) => a.start - b.start || b.end - a.end);
  const merged: Range[] = [sorted[0]];

  for (let i = 1; i < sorted.length; i += 1) {
    const current = sorted[i];
    const last = merged[merged.length - 1];
    if (current.start <= last.end) {
      last.end = Math.max(last.end, current.end);
    } else {
      merged.push({ start: current.start, end: current.end });
    }
  }
  return merged;
}

export function buildHighlightSegments(
  sourceText: string,
  flags: FlagItem[],
): HighlightSegment[] {
  if (!sourceText) {
    return [];
  }

  const lowerSource = sourceText.toLowerCase();
  const ranges: Range[] = [];

  for (const flag of flags) {
    const needle = flag.evidence.trim().toLowerCase();
    if (!needle) {
      continue;
    }

    let searchFrom = 0;
    while (searchFrom < lowerSource.length) {
      const idx = lowerSource.indexOf(needle, searchFrom);
      if (idx === -1) {
        break;
      }
      ranges.push({ start: idx, end: idx + needle.length });
      searchFrom = idx + needle.length;
    }
  }

  const merged = mergeRanges(ranges);
  if (merged.length === 0) {
    return [{ text: sourceText, highlighted: false }];
  }

  const segments: HighlightSegment[] = [];
  let cursor = 0;

  for (const range of merged) {
    if (range.start > cursor) {
      segments.push({
        text: sourceText.slice(cursor, range.start),
        highlighted: false,
      });
    }
    segments.push({
      text: sourceText.slice(range.start, range.end),
      highlighted: true,
    });
    cursor = range.end;
  }

  if (cursor < sourceText.length) {
    segments.push({
      text: sourceText.slice(cursor),
      highlighted: false,
    });
  }

  return segments;
}
