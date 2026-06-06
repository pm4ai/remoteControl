from __future__ import annotations

import asyncio

from app.desktop.apps import find_qqlive
from app.desktop.control import click_window_ratio, hotkey, launch_and_wait, paste_text, press_sequence
from app.desktop.ocr import capture_screen
from app.executors.base import Emit
from app.models import Intent


class VideoExecutor:
    async def run(self, intent: Intent, emit: Emit):
        movie_query = intent.movie_query or "热门电影"
        app_path = find_qqlive()
        if app_path is None:
            raise RuntimeError(
                "未找到腾讯视频/QQLIVE。请安装 QQLIVE，或设置 TENCENT_VIDEO_APP_PATH=/path/to/QQLIVE.app 后重启服务。"
            )

        await emit("launching", f"正在打开腾讯视频/QQLIVE：{app_path}")
        await asyncio.to_thread(launch_and_wait, app_path, 4.0, "QQLive")

        await emit("searching", f"正在搜索：{movie_query}")
        clicked_search = await asyncio.to_thread(click_window_ratio, "QQLive", 0.46, 0.04)
        if not clicked_search:
            raise RuntimeError("没有找到 QQLIVE 主窗口，无法点击搜索框。")
        await asyncio.sleep(0.5)
        await self._replace_search_text(movie_query)
        await asyncio.to_thread(press_sequence, "enter")
        await asyncio.sleep(4.0)

        await emit("playing", "正在点击搜索结果的播放按钮。")
        clicked_play = await self._click_first_play_candidate()
        if not clicked_play:
            raise RuntimeError("没有找到 QQLIVE 主窗口，无法点击播放按钮。")
        await asyncio.sleep(5.0)
        await asyncio.to_thread(press_sequence, "f")
        await asyncio.sleep(1.0)

        await emit("verifying", "已执行搜索和播放点击，正在保存当前屏幕证据。")
        screenshot_path = await asyncio.to_thread(capture_screen)

        return {
            "message": f"已在 QQLIVE 中搜索并开始播放：{movie_query}",
            "app": str(app_path),
            "screenshot": str(screenshot_path),
        }

    async def _replace_search_text(self, movie_query: str) -> None:
        # Paste over the selected keyword. Separate delete/backspace can dismiss
        # QQLIVE's search field or history popover before the paste lands.
        await asyncio.to_thread(hotkey, "command", "a")
        await asyncio.to_thread(paste_text, movie_query)

    async def _click_first_play_candidate(self) -> bool:
        any_clicked = False
        for x_ratio, y_ratio in (
            (0.34, 0.42),
            (0.18, 0.34),
            (0.22, 0.45),
            (0.50, 0.34),
            (0.50, 0.50),
        ):
            clicked = await asyncio.to_thread(click_window_ratio, "QQLive", x_ratio, y_ratio)
            if clicked:
                any_clicked = True
                await asyncio.sleep(1.0)
        return any_clicked
