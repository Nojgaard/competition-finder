"""Render the page."""

from collections.abc import Iterable
from datetime import date

from jinja2 import Environment, PackageLoader, StrictUndefined

from .models import Competition

_WEEKDAYS = ("mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag")
_MONTHS = (
    "januar", "februar", "marts", "april", "maj", "juni",
    "juli", "august", "september", "oktober", "november", "december",
)


def format_date(value: date) -> str:
    return f"{_WEEKDAYS[value.weekday()]} {value.day}. {_MONTHS[value.month - 1]}"


def format_kroner(value: int) -> str:
    return f"{value:,}".replace(",", ".") + " kr."


def render(competitions: Iterable[Competition], today: date) -> str:
    """Render the competitions in the order given."""
    competitions = list(competitions)
    environment = Environment(
        loader=PackageLoader(__package__),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    environment.filters["date"] = format_date
    environment.filters["kroner"] = format_kroner
    return environment.get_template("page.html").render(
        competitions=competitions,
        has_samples=any(c.sample for c in competitions),
        today=today,
    )
