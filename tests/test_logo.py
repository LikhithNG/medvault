#!/usr/bin/env python3
"""The mark, and the stylesheet that carries it.

These are not aesthetic tests - nobody can assert that a balloon looks right. They cover the
ways this particular drawing can break silently:

  * geometry drifting outside its box, which clips the icon rather than erroring,
  * a '#' reaching a CSS data URI unescaped, which truncates the rest of the rule,
  * two copies of the mark on one page colliding on a shared id,
  * the small cut not being used where a thin line would turn to mush,
  * the name becoming an outline nobody can select or hear.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "medvault"))

import logo   # noqa: E402
import ui     # noqa: E402


def test_both_cuts_stay_inside_their_own_box():
    for cut in (logo.REGULAR, logo.SMALL):
        # Act
        left, top, right, bottom = logo.extent(cut)

        # Assert - anything outside 0..120 is drawn outside the icon and silently clipped
        assert 0 <= left and 0 <= top and right <= logo.BOX and bottom <= logo.BOX, cut


def test_the_balloon_is_wider_than_it_is_tall_and_its_tail_hangs_below():
    x, y, w, h, _ = logo.REGULAR["body"]
    tip = logo.REGULAR["tail"][1]
    assert w > h, "a speech balloon is landscape"
    assert tip[1] > y + h, "the tail has to leave the body"


def test_the_two_bars_sit_inside_the_body():
    for cut in (logo.REGULAR, logo.SMALL):
        x, y, w, h, _ = cut["body"]
        for bx, by, bw, bh in cut["bars"]:
            assert x < bx and bx + bw < x + w and y < by and by + bh < y + h, cut


def test_path_starts_at_the_top_left_corner_of_the_body():
    """The SVG and the PNG icons are only the same drawing if they share these numbers."""
    x, y, _, _, r = logo.REGULAR["body"]
    assert logo.balloon_path().startswith(f"M{x + r:g} {y:g}")
    assert logo.balloon_path().endswith("Z")


def test_data_uri_escapes_the_hash_in_a_colour():
    # Arrange - the ink mark carries #111111 and #FFFFFF
    svg = logo.mark(fill="ink")
    assert "#" in svg

    # Act
    uri = logo.data_uri(svg)

    # Assert - an unescaped '#' ends the URI and silently truncates the CSS rule
    assert "#" not in uri
    assert uri.startswith("data:image/svg+xml,")
    assert '"' not in uri


def test_marks_carry_no_ids_so_two_on_one_page_cannot_collide():
    a, b = logo.mark(uid="a"), logo.mark(uid="b")
    assert ' id="' not in a and ' id="' not in b
    assert "url(#" not in a + b + logo.tile()


def test_the_small_cut_is_used_at_rail_size_and_the_regular_one_above_it():
    small_stroke = f'stroke-width="{logo.SMALL["stroke"]:g}"'
    regular_stroke = f'stroke-width="{logo.REGULAR["stroke"]:g}"'
    assert small_stroke in logo.mark(size=logo.SMALL_AT)
    assert regular_stroke in logo.mark(size=logo.SMALL_AT + 1)


def test_the_white_and_mono_marks_let_the_surface_show_through():
    assert 'fill="none"' in logo.mark(fill="white") and "#FFFFFF" in logo.mark(fill="white")
    assert 'fill="none"' in logo.mark(fill="mono") and "currentColor" in logo.mark(fill="mono")


def test_wordmark_keeps_the_name_as_real_text():
    """An outlined wordmark would not be selectable or read aloud."""
    assert ">Tallyguard<" in logo.wordmark()


def test_stylesheet_has_no_unreplaced_placeholders():
    """CSS fails silently: a leftover __ICONS__ is just an invalid rule nobody sees."""
    assert "__" not in ui.CSS
    assert ui.CSS.count("<style>") == 1 and ui.CSS.count("</style>") == 1


def test_the_rail_names_the_brand():
    assert 'content:"Tallyguard"' in ui.CSS


def test_the_theme_stylesheet_is_whole():
    """The theme splices in its fonts; a leftover placeholder is a dead rule."""
    import theme_ink
    assert "__" not in theme_ink.CSS
    assert theme_ink.CSS.count("<style>") == 1 and theme_ink.CSS.count("</style>") == 1
    assert "Dela+Gothic+One" in theme_ink.CSS and "Atkinson+Hyperlegible" in theme_ink.CSS


def test_inside_the_app_the_brand_is_quiet():
    """The comic voice belongs on the website and in the posts. Inside the app a family is
    dealing with an illness, so the theme keeps the ink, the logo and the legible type and
    drops the screentone, the hard offset shadows, the balloon font and the shouting
    balloons. Dela Gothic One is kept for the wordmark only."""
    import re
    import theme_ink
    css = theme_ink.CSS
    assert "radial-gradient(#" not in css, "screentone dots"
    assert not re.search(r"\b\d+px \d+px 0 #", css), "hard offset shadow"
    assert "Shantell" not in css
    assert "data:image/svg+xml" not in css, "a balloon drawn into a bill verdict"
    display = [m.group(0) for m in re.finditer(r"[^{}]*\{[^}]*var\(--logo\)[^}]*\}", css)]
    assert display and all(".mvname" in r or "tablist" in r for r in display), display


def test_the_shout_is_its_own_drawing_and_escapes_cleanly():
    shout = logo.shout()
    assert 'aria-label="No record"' in shout and "<polygon" in shout
    assert "#" not in logo.data_uri(shout)


def test_every_navigation_position_gets_an_icon():
    """Six for a patient, two for a clinician."""
    for count in (6, 2):
        for i in range(1, count + 1):
            assert f'[role="tab"]:nth-child({i})::before' in ui.CSS


def test_the_navigation_is_found_by_role_not_by_streamlit_internals():
    """The bar was found through BaseWeb's data-baseweb="tab-list". Streamlit 1.5x+ builds
    tabs with react-aria and has no such attribute, and on the live site the rail and the
    bottom bar vanished - plain tabs across the top, no icons. Both versions set the ARIA
    roles, because a screen reader needs them, so those are what the stylesheet keys on."""
    assert 'data-baseweb="tab-list"' not in ui.CSS
    assert 'data-baseweb="tab-panel"' not in ui.CSS
    assert '[role="tablist"]' in ui.CSS and '[role="tabpanel"]' in ui.CSS


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print(f"  pass · {name}"); n += 1
    print(f"{n} passed")
