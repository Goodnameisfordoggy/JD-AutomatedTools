r"""
Author: HDJ @https://github.com/Goodnameisfordoggy
LastEditTime: 2026-04-17 17:57:24
FilePath: \pythond:\LocalUsers\Goodnameisfordoggy-Gitee\JD-Automated-Tools\JD-AutomaticEvaluate\JDpc-AutomaticEvaluate.py
Description: @VSCode

				|	早岁已知世事艰，仍许飞鸿荡云间；
				|	曾恋嘉肴香绕案，敲键弛张荡波澜。
				|
				|	功败未成身无畏，坚持未果心不悔；
				|	皮囊终作一抔土，独留屎山贯寰宇。

Copyright (c) 2024-2026 by HDJ, All Rights Reserved.
"""

import io
import sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')


if __name__ == '__main__':
	from pc.src.AutomaticEvaluate import AutomaticEvaluate
	QwQ = AutomaticEvaluate()
	QwQ.parse_args()
	# import pc.src.authenticate
	QwQ.exec_()
