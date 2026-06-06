from __future__ import annotations

import asyncio

from app.desktop.apps import find_tencent_meeting
from app.desktop.control import click_named_button, click_window_ratio, launch_and_wait, paste_text, press_sequence
from app.executors.base import Emit
from app.models import Intent


class MeetingExecutor:
    async def run(self, intent: Intent, emit: Emit):
        app_path = find_tencent_meeting()
        if app_path is None:
            raise RuntimeError("未找到腾讯会议。请安装 TencentMeeting，或设置 TENCENT_MEETING_APP_PATH。")

        await emit("launching", f"正在打开腾讯会议：{app_path}")
        await asyncio.to_thread(launch_and_wait, app_path, 4.0)

        if intent.meeting_id:
            return await self._join(intent.meeting_id, emit, str(app_path))
        return await self._create(emit, str(app_path))

    async def _create(self, emit: Emit, app_path: str):
        await emit("meeting_create", "正在点击快速会议/发起会议入口。")
        clicked = await asyncio.to_thread(
            click_named_button,
            "TencentMeeting",
            ["快速会议", "发起会议", "创建会议", "New Meeting", "Start"],
        )
        if not clicked:
            await emit("meeting_create", "可访问性按钮不可用，改用窗口相对坐标点击快速会议。")
            clicked = await asyncio.to_thread(click_window_ratio, "TencentMeeting", 0.34, 0.40)
        if not clicked:
            raise RuntimeError("没有找到腾讯会议的创建/快速会议按钮，请确认已登录且窗口在主界面。")

        await asyncio.sleep(2.0)
        await emit("meeting_create", "正在尝试进入会议。")
        await asyncio.to_thread(
            click_named_button,
            "TencentMeeting",
            ["进入会议", "加入会议", "开始会议", "Enter", "Join"],
        )
        return {"message": "已尝试创建腾讯会议。", "app": app_path}

    async def _join(self, meeting_id: str, emit: Emit, app_path: str):
        await emit("meeting_join", f"正在点击加入会议入口：{meeting_id}")
        clicked = await asyncio.to_thread(
            click_named_button,
            "TencentMeeting",
            ["加入会议", "Join"],
        )
        if not clicked:
            await emit("meeting_join", "可访问性按钮不可用，改用窗口相对坐标点击加入会议。")
            clicked = await asyncio.to_thread(click_window_ratio, "TencentMeeting", 0.19, 0.40)
        if not clicked:
            raise RuntimeError("没有找到腾讯会议的加入会议按钮，请确认已登录且窗口在主界面。")

        await asyncio.sleep(1.0)
        await emit("meeting_join", "正在输入会议号。")
        await asyncio.to_thread(paste_text, meeting_id)
        await asyncio.to_thread(press_sequence, "enter")
        await asyncio.sleep(1.0)
        await asyncio.to_thread(press_sequence, "enter")
        return {"message": f"已尝试加入腾讯会议：{meeting_id}", "app": app_path}
