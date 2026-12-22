"""Invented competitions, for working on the page without a real source."""

from datetime import date, timedelta

from ..models import Competition

NAME = "Eksempeldata"


def make(today: date) -> list[Competition]:
    def sample(
        slug: str,
        title: str,
        organiser: str | None,
        prize_value: int | None,
        days_left: int | None,
    ) -> Competition:
        return Competition(
            title=title,
            url=f"https://example.com/{slug}",
            source=NAME,
            organiser=organiser,
            prize_value=prize_value,
            deadline=None if days_left is None else today + timedelta(days=days_left),
            sample=True,
        )

    return [
        sample("autostol", "Vind en autostol", "Eksempelbutikken", 2499, 5),
        sample("bleer", "Vind bleer til et helt år", "Eksempel Bleer", 4000, 0),
        sample("barnevogn", "Vind en barnevogn med lift og regnslag",
               "Eksempel Barnevogne", 8999, 12),
        sample("babyalarm", "Vind en babyalarm med kamera", "Eksempel Elektronik", None, 1),
        sample("pusletaske", "Vind en pusletaske", None, 799, 30),
        sample("klapvogn", "Vind en klapvogn", "Eksempelmagasinet", 3200, None),
        sample("gravid", "Vind en gavekurv til gravide", None, None, None),
        # The two below must not show up as cards of their own.
        sample("autostol/?utm_source=nyhedsbrev", "Vind en autostol", None, None, 5),
        sample("udloebet", "Vind en højstol", "Eksempelbutikken", 1500, -1),
    ]
