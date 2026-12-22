from datetime import date

import pytest

from competition_finder import __main__ as cli
from competition_finder import store
from competition_finder.models import Competition
from competition_finder.pipeline import merge
from competition_finder.sources import SourceError, fetch_all


class FakeSource:
    NAME = "fake.example"

    def __init__(self, competitions, required=True, error=None):
        self.competitions = competitions
        self.REQUIRED = required
        self.error = error

    def fetch(self):
        if self.error:
            raise self.error
        return self.competitions


REAL = Competition(title="Vind bløde bleer", url="https://a.example/1", source="fake.example")


@pytest.fixture
def run(tmp_path, monkeypatch):
    def run(*args, sources=()):
        monkeypatch.setattr(cli, "SOURCES", list(sources))
        return cli.main(
            [*args, "--state", str(tmp_path / "state.json"), "--output", str(tmp_path / "index.html")]
        )

    return run


def test_state_survives_saving_and_loading(tmp_path):
    competitions = merge([], [REAL], date(2027, 1, 10))
    store.save(tmp_path / "state.json", competitions)
    assert store.load(tmp_path / "state.json") == competitions


def test_missing_state_is_empty_but_corrupt_state_is_an_error(tmp_path):
    path = tmp_path / "state.json"
    assert store.load(path) == []
    path.write_text("{oops")
    with pytest.raises(ValueError):
        store.load(path)


def test_a_source_with_no_results_fails_even_when_others_deliver():
    with pytest.raises(SourceError, match="fake.example"):
        fetch_all([FakeSource([REAL]), FakeSource([])])


def test_a_source_that_is_not_required_may_find_nothing():
    assert fetch_all([FakeSource([REAL]), FakeSource([], required=False)]) == ([REAL], [])


def test_a_required_source_that_fails_stops_the_run(run, tmp_path):
    assert run(sources=[FakeSource([], error=SourceError("down")), FakeSource([REAL])]) == 1
    assert list(tmp_path.iterdir()) == []


def test_a_failure_elsewhere_is_reported_after_writing_the_page(run, tmp_path, capsys):
    broken = FakeSource([], required=False, error=SourceError("other.example: down"))
    assert run(sources=[broken, FakeSource([REAL])]) == cli.INCOMPLETE
    assert "Vind bløde bleer" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert "other.example: down" in capsys.readouterr().err


def test_failed_run_writes_nothing(run, tmp_path):
    assert run(sources=[FakeSource([])]) == 1
    assert run(sources=[]) == 1
    assert list(tmp_path.iterdir()) == []


def test_successful_run_writes_page_and_state(run, tmp_path):
    assert run(sources=[FakeSource([REAL])]) == 0
    assert "Vind bløde bleer" in (tmp_path / "index.html").read_text(encoding="utf-8")
    assert len(store.load(tmp_path / "state.json")) == 1


def test_sample_run_leaves_state_alone(run, tmp_path):
    assert run("--sample") == 0
    assert not (tmp_path / "state.json").exists()
