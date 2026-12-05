"""Match a stale online track against the currently enabled provider.

Source switches leave source-specific GUIDs (for example ``online:lx:kg:...``)
in play history, favorites and playlists.  When the old provider is disabled,
the proxy can look the recording up on the active provider and redirect
playback to the fresh GUID instead of returning 404.

The matching stays deliberately conservative: exact normalized title, then
artist (when both sides provide one), with duration only as a tie-breaker.
"""
from __future__ import annotations

import re
from typing import Any

_TITLE_KEY_RE = re.compile(r"[\s\W_]+", re.UNICODE)
_ARTIST_SPLIT_RE = re.compile(r"[\s,，、/&;；]+", re.UNICODE)


def match_key(value: Any) -> str:
    return _TITLE_KEY_RE.sub("", str(value or "").casefold())


def artist_keys(value: Any) -> set[str]:
    return {part for part in _ARTIST_SPLIT_RE.split(str(value or "").casefold()) if part}


def _title(item: dict) -> str:
    return str(item.get("title") or item.get("name") or item.get("song_name") or "")


def _artist(item: dict) -> str:
    artist = item.get("artist") or item.get("singer") or item.get("singers") or ""
    if isinstance(artist, list):
        return " / ".join(
            str(part.get("name") or "") if isinstance(part, dict) else str(part)
            for part in artist
        )
    if isinstance(artist, dict):
        return str(artist.get("name") or "")
    return str(artist)


def _duration(item: dict) -> float:
    try:
        return float(item.get("duration_s") or 0)
    except (TypeError, ValueError):
        return 0.0


def pick_fallback_candidate(
    title: str,
    artist: str,
    duration_s: float,
    candidates: list[dict] | None,
) -> dict | None:
    """Return the best same-recording candidate, or None when unsure."""
    want_title = match_key(title)
    if not want_title:
        return None
    want_artists = artist_keys(artist)
    try:
        want_duration = float(duration_s or 0)
    except (TypeError, ValueError):
        want_duration = 0.0

    scored: list[tuple[int, float, int, dict]] = []
    for index, item in enumerate(candidates or []):
        if not isinstance(item, dict):
            continue
        if match_key(_title(item)) != want_title:
            continue
        have_artists = artist_keys(_artist(item))
        if want_artists and have_artists:
            if not (want_artists & have_artists):
                continue
            artist_rank = 0
        else:
            # Missing artist metadata is acceptable only as a weaker match.
            artist_rank = 1

        have_duration = _duration(item)
        if want_duration > 0 and have_duration > 0:
            duration_diff = abs(have_duration - want_duration)
        else:
            duration_diff = 999.0
        scored.append((artist_rank, duration_diff, index, item))

    if not scored:
        return None
    scored.sort(key=lambda row: (row[0], row[1], row[2]))
    return scored[0][3]
