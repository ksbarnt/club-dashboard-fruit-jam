# SPDX-License-Identifier: MIT
"""Renders the Schedule dashboard: every event the tracked teams are
registered for this season, one table per program, ordered by start
date -- mirrors club-dashboard-web's Schedule view. Each event gets a
header row (name + date range) followed by one block per team showing
its qualification, finals and skills ranks and any awards it won there.

Laid out like the Awards view: a team that won several awards at an
event gets one row per award, with its other cells (number, name,
ranks) drawn once, vertically centered across that block, instead of
repeating per row. A team's block is the unit of pagination -- page
breaks only ever fall between teams, and the program and event headers
are reprinted at the top of a page that continues an event.
"""

import ui_theme
from ui_format import format_finals
from ui_pagination import SectionPager
from ui_widgets import fit_text, font_row_height, make_label, make_rect

_TABLES = (("IQ", "VIQRC"), ("V5", "V5RC"))

# (label, x) -- Awards runs from its x to the right edge of the screen.
_COLUMNS = (
    ("Team", 10),
    ("Name", 70),
    ("Qual", 210),
    ("Finals", 260),
    ("Skills", 320),
    ("Awards", 380),
)
_AWARD_COL_X = _COLUMNS[-1][1]

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _parse_date(value):
    """(year, month, day) from an ISO-8601 string, or None. The date part
    is taken as written (the event's own local date), not converted."""
    if not value or len(value) < 10:
        return None
    try:
        return int(value[0:4]), int(value[5:7]), int(value[8:10])
    except ValueError:
        return None


def _format_date_range(start, end):
    """'Nov 15, 2026', 'Nov 15 - 16, 2026', 'Nov 30 - Dec 1, 2026' or
    'Dec 30, 2026 - Jan 2, 2027'."""
    s = _parse_date(start)
    if s is None:
        return ""
    e = _parse_date(end)
    s_month = _MONTHS[s[1] - 1]
    if e is None or e == s:
        return "%s %d, %d" % (s_month, s[2], s[0])
    e_month = _MONTHS[e[1] - 1]
    if e[0] != s[0]:
        return "%s %d, %d - %s %d, %d" % (s_month, s[2], s[0], e_month, e[2], e[0])
    if e[1] != s[1]:
        return "%s %d - %s %d, %d" % (s_month, s[2], e_month, e[2], e[0])
    return "%s %d - %d, %d" % (s_month, s[2], e[2], e[0])


def _value(value):
    return "--" if value is None else str(value)


def build_header(group, font, width):
    """Column labels for the fixed (non-scrolling) header bar."""
    row_h = font_row_height(font)
    for label_text, x in _COLUMNS:
        group.append(make_label(font, label_text, ui_theme.TEXT_SECONDARY, x, row_h // 2))


def build(data, font, width, viewport_height):
    row_h = font_row_height(font)
    pager = SectionPager(viewport_height)
    award_col_width = width - _AWARD_COL_X - 10
    col_widths = [
        _COLUMNS[i + 1][1] - _COLUMNS[i][1] - 6 for i in range(len(_COLUMNS) - 1)
    ]

    for table_key, program in _TABLES:
        events = data.get(table_key) or []
        if not events:
            continue
        accent = ui_theme.PROGRAM_ACCENT.get(program, ui_theme.TEXT_PRIMARY)

        def draw_program_header(group, y, program=program, accent=accent):
            group.append(make_rect(width, row_h, ui_theme.GROUP_HEADER_BG, 0, y))
            group.append(make_label(font, program, accent, 10, y + row_h // 2))

        pager.set_header(0, draw_program_header, row_h)

        for event in events:
            dates = _format_date_range(event.get("start"), event.get("end"))
            dates_width = len(dates) * font.get_bounding_box()[0]
            name = fit_text(
                event.get("eventName") or "(unnamed event)", font, width - 30 - dates_width
            )

            def draw_event_header(group, y, name=name, dates=dates):
                group.append(make_rect(width, row_h, ui_theme.GROUP_HEADER_BG, 0, y))
                group.append(make_label(font, name, ui_theme.TEXT_PRIMARY, 10, y + row_h // 2))
                group.append(
                    make_label(
                        font,
                        dates,
                        ui_theme.TEXT_SECONDARY,
                        width - 10,
                        y + row_h // 2,
                        anchor_point=(1.0, 0.5),
                    )
                )

            pager.set_header(1, draw_event_header, row_h)

            for team in event.get("teams") or []:
                cells = [
                    fit_text(v, font, w)
                    for v, w in zip(
                        (
                            team.get("number") or "",
                            team.get("name") or "",
                            _value(team.get("qualRank")),
                            format_finals(team.get("finals")),
                            _value(team.get("skillsRank")),
                        ),
                        col_widths,
                    )
                ]
                awards = [fit_text(a, font, award_col_width) for a in team.get("awards") or []]
                block_h = max(1, len(awards)) * row_h

                def draw_team(group, y, cells=cells, awards=awards, block_h=block_h, accent=accent):
                    # Merged cells: everything but Awards is centered
                    # across the team's (possibly multi-row) block.
                    center_y = y + block_h // 2
                    for i, value in enumerate(cells):
                        color = accent if i == 0 else ui_theme.TEXT_PRIMARY
                        group.append(make_label(font, value, color, _COLUMNS[i][1], center_y))
                    if awards:
                        for n, title in enumerate(awards):
                            group.append(
                                make_label(
                                    font,
                                    title,
                                    ui_theme.TEXT_PRIMARY,
                                    _AWARD_COL_X,
                                    y + n * row_h + row_h // 2,
                                )
                            )
                    else:
                        group.append(
                            make_label(font, "--", ui_theme.TEXT_MUTED, _AWARD_COL_X, center_y)
                        )
                    group.append(make_rect(width, 1, ui_theme.GROUP_HEADER_BG, 0, y + block_h))

                pager.add_row(draw_team, block_h + 1)

    if not pager.has_content():
        message = (
            "No teams configured on club-dashboard-web yet."
            if data.get("teamsConfigured") is False
            else "No events found for tracked teams this season."
        )
        pager.add_row(
            lambda g, y: g.append(
                make_label(font, message, ui_theme.TEXT_MUTED, 10, y + row_h // 2)
            ),
            row_h,
        )

    return pager.pages()
