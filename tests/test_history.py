from app.history import CommandHistory


def test_history_persists_command_events_and_result(tmp_path):
    history = CommandHistory(tmp_path / "commands.db")

    command = history.create_command("搜索阿甘正传并全屏播放")
    history.mark_running(command.id, selected_skill="qqlive-play-movie")
    history.add_event(command.id, "launching", "正在打开腾讯视频", {"app": "QQLIVE"})
    history.mark_succeeded(command.id, {"message": "已开始播放"})

    loaded = history.get_command(command.id)
    assert loaded["raw_command"] == "搜索阿甘正传并全屏播放"
    assert loaded["status"] == "succeeded"
    assert loaded["selected_skill"] == "qqlive-play-movie"
    assert loaded["result"]["message"] == "已开始播放"
    assert loaded["events"][0]["stage"] == "launching"
    assert loaded["events"][0]["data"]["app"] == "QQLIVE"


def test_history_lists_newest_commands_first(tmp_path):
    history = CommandHistory(tmp_path / "commands.db")

    first = history.create_command("创建一个腾讯会议")
    second = history.create_command("加入腾讯会议 123 456 789")

    rows = history.list_commands()
    assert [row["id"] for row in rows] == [second.id, first.id]
