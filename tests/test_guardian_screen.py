#!/usr/bin/env python3
"""The Guardian's panel on the Card screen, in the real app against a throwaway vault.

What it holds in place: the panel names the family member from the card, offers the week
as a download for the patient to send, and says what to add when there is nobody to send
it to - and it never offers a button that sends anything itself.

Run with  python3 tests/test_guardian_screen.py
"""
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "medvault"))
sys.path.insert(0, str(ROOT / "tests"))

from test_bill_screen import _app, _shown, offline_vault   # noqa: E402


def _give_contact(con, who):
    import db
    db.save_profile(con, who["id"], {"emergency_name": "Sarah Russo",
                                     "emergency_relation": "daughter",
                                     "emergency_phone": "+1 212 555 0123"})


def test_the_panel_names_the_family_member_and_offers_the_week():
    with offline_vault() as (con, alice, _):
        _give_contact(con, alice)
        at = _app(alice)
        assert not at.exception, [e.value for e in at.exception]
        assert _shown(at, "This week, for your family")
        assert _shown(at, "A weekly update for Sarah Russo (daughter)")
        labels = [b.label for b in at.get("download_button")]
        assert "Download the update for Sarah" in labels, labels


def test_without_a_contact_it_says_what_to_add():
    with offline_vault() as (_, alice, _):
        at = _app(alice)
        assert not at.exception, [e.value for e in at.exception]
        assert _shown(at, "Add an emergency contact to your card above")
        assert "Download this week's update" in [b.label for b in at.get("download_button")]


def test_nothing_on_the_panel_sends_on_the_patients_behalf():
    with offline_vault() as (con, alice, _):
        _give_contact(con, alice)
        at = _app(alice)
        assert not any("send" in b.label.lower() for b in at.button), [b.label for b in at.button]


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print(f"  pass · {name}"); n += 1
    print(f"{n} passed")
