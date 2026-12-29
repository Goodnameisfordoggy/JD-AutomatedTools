r"""
Author: HDJ @https://github.com/Goodnameisfordoggy
LastEditTime: 2026-12-20 01:20:45
FilePath: \pythond:\LocalUsers\Goodnameisfordoggy-Gitee\JD-Automated-Tools\JD-AutomaticEvaluate\pc\src\loginManager.py
Description: @VSCode

				|	早岁已知世事艰，仍许飞鸿荡云间；
				|	曾恋嘉肴香绕案，敲键弛张荡波澜。
				|
				|	功败未成身无畏，坚持未果心不悔；
				|	皮囊终作一抔土，独留屎山贯寰宇。

Copyright (c) 2024-2026 by HDJ, All Rights Reserved.
"""
import os
import sys
import time
import json
import shutil

from pathlib import Path
from playwright.sync_api import (
    Playwright,
    sync_playwright,
    BrowserContext,
    Page,
    TimeoutError as PlaywrightTimeoutError
)
from pc.src import COOKIES_DIR, PROFILES_DIR, DEFAULT_PROFILE_DIR
from pc.src.data import NetworkError
from pc.src.logger import get_logger
from common.utils import sync_retry
LOG = get_logger()

LOCALE = "zh-CN"
TIMEZONE = "Asia/Shanghai"


class BrowserManager:

    def __init__(self, profile_dir: Path, headless: bool):
        self.profile_dir = profile_dir
        self.headless = headless

        self.playwright: Playwright | None = None
        self.context: BrowserContext | None = None
        self.page: Page | None = None

        # 初始化 playwright
        self.playwright = sync_playwright().start()
        # 启动参数
        self._launch_kwargs = {
            "headless": self.headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
            ],
            # 去掉 Playwright 默认的 --enable-automation，试图消除"浏览器正被自动测试软件控制"横幅
            "ignore_default_args": ["--enable-automation"],
            "viewport": {"width": 1440, "height": 900} if self.headless is True else None,
            "locale": LOCALE,
            "timezone_id": TIMEZONE,
        }
        if getattr(sys, 'frozen', False):  # 打包模式：使用内置 Chromium
            temp_dir = Path(sys._MEIPASS) / "chromium"
            self._launch_kwargs["executable_path"] = temp_dir / "chrome.exe"
        # else:
        #     self._launch_kwargs["args"].append("--no-sandbox")

    def start_browser(self) -> Page:
        """
        启动浏览器
        """
        # 已经启动，复用已有 page
        if self.context is not None:
            if self.context.pages:
                self.page = self.context.pages[0]
                return self.page

        # 检查 profile
        self.profile_dir.mkdir(parents=True, exist_ok=True)
        if not self.profile_dir.is_dir():
            raise NotADirectoryError(f"Profile 路径不是目录：{self.profile_dir}")
        if not os.access(self.profile_dir, os.R_OK | os.W_OK):
            raise PermissionError(f"Profile 目录没有读写权限：{self.profile_dir}")

        # 重新启动 Persistent Context
        self.context = self.playwright.chromium.launch_persistent_context(
            # 持久化 profile：复用同一目录，模拟"同一台设备回来"，而非每次全新设备无痕浏览
            user_data_dir=str(self.profile_dir),
            **self._launch_kwargs,
        )

        # 复用初始 page
        pages = self.context.pages
        if not pages:
            raise RuntimeError("浏览器启动后未创建初始页面")
        self.page = self.context.pages[0]

        return self.page

    def close_browser(self) -> None:
        """
        关闭浏览器
        在浏览器仅有一个页面时使用关闭浏览器来代替关闭页面，以防出现异常
        """
        if self.context is not None:
            self.context.close()

        self.context = None
        self.page = None

        return None

    def maximize_window(self):
        """
        系统级最大化浏览器窗口（windowState=maximized），仅在有头模式生效。
        """
        if self.headless:
            return
        try:
            session = self.context.new_cdp_session(self.page)
            # 取消 Playwright 的固定视口，让页面内容跟随真实窗口铺满
            session.send("Emulation.clearDeviceMetricsOverride")
            win_id = session.send("Browser.getWindowForTarget")["windowId"]
            session.send(
                "Browser.setWindowBounds",
                {"windowId": win_id, "bounds": {"windowState": "maximized"}},
            )
        except Exception as e:
            LOG.warning(f"最大化窗口失败: {e}")


