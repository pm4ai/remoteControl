import pytest

from app.intent import parse_intent
from app.models import IntentType


def test_parse_video_search_with_movie_name():
    intent = parse_intent("搜索热门电影哪吒并播放相关视频")

    assert intent.type == IntentType.VIDEO_SEARCH_PLAY
    assert intent.movie_query == "哪吒"


def test_parse_play_movie_title_directly():
    intent = parse_intent("播放阿甘正传")

    assert intent.type == IntentType.VIDEO_SEARCH_PLAY
    assert intent.movie_query == "阿甘正传"


def test_parse_video_search_strips_fullscreen_action():
    intent = parse_intent("搜索阿甘正传并全屏播放")

    assert intent.type == IntentType.VIDEO_SEARCH_PLAY
    assert intent.movie_query == "阿甘正传"


def test_parse_video_search_without_movie_name_uses_hot_movie():
    intent = parse_intent("搜索一部热门电影并播放相关视频")

    assert intent.type == IntentType.VIDEO_SEARCH_PLAY
    assert intent.movie_query == "热门电影"


def test_parse_create_tencent_meeting():
    intent = parse_intent("创建一个腾讯会议")

    assert intent.type == IntentType.MEETING_CREATE


def test_parse_join_tencent_meeting_with_id():
    intent = parse_intent("加入腾讯会议 123 456 789")

    assert intent.type == IntentType.MEETING_JOIN
    assert intent.meeting_id == "123456789"


def test_reject_unsupported_instruction():
    with pytest.raises(ValueError, match="Unsupported instruction"):
        parse_intent("帮我删除桌面文件")
