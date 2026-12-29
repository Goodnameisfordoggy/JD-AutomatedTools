r"""
Author: HDJ @https://github.com/Goodnameisfordoggy
LastEditTime: 2026-04-17 17:39:09
FilePath: \pythond:\LocalUsers\Goodnameisfordoggy-Gitee\JD-Automated-Tools\JD-AutomaticEvaluate\pc\src\__init__.py
Description: @VSCode

				|	早岁已知世事艰，仍许飞鸿荡云间；
				|	曾恋嘉肴香绕案，敲键弛张荡波澜。
				|
				|	功败未成身无畏，坚持未果心不悔；
				|	皮囊终作一抔土，独留屎山贯寰宇。

Copyright (c) 2024-2026 by HDJ, All Rights Reserved.
"""
import os

from pathlib import Path

ENV_PATH = Path.cwd() / ".env"
COOKIES_DIR = Path.cwd() / "pc" / "cookies"
# 持久化 profile 基目录：每个账号一个子目录，模拟"同一账号的同一台设备回来"
PROFILES_DIR = Path.cwd() / "pc" / "profiles"
# 账号 profile 默认目录/初始化目录名称
DEFAULT_PROFILE_DIR = PROFILES_DIR / "default"

LOGS_DIR = Path.cwd() / "pc" / "logs"
TEMP_IMAGE_DIR = Path.cwd() / "pc" / "temp" / "img"


def is_containerized() -> bool:
    # 手动环境变量
    if os.getenv("RUNNING_IN_DOCKER") == "true":
        return True

    # /.dockerenv
    if Path("/.dockerenv").exists():
        return True
    return False
