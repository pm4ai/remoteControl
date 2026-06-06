from __future__ import annotations

import re

from app.models import Intent, IntentType


def parse_intent(text: str) -> Intent:
    normalized = " ".join(text.strip().split())
    if not normalized:
        raise ValueError("Unsupported instruction: empty command")

    if _looks_like_video_command(normalized):
        return Intent(
            type=IntentType.VIDEO_SEARCH_PLAY,
            raw_text=normalized,
            movie_query=_extract_movie_query(normalized),
        )

    if "腾讯会议" in normalized and any(word in normalized for word in ("加入", "入会", "参加")):
        meeting_id = _extract_meeting_id(normalized)
        if not meeting_id:
            raise ValueError("Unsupported instruction: joining a meeting requires a meeting ID")
        return Intent(
            type=IntentType.MEETING_JOIN,
            raw_text=normalized,
            meeting_id=meeting_id,
        )

    if "腾讯会议" in normalized and any(word in normalized for word in ("创建", "发起", "新建", "开")):
        return Intent(type=IntentType.MEETING_CREATE, raw_text=normalized)

    raise ValueError("Unsupported instruction: only QQLIVE video search/play and Tencent Meeting create/join are supported")


def _looks_like_video_command(text: str) -> bool:
    has_video_app_hint = any(word in text for word in ("腾讯视频", "QQLIVE", "qqlive", "视频"))
    has_movie_hint = "电影" in text
    has_action = any(word in text for word in ("搜索", "找", "播放", "看"))
    has_direct_title = re.search(r"(?:搜索|找|播放|看)\s*[^，。,.、\s]+", text) is not None
    return has_action and (has_video_app_hint or has_movie_hint or has_direct_title)


def _extract_movie_query(text: str) -> str:
    match = re.search(r"电影\s*([^，。,.、\s]+)", text)
    if match:
        candidate = _clean_movie_query(match.group(1))
        if candidate and candidate not in {"并", "相关视频"}:
            return candidate
    match = re.search(r"(?:搜索|找|播放|看)\s*([^，。,.、\s]+)", text)
    if match:
        candidate = re.sub(r"^(?:一部|一个)?(?:热门)?电影", "", match.group(1))
        candidate = _clean_movie_query(candidate)
        if candidate:
            return candidate
    return "热门电影"


def _clean_movie_query(candidate: str) -> str:
    candidate = re.sub(r"(?:并)?(?:全屏)?(?:播放|观看|看)(?:相关视频)?$", "", candidate)
    candidate = re.sub(r"(?:并)?全屏$", "", candidate)
    candidate = re.sub(r"(?:并)?(?:播放|观看|看).*$", "", candidate)
    return candidate.strip()


def _extract_meeting_id(text: str) -> str:
    digits = re.findall(r"\d+", text)
    return "".join(digits)
