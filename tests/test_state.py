from student.tools.state import filter_unsent, mark_sent


def _listing(title="SOC Analyst Intern", company="Acme Corp", url="https://example.com/job/1"):
    return {"title": title, "company": company, "url": url}


def test_unsent_listing_passes_filter(tmp_path):
    db_path = tmp_path / "state.db"
    listing = _listing()
    assert filter_unsent([listing], db_path) == [listing]


def test_marked_listing_is_filtered_out_on_next_run(tmp_path):
    db_path = tmp_path / "state.db"
    listing = _listing()

    mark_sent([listing], db_path)

    assert filter_unsent([listing], db_path) == []


def test_filter_is_per_listing_not_all_or_nothing(tmp_path):
    db_path = tmp_path / "state.db"
    seen = _listing(title="SOC Analyst Intern")
    new = _listing(title="Pentest Intern", url="https://example.com/job/2")

    mark_sent([seen], db_path)

    assert filter_unsent([seen, new], db_path) == [new]


def test_mark_sent_is_idempotent(tmp_path):
    db_path = tmp_path / "state.db"
    listing = _listing()

    mark_sent([listing], db_path)
    mark_sent([listing], db_path)  # should not raise or duplicate

    assert filter_unsent([listing], db_path) == []


def test_different_url_is_a_different_listing_even_with_same_title_and_company(tmp_path):
    db_path = tmp_path / "state.db"
    a = _listing(url="https://example.com/job/a")
    b = _listing(url="https://example.com/job/b")

    mark_sent([a], db_path)

    assert filter_unsent([a, b], db_path) == [b]