class JDCookieLogin:
    """
    JD Cookies 登录
    """
    LOGIN_URL = "https://passport.jd.com/new/login.aspx"  # 京东登录页面
    TARGET_URL = "https://www.jd.com/"
    HOME_URL = "https://home.jd.com/"

    def __init__(self, *, headless: bool = False, account: str = ""):
        self.account = self._resolve_account(account)

        self.nickname = None
        # 每个账号独立的 profile 目录和 cookies 文件，避免多个账号共用一台"设备"
        self.profile_dir = PROFILES_DIR / self.account
        self.cookies_save_path = COOKIES_DIR / f"{self.account}.json"
        self.browser_manager = BrowserManager(self.profile_dir, headless)

        # 确保Cookies目录存在
        COOKIES_DIR.mkdir(exist_ok=True)
        # 确保该账号的 profile 目录存在
        self.profile_dir.mkdir(exist_ok=True)


    @sync_retry(max_retries=3, retry_delay=2, exceptions=(PlaywrightTimeoutError,))
    def __load_page(self, url: str, timeout: float):
        response = self.browser_manager.page.goto(url, timeout=timeout)
        if response and response.status != 200:
            raise NetworkError(f"页面加载失败，状态码：{response.status} - URL: {url}")

    @staticmethod
    def _resolve_account(account: str) -> str:
        """
        解析账号
        优先用显式 account；否则自动推断昵称，并在必要时把默认目录名改名为昵称。

        Args:
            account 透传用户选择的账号
        """
        # 情况1：用户指定了账号 & 对应profile目录存在
        if account != DEFAULT_PROFILE_DIR.name:
            if account in [d.name for d in PROFILES_DIR.iterdir() if d.is_dir()]:
                LOG.info(f"指定账号【{account}】已选中")
                return account
            else:
                LOG.warning(f"指定账号【{account}】信息不存在！")

        # 情况2：用户未指定账号 & 有且仅有一个非默认profile目录存在
        # 使用该非默认profile目录
        if PROFILES_DIR.is_dir():
            sub_dirs = [d for d in PROFILES_DIR.iterdir() if d.is_dir() and d != DEFAULT_PROFILE_DIR]
            if len(sub_dirs) == 1:
                account = sub_dirs[0].name
                LOG.info(f"自动选择账号【{account}】")
                return account

        # 情况3：用户未指定账号 & 默认profile目录存在
        # profile目录可能存在异常或资源不完整
        if DEFAULT_PROFILE_DIR.is_dir():
            shutil.rmtree(DEFAULT_PROFILE_DIR)
            return DEFAULT_PROFILE_DIR.name

        # 情况4：首次运行
        return DEFAULT_PROFILE_DIR.name

    # def _get_cookies(self):
    #     """
    #     获取当前上下文的Cookies
    #     """
    #     if not self.browser_manager.context:
    #         raise RuntimeError("浏览器上下文未初始化")
    #     return self.browser_manager.context.cookies(self.TARGET_URL)
    
    def _save_cookies(self, cookies: list[dict]):
        """
        保存Cookies到JSON文件
        """
        with open(self.cookies_save_path, 'w', encoding='utf-8') as f:
            json.dump(cookies, f, ensure_ascii=False, indent=4)
        LOG.success(f"Cookies已保存到: {self.cookies_save_path}")

    # def _load_cookies_from_file(self):
    #     """
    #     从文件加载Cookies
    #     """
    #     if not self.cookies_save_path.exists():
    #         raise FileNotFoundError(f"Cookies文件不存在: {self.cookies_save_path}")
    #     with open(self.cookies_save_path, 'r', encoding='utf-8') as f:
    #         return json.load(f)

    # def _delete_cookies_file(self):
    #     """
    #     删除Cookies文件
    #     """
    #     # 每个账号的 cookies 对应一个 JSON 件，需要确保删除的是文件
    #     if self.cookies_save_path.is_file():
    #         self.cookies_save_path.unlink()
    #         LOG.warning(f"已删除Cookies文件: {self.cookies_save_path}")

    def _adopt_nickname(self) -> bool:
        """
        使用昵称更新 profile
        登录后若昵称与 profile 目录名不一致，关闭浏览器、把 profile 目录和 cookies 文件改名为昵称，
        再用新 profile 目录重开浏览器。返回是否重开了浏览器。
        """
        if not self.nickname or self.nickname == self.account:
            return False
        old_profile = self.profile_dir
        old_cookies = self.cookies_save_path
        new_profile = PROFILES_DIR / self.nickname
        new_cookies = COOKIES_DIR / f"{self.nickname}.json"

        # 关闭浏览器解锁 profile 文件
        self.browser_manager.close_browser()

        # 重命名 profile 目录
        if old_profile.is_dir() and not new_profile.is_dir():
            for _ in range(10): # 浏览器释放文件锁可能稍有延迟，重试几次
                try:
                    old_profile.rename(new_profile)
                    break
                except OSError:
                    time.sleep(0.3)
        # 重命名 cookies 文件
        if old_cookies.is_file() and not new_cookies.is_file():
            try:
                old_cookies.rename(new_cookies)
            except OSError:
                pass

        # 改名成功则采用昵称目录，否则回退原目录
        if new_profile.is_dir() and new_cookies.is_file():
            self.account = self.nickname
            self.profile_dir = new_profile
            self.cookies_save_path = new_cookies
            LOG.info(f"已按新昵称【{self.nickname}】更新登录态持久化文件目录。")
        else:
            LOG.warning(f"重命名 profile 目录失败，继续使用原目录: {self.account}")

        # 重开浏览器（profile 里已有登录态）
        self.browser_manager.start_browser()

        return True

    def logInWithCookies(self, cookies_string: str | None = None):
        """
        使用 cookies 模拟登录
        Args:
            cookies_string (str, optional): 字符串格式的Cookies
        Returns:
            登录成功时返回 tuple[Page, BrowserContext], 失败则程序退出。
        """
        page = self.browser_manager.start_browser()
        self.browser_manager.maximize_window()
        # 加载登录页面
        try:
            self.__load_page(self.TARGET_URL, timeout=10000)
        except PlaywrightTimeoutError:
            raise NetworkError(message=f"页面加载超时: {self.TARGET_URL}")

        try:
            # 检查是否成功登录，查找一个登录后特有的元素
            nickname_el = page.wait_for_selector('.nickname', timeout=10000)
            # 在 home 页面获取完整昵称
            self.__load_page(self.HOME_URL, timeout=10000)
            full_nickname_el = page.wait_for_selector('div[class*="username"]', timeout=10000)
            self.nickname = (full_nickname_el.text_content() or "").strip()
            LOG.success(f'使用持久化登录态登录成功，账号昵称【{self.nickname}】')
            # 若昵称与目录名不一致，按昵称重命名目录并重开（之后再用昵称目录复用）
            if self._adopt_nickname():
                self.browser_manager.maximize_window()
                self.__load_page(self.TARGET_URL, timeout=10000)
                page.wait_for_selector('.nickname', timeout=10000)
            return page, self.browser_manager.context
        except PlaywrightTimeoutError:
            LOG.warning('登录态已失效，请重新手动登录！')
            # 视觉效果优化，以便使用者查看提示信息并进行下一步操作
            self.browser_manager.close_browser()
            time.sleep(2)
            raise  # 重新抛出异常，使 manualLogInAndGetCookies 可以捕获并重试

    def manualLogInAndGetCookies(self):
        """ 
        手动登录获取 Cookies，若有存有旧 cookies 优先使用旧的进行模拟登录。

        Returns:
            登录成功时返回 tuple[Page, BrowserContext], 失败则程序退出。
        """
        retry = 0
        while retry < 2:
            # 没有 profile 先登录获取
            if self.profile_dir == DEFAULT_PROFILE_DIR:
                LOG.info("未找到登录态持久化文件，将跳转手动登录！")
                page = self.browser_manager.start_browser()
                self.browser_manager.maximize_window()
                try:
                    self.__load_page(self.LOGIN_URL, timeout=10000)  # 打开登录界面
                    LOG.info("登录页面已跳转，建议使用手机验证码登录以获得较长有效期的 Cookies")
                except PlaywrightTimeoutError:
                    raise NetworkError(message=f"页面加载超时：{self.LOGIN_URL}")
                # 等待用户手动登录京东
                while True:
                    try:
                        # 检查页面是否已经跳转到京东主页
                        page.wait_for_url(self.TARGET_URL, timeout=3000)
                        LOG.success("手动登录成功！")
                        break
                    except PlaywrightTimeoutError:
                        LOG.info("等待用户完成登录...")
                # 获取 Cookies 并保存到文件
                cookies = page.context.cookies("https://www.jd.com/")
                self._save_cookies(cookies)
                # 视觉效果优化，以便使用者查看日志信息并进行下一步操作
                self.browser_manager.close_browser()
                time.sleep(2) 

            # 用 Cookies 登录
            try:
                return self.logInWithCookies() # 考虑到 Cookies 失效自动删除后需再次手动登录
            except PlaywrightTimeoutError:
                retry += 1
        return None

# if __name__ == '__main__':
#     jdLoginManager = JDCookieLogin()
    
    # jdLoginManager.manualLogInAndGetCookies()
    # jdLoginManager.logInWithCookies(ck)