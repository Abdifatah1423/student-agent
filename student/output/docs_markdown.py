from __future__ import annotations

import re
from dataclasses import dataclass, field

# Converts the agent's markdown into Google Docs batchUpdate requests: one
# insertText with the markdown syntax stripped out, followed by style requests
# (headings, bold, links, inline code, bullet/numbered lists) over the right
# index ranges. Pure Python with no Google imports, so it's unit-testable.
#
# Docs indexes text in UTF-16 code units, not Python characters - an emoji or
# other astral-plane character counts as 2. _u16len handles that.

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_BULLET = re.compile(r"^(\s*)[-*+]\s+(.*)$")
_NUMBERED = re.compile(r"^(\s*)\d+[.)]\s+(.*)$")
_RULE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
_FENCE = re.compile(r"^\s*```")
# bare URLs stop before trailing sentence punctuation, so "see https://x.org." links just the URL
_INLINE = re.compile(
    r"\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)|`([^`]+)`|(https?://[^\s<>()\[\]]*[^\s<>()\[\].,;:!?'\"])"
)

_BULLET_PRESET = "BULLET_DISC_CIRCLE_SQUARE"
_NUMBERED_PRESET = "NUMBERED_DECIMAL_ALPHA_ROMAN"
_MONOSPACE = {"weightedFontFamily": {"fontFamily": "Courier New"}}


def _u16len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


@dataclass
class _Builder:
    start: int
    text: list[str] = field(default_factory=list)
    cursor: int = 0
    styles: list[dict] = field(default_factory=list)
    paragraph_styles: list[dict] = field(default_factory=list)
    # (start, end, preset) per contiguous list run; nesting is via leading tabs
    lists: list[tuple[int, int, str]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cursor = self.start

    def _append(self, chunk: str) -> tuple[int, int]:
        begin = self.cursor
        self.text.append(chunk)
        self.cursor += _u16len(chunk)
        return begin, self.cursor

    def _text_style(self, begin: int, end: int, style: dict, fields: str) -> None:
        if end > begin:
            self.styles.append({
                "updateTextStyle": {
                    "range": {"startIndex": begin, "endIndex": end},
                    "textStyle": style,
                    "fields": fields,
                }
            })

    def inline(self, line: str) -> None:
        pos = 0
        for match in _INLINE.finditer(line):
            self._append(line[pos:match.start()])
            bold, link_text, url, code, bare_url = match.groups()
            if bold is not None:
                self._text_style(*self._append(bold), {"bold": True}, "bold")
            elif link_text is not None:
                self._text_style(*self._append(link_text), {"link": {"url": url}}, "link")
            elif code is not None:
                self._text_style(*self._append(code), _MONOSPACE, "weightedFontFamily")
            else:
                self._text_style(*self._append(bare_url), {"link": {"url": bare_url}}, "link")
            pos = match.end()
        self._append(line[pos:])

    def paragraph(self, line: str, *, parse_inline: bool = True) -> tuple[int, int]:
        begin = self.cursor
        if parse_inline:
            self.inline(line)
        else:
            self._append(line)
        self._append("\n")
        return begin, self.cursor

    def continue_paragraph(self, line: str) -> None:
        """Fold `line` into the previous paragraph after a soft line break
        (\v in the Docs API), so a list item's continuation line stays inside
        that item instead of ending the list and restarting its numbering."""
        self.text.pop()  # the previous paragraph's trailing "\n"
        self.cursor -= 1
        self._append("\v")
        self.inline(line)
        self._append("\n")


def _is_block_start(line: str) -> bool:
    return bool(_HEADING.match(line) or _RULE.match(line) or _FENCE.match(line))


def markdown_to_docs_requests(markdown: str, *, start_index: int = 1) -> list[dict]:
    """Build the batchUpdate request list that inserts `markdown` at
    `start_index` (1 = start of a fresh doc's body) with real Docs formatting.
    Tables and anything else unrecognised fall through as plain text."""
    b = _Builder(start=start_index)
    in_code = False
    current_list: tuple[int, str] | None = None  # (run start, preset)

    def close_list() -> None:
        nonlocal current_list
        if current_list is not None:
            b.lists.append((current_list[0], b.cursor, current_list[1]))
            current_list = None

    lines = markdown.splitlines()
    for i, line in enumerate(lines):
        if current_list is not None and not _is_block_start(line):
            if not line.strip():
                # A blank line between items ("loose" list) shouldn't end the
                # list, or Docs restarts the numbering at 1 for every item.
                upcoming = next((l for l in lines[i + 1:] if l.strip()), "")
                if _BULLET.match(upcoming) or _NUMBERED.match(upcoming) or upcoming[:1].isspace():
                    continue
            elif not (_BULLET.match(line) or _NUMBERED.match(line)):
                if line[:1].isspace() or (i > 0 and lines[i - 1].strip()):
                    b.continue_paragraph(line.strip())
                    continue

        if _FENCE.match(line):
            close_list()
            in_code = not in_code
            continue
        if in_code:
            begin, end = b.paragraph(line, parse_inline=False)
            b._text_style(begin, end - 1, _MONOSPACE, "weightedFontFamily")
            continue

        list_match = _BULLET.match(line) or _NUMBERED.match(line)
        if list_match and not _RULE.match(line):
            preset = _BULLET_PRESET if _BULLET.match(line) else _NUMBERED_PRESET
            if current_list is not None and current_list[1] != preset:
                close_list()
            if current_list is None:
                current_list = (b.cursor, preset)
            indent, body = list_match.groups()
            depth = len(indent.expandtabs(4)) // 2
            b.paragraph("\t" * depth + body)
            continue

        close_list()
        heading = _HEADING.match(line)
        if heading:
            begin, end = b.paragraph(heading.group(2))
            b.paragraph_styles.append({
                "updateParagraphStyle": {
                    "range": {"startIndex": begin, "endIndex": end},
                    "paragraphStyle": {"namedStyleType": f"HEADING_{len(heading.group(1))}"},
                    "fields": "namedStyleType",
                }
            })
        elif _RULE.match(line):
            b.paragraph("")
        else:
            b.paragraph(line)
    close_list()

    text = "".join(b.text)
    if not text:
        return []

    requests: list[dict] = [{"insertText": {"location": {"index": start_index}, "text": text}}]
    requests += b.paragraph_styles
    requests += b.styles
    # createParagraphBullets deletes the leading tabs it uses for nesting, which
    # shifts every index after it - so apply list runs last-to-first, after all
    # other styling, and no earlier range is ever invalidated.
    for begin, end, preset in reversed(b.lists):
        requests.append({
            "createParagraphBullets": {
                "range": {"startIndex": begin, "endIndex": end},
                "bulletPreset": preset,
            }
        })
    return requests
