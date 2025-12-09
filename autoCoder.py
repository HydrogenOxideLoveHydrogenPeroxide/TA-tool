# save_auth_state.py - 保存带 Cookie 的浏览器状态
import asyncio
from playwright.async_api import async_playwright
from settings import Settings

async def save_auth_state():
    """保存带 Cookie 的浏览器状态，供 codegen 使用"""
    settings = Settings()
    
    playwright = await async_playwright().start()
    
    try:
        browser = await playwright.chromium.launch(
            headless=False,
            executable_path=settings.browser_path if hasattr(settings, 'browser_path') else None
        )
        
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        
        page = await context.new_page()
        
        # 访问域名并设置 Cookie
        await page.goto("https://www.bb.ustc.edu.cn", wait_until='domcontentloaded')
        
        if hasattr(settings, 'cookies') and settings.cookies:
            await context.add_cookies(settings.cookies)
            print(f"✓ 已设置 {len(settings.cookies)} 个 Cookie")
        
        # 验证登录
        await page.goto(settings.target_url, wait_until='networkidle')
        print("✓ 已加载目标页面")
        
        # 保存状态到文件
        await context.storage_state(path="auth_state.json")
        print("✓ 已保存浏览器状态到 auth_state.json")
        print("\n现在可以使用以下命令启动 codegen：")
        print("playwright codegen --load-storage=auth_state.json https://www.bb.ustc.edu.cn")
        
        # 保持打开一段时间供查看
        await asyncio.sleep(300)
        
    finally:
        await browser.close()
        await playwright.stop()


if __name__ == "__main__":
    asyncio.run(save_auth_state())

import re
from playwright.sync_api import Playwright, sync_playwright, expect


def run(playwright: Playwright) -> None:
    browser = playwright.chromium.launch(headless=False)
    context = browser.new_context(storage_state="auth_state.json")
    page = context.new_page()
    page.goto("https://www.bb.ustc.edu.cn/webapps/portal/execute/tabs/tabAction?tab_tab_group_id=_1_1")
    page.get_by_role("listitem").filter(has_text="AI3002.01.2025FA: 人工智能与机器学习基础").click()
    page.get_by_role("link", name="隐藏 筛选器").click()
    page.get_by_role("link", name="显示 筛选器").click()
    page.get_by_role("button", name="执行").click()
    page.get_by_role("rowheader", name="&#8203 计勃帆 的尝试详情").click()
    page.get_by_role("link", name="&#8203 计勃帆 的尝试详情").click()
    with page.expect_download() as download_info:
        page.get_by_role("button").filter(has_text=re.compile(r"^$")).click()
    download = download_info.value
    page1 = context.new_page()
    page1.goto("chrome://downloads/")
    page1.get_by_role("button", name="从下载记录中删除").click()
    page1.close()
    with page.expect_download() as download1_info:
        page.get_by_role("button", name="下载").click()
    download1 = download1_info.value

    # ---------------------
    context.close()
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
