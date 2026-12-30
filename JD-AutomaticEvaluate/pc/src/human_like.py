r"""
Author: HDJ @https://github.com/Goodnameisfordoggy
LastEditTime: 2026-06-22 13:55:59
FilePath: \pythond:\LocalUsers\Goodnameisfordoggy-Gitee\JD-Automated-Tools\JD-AutomaticEvaluate\pc\src\human_like.py
Description: @VSCode

				|	早岁已知世事艰，仍许飞鸿荡云间；
				|	曾恋嘉肴香绕案，敲键弛张荡波澜。
				|
				|	功败未成身无畏，坚持未果心不悔；
				|	皮囊终作一抔土，独留屎山贯寰宇。

Copyright (c) 2024-2026 by HDJ, All Rights Reserved.
"""
import random
from playwright.sync_api import ElementHandle, Page


def human_scroll_element_into_view(
    page: Page,
    element: ElementHandle,
    *,
    max_scrolls: int = 20,
    convergence_px: float = 5.0,
) -> bool:
    """
    模拟人类鼠标滚轮操作，逐步将元素滚动到视口中心。

    Args:
        page: Playwright Page 对象
        element: 目标元素
        max_scrolls: 最大滚动次数，防止死循环
        convergence_px: 收敛阈值（像素），元素中心与视口中心距离小于此值时退出

    Returns:
        True 表示元素已到达目标位置，False 表示未能在 max_scrolls 次内完成
    """
    prev_box_y = None
    for _ in range(max_scrolls):
        box = element.bounding_box()
        if not box:
            return False
        target_y = box['y'] + box['height'] / 2 - page.viewport_size['height'] / 2
        if abs(target_y) <= convergence_px:
            return True
        if prev_box_y is not None and abs(box['y'] - prev_box_y) < convergence_px:
            page.wait_for_timeout(timeout=300)
            return True
        prev_box_y = box['y']
        direction = 1 if target_y > 0 else -1
        step = min(random.randint(60, 120), abs(target_y)) * direction
        page.mouse.wheel(0, step)
        page.wait_for_timeout(random.randint(30, 80))
    return False


def wait_for_element_text(
    page,
    selector: str,
    timeout: int = 10000
) -> str:
    """
    等待元素文本加载完成并返回文本
    """
    page.wait_for_function(
        """selector => {
            const el = document.querySelector(selector);
            return el && el.textContent.trim().length > 0;
        }""",
        arg=selector,
        timeout=timeout
    )

    return page.locator(selector).inner_text()