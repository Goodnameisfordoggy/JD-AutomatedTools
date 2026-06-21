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
ENV_PATH = os.path.join(os.getcwd(), ".env")
COOKIES_DIR = os.path.join(os.getcwd(), "pc", "cookies")
LOGS_DIR = os.path.join(os.getcwd(), "pc", "logs")
TEMP_IMAGE_DIR =os.path.join(os.getcwd(), "pc", "temp", "img")

def is_containerized() -> bool:
    # 手动环境变量
    if os.getenv("RUNNING_IN_DOCKER") == "true":
        return True

    # /.dockerenv
    if os.path.exists("/.dockerenv"):
        return True
    return False
