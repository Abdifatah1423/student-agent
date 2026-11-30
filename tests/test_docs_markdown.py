from student.output.docs_markdown import markdown_to_docs_requests


def _inserted_text(requests):
    return requests[0]["insertText"]["text"]


def _span(requests, kind, text, start_index=1):
    """Return the substring a request's range covers in the inserted text
    (all test strings are BMP-only, so UTF-16 indices == str indices)."""
    for req in requests:
        if kind in req:
            r = req[kind]["range"]
            yield text[r["startIndex"] - start_index:r["endIndex"] - start_index], req[kind]


def test_empty_markdown_produces_no_requests():
    assert markdown_to_docs_requests("") == []


def test_heading_markers_are_stripped_and_styled():
    reqs = markdown_to_docs_requests("# Title\n\n## Sources\nbody")
    text = _inserted_text(reqs)
    assert text == "Title\n\nSources\nbody\n"
    styles = {s: r["paragraphStyle"]["namedStyleType"] for s, r in _span(reqs, "updateParagraphStyle", text)}
    assert styles == {"Title\n": "HEADING_1", "Sources\n": "HEADING_2"}


def test_bold_link_and_code_ranges_cover_the_right_text():
    reqs = markdown_to_docs_requests("See **this** at [NIST](https://nist.gov) via `nmap`.")
    text = _inserted_text(reqs)
    assert text == "See this at NIST via nmap.\n"
    spans = {s: r["textStyle"] for s, r in _span(reqs, "updateTextStyle", text)}
    assert spans["this"] == {"bold": True}
    assert spans["NIST"] == {"link": {"url": "https://nist.gov"}}
    assert "weightedFontFamily" in spans["nmap"]


def test_list_runs_become_bullets_and_numbered_lists():
    md = "- a\n- b\n  - nested\n\n1. one\n2. two"
    reqs = markdown_to_docs_requests(md)
    text = _inserted_text(reqs)
    assert text == "a\nb\n\tnested\none\ntwo\n"
    lists = [(s, r["bulletPreset"]) for s, r in _span(reqs, "createParagraphBullets", text)]
    # applied last-to-first so tab removal never invalidates an earlier range
    assert lists == [("one\ntwo\n", "NUMBERED_DECIMAL_ALPHA_ROMAN"), ("a\nb\n\tnested\n", "BULLET_DISC_CIRCLE_SQUARE")]
    assert all("createParagraphBullets" in r for r in reqs[-2:])


def test_code_fence_is_monospace_and_not_inline_parsed():
    reqs = markdown_to_docs_requests("```\nx = **not bold**\n```")
    text = _inserted_text(reqs)
    assert text == "x = **not bold**\n"
    [(span, style)] = list(_span(reqs, "updateTextStyle", text))
    assert span == "x = **not bold**"
    assert "weightedFontFamily" in style["textStyle"]


def test_horizontal_rule_is_not_a_bullet():
    reqs = markdown_to_docs_requests("above\n---\nbelow")
    assert _inserted_text(reqs) == "above\n\nbelow\n"
    assert not any("createParagraphBullets" in r for r in reqs)


def test_indices_count_utf16_code_units():
    # the emoji is 2 UTF-16 code units, so 'bold' starts at 1 + 2 + 1 = 4
    reqs = markdown_to_docs_requests("\U0001F512 **bold**")
    [style] = [r["updateTextStyle"] for r in reqs if "updateTextStyle" in r]
    assert style["range"] == {"startIndex": 4, "endIndex": 8}


def test_bare_urls_become_links_without_trailing_punctuation():
    reqs = markdown_to_docs_requests("- Source: https://example.com/report.html.")
    text = _inserted_text(reqs)
    assert text == "Source: https://example.com/report.html.\n"
    [(span, style)] = list(_span(reqs, "updateTextStyle", text))
    assert span == "https://example.com/report.html"
    assert style["textStyle"] == {"link": {"url": "https://example.com/report.html"}}


def test_indented_continuation_stays_in_one_numbered_list():
    md = "1. **Q: one?**\n   A: first\n2. **Q: two?**\n   A: second"
    reqs = markdown_to_docs_requests(md)
    text = _inserted_text(reqs)
    assert text == "Q: one?\vA: first\nQ: two?\vA: second\n"
    lists = [s for s, _ in _span(reqs, "createParagraphBullets", text)]
    assert lists == [text]  # one run, so numbering continues 1, 2 instead of restarting


def test_blank_lines_between_items_keep_one_numbered_list():
    md = "1. Q: one?\nA: first\n\n2. Q: two?\nA: second\n\nAfter the list."
    reqs = markdown_to_docs_requests(md)
    text = _inserted_text(reqs)
    assert text == "Q: one?\vA: first\nQ: two?\vA: second\n\nAfter the list.\n"
    lists = [s for s, _ in _span(reqs, "createParagraphBullets", text)]
    assert lists == ["Q: one?\vA: first\nQ: two?\vA: second\n"]
