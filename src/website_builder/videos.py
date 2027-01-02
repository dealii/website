# -----------------------------------------------------------------------------
#
# SPDX-License-Identifier: Apache-2.0 WITH LLVM-exception OR LGPL-2.1-or-later
# Copyright (C) 2012 - 2023 by the deal.II authors
#
# This file is part of the deal.II library.
#
# Detailed license information governing the source code and contributions
# can be found in LICENSE.md and CONTRIBUTING.md at the top level directory.
#
# -----------------------------------------------------------------------------

"""Render the page with the videos as a timeline for the front page."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from html import escape

import markdown
from markdown.extensions.toc import slugify

from .config import ROOT

_VIDEOS_PAGE = "community/videos.md"
_IMAGES = "assets/videos"
_ENTRY = re.compile(
    r"^## (?P<title>[^\n]+)\n\n"
    r"(?P<date>\w+ \d+, \d{4}) \| (?P<author>[^\n]+) \| "
    r"\[Video\]\((?P<url>https://www\.youtube-nocookie\.com/embed/(?P<id>[\w-]+)[^)]*)\)\n"
    r"(?P<text>.*?)(?=^## |\Z)",
    flags=re.MULTILINE | re.DOTALL,
)

# Sizes in rem. A width of 62rem on the front page shows six years.
_YEAR_WIDTH = 10.3
_LABEL_WIDTH = 9.0
_ROW_HEIGHT = 2.1


@dataclass
class _Video:
    title: str
    day: date
    author: str
    url: str
    id: str
    text: str


def render_video_timeline() -> str:
    """Return the HTML code of the timeline with all videos, oldest first."""
    videos = _read_videos()
    first_year = videos[0].day.year
    slides, labels, row_ends = [], [], []
    for video in videos:
        begin = _position(video.day, first_year)
        # Use the first row in which the label does not overlap the previous one.
        row = next((i for i, end in enumerate(row_ends) if end <= begin), len(row_ends))
        row_ends[row : row + 1] = [begin + _LABEL_WIDTH + 0.3]
        labels.append(
            f'<a href="community/videos/#{slugify(video.title, "-")}" '
            f'style="left:{begin:.2f}rem;top:{row * _ROW_HEIGHT:.2f}rem" '
            f'title="{escape(video.title)}"><span>{escape(video.title)}</span></a>'
        )
        slides.append(_slide(video, hidden=video is not videos[-1]))

    last_year = videos[-1].day.year
    years = "".join(
        f'<span style="left:{(year - first_year) * _YEAR_WIDTH:.2f}rem">{year}</span>'
        for year in range(first_year, last_year + 1)
    )
    width = max((last_year + 1 - first_year) * _YEAR_WIDTH, *row_ends)
    height = len(row_ends) * _ROW_HEIGHT
    return (
        '<div class="video-timeline">'
        '<div class="video-stage">'
        '<button type="button" class="video-prev" aria-label="Previous video">&#8249;</button>'
        f'<div class="video-slides">{"".join(slides)}</div>'
        '<button type="button" class="video-next" aria-label="Next video">&#8250;</button>'
        "</div>"
        '<div class="video-axis" tabindex="0" role="group" aria-label="Videos by date">'
        f'<div style="width:{width:.2f}rem">'
        f'<div class="video-labels" style="height:{height:.2f}rem">{"".join(labels)}</div>'
        f'<div class="video-years">{years}</div>'
        "</div></div></div>\n"
        '<script src="javascripts/videos.js" defer></script>'
    )


def _read_videos() -> list[_Video]:
    text = (ROOT / "docs" / _VIDEOS_PAGE).read_text(encoding="utf-8")
    videos = [
        _Video(
            title=match["title"].strip(),
            day=datetime.strptime(match["date"], "%B %d, %Y").date(),
            author=match["author"],
            url=match["url"],
            id=match["id"],
            text=match["text"].strip(),
        )
        for match in _ENTRY.finditer(text)
    ]
    if len(videos) != len(re.findall(r"^## ", text, flags=re.MULTILINE)):
        raise ValueError(f"{_VIDEOS_PAGE}: an entry has no line with date, author, and link")
    for video in videos:
        if not (ROOT / "docs" / _IMAGES / f"{video.id}.jpg").is_file():
            raise ValueError(f"{_VIDEOS_PAGE}: docs/{_IMAGES}/{video.id}.jpg is missing")
    return sorted(videos, key=lambda video: video.day)


def _position(day: date, first_year: int) -> float:
    return (day.year - first_year + (day.timetuple().tm_yday - 1) / 366) * _YEAR_WIDTH


def _slide(video: _Video, hidden: bool) -> str:
    text = markdown.markdown(video.text)
    return (
        f'<article class="video-slide"{" hidden" if hidden else ""}>'
        f'<a class="video-play" href="{escape(video.url)}" title="Play the video from YouTube">'
        f'<img src="{_IMAGES}/{video.id}.jpg" alt="" loading="lazy" width="960" height="540">'
        "<span>Play from YouTube</span></a>"
        f'<div class="video-text"><p class="video-title">{escape(video.title)}</p>'
        f'<p class="video-date">{video.day:%B} {video.day.day}, {video.day.year} '
        f"&middot; {escape(video.author)}</p>{text}</div></article>"
    )
