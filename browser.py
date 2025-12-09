# 浏览器部分，使用 Playwright 模拟浏览器
import asyncio
import time,re
import os
from pathlib import Path
from playwright.async_api import async_playwright, Page, Browser
from typing import Optional, List, Dict, Callable
from settings import Settings
from util import parse_homework_list
# --- 配置部分 ---
settings = Settings()
TARGET_URL = settings.target_url

# 登录超时时间（秒）
LOGIN_TIMEOUT = 300  # 5分钟，给用户足够时间手动登录

class BlackboardCrawler:
    """Blackboard 系统爬虫类"""
    
    def __init__(self, headless: bool = False, browser_type: str = "chromium", use_cookies: bool = None):
        """
        初始化爬虫
        
        Args:
            headless: 是否无头模式（False 显示浏览器窗口，便于手动登录）
            browser_type: 浏览器类型，可选 "chromium", "firefox", "webkit"
            use_cookies: 是否使用 Cookie 登录，None 时使用 settings 中的配置
        """
        self.headless = headless
        self.browser_type = browser_type
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.playwright = None
        self.context = None
        self.use_cookies = use_cookies if use_cookies is not None else settings.use_cookie_login
    
    async def start_browser(self):
        """启动浏览器"""
        self.playwright = await async_playwright().start()
        
        # 创建下载缓存目录
        cache_dir = os.path.join(os.getcwd(), "cache")
        os.makedirs(cache_dir, exist_ok=True)
        self.cache_dir = cache_dir
        
        # 根据浏览器类型选择
        if self.browser_type == "firefox":
            browser_launcher = self.playwright.firefox
        elif self.browser_type == "webkit":
            browser_launcher = self.playwright.webkit
        else:
            browser_launcher = self.playwright.chromium
        
        # 启动浏览器（对于 Chromium，可以通过 args 设置下载路径）
        browser_args = ['--disable-blink-features=AutomationControlled']  # 隐藏自动化特征
        
        # 启动浏览器
        self.browser = await browser_launcher.launch(
            headless=self.headless,
            args=browser_args,
            executable_path=settings.browser_path if hasattr(settings, 'browser_path') else None
        )
        
        # 创建新页面
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            accept_downloads=True
        )
        
        self.page = await self.context.new_page()
        
        # 通过 CDP 设置下载路径（仅对 Chromium 有效）
        if self.browser_type == "chromium" or self.browser_type == "chrome":
            try:
                # 获取 CDP session
                cdp_session = await self.context.new_cdp_session(self.page)
                # 设置下载行为，指定下载路径
                await cdp_session.send('Browser.setDownloadBehavior', {
                    'behavior': 'allow',
                    'downloadPath': os.path.abspath(cache_dir)
                })
                print(f"✓ 已设置下载缓存目录: {os.path.abspath(cache_dir)}")
            except Exception as e:
                print(f"⚠ 设置下载路径时出错: {e}，将使用默认临时目录")
                print(f"  缓存目录已创建: {os.path.abspath(cache_dir)}")
        else:
            print(f"✓ 缓存目录已创建: {os.path.abspath(cache_dir)}")
            print(f"  (非 Chromium 浏览器，下载将使用系统默认临时目录)")
        
        print(f"浏览器已启动 ({self.browser_type})")
    
    async def set_cookies(self):
        """设置 Cookie 用于登录"""
        if not self.use_cookies or not hasattr(settings, 'cookies') or not settings.cookies:
            print("未配置 Cookie，跳过 Cookie 登录")
            return False
        
        try:
            # 先访问域名，这样才能设置 Cookie
            print("正在设置 Cookie...")
            await self.page.goto("https://www.bb.ustc.edu.cn", wait_until='domcontentloaded')
            
            # 添加所有 Cookie
            await self.context.add_cookies(settings.cookies)
            print(f"已设置 {len(settings.cookies)} 个 Cookie")
            return True
        except Exception as e:
            print(f"设置 Cookie 时出错: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    async def navigate_to_target(self):
        """导航到目标页面"""
        # 如果使用 Cookie 登录，先设置 Cookie
        if self.use_cookies:
            await self.set_cookies()
        
        print(f"正在访问: {TARGET_URL}")
        await self.page.goto(TARGET_URL, wait_until='networkidle')
        print("页面加载完成")
        
        # 检查是否已登录
        if self.use_cookies:
            await asyncio.sleep(2)  # 等待页面处理 Cookie
            if await self.check_login_status():
                print("✓ Cookie 登录成功！")
            else:
                print("⚠ Cookie 可能已过期，需要重新登录")
    
    async def wait_for_login(self, timeout: int = LOGIN_TIMEOUT):
        """
        等待用户完成登录
        
        Args:
            timeout: 超时时间（秒）
        
        Returns:
            bool: 是否成功登录
        """
        print(f"等待用户登录（最多等待 {timeout} 秒）...")
        print("请在浏览器中完成统一身份认证登录")
        
        try:
            # 等待页面不再显示登录提示
            # 可以通过检查特定元素或 URL 变化来判断是否已登录
            await self.page.wait_for_function(
                """
                () => {
                    // 检查是否还在登录页面
                    const bodyText = document.body.innerText;
                    return !bodyText.includes('需要先验证身份') && 
                           !bodyText.includes('统一身份认证');
                }
                """,
                timeout=timeout * 1000
            )
            print("登录成功！")
            return True
        except Exception as e:
            print(f"等待登录超时或出错: {e}")
            return False
    
    async def check_login_status(self) -> bool:
        """检查当前登录状态"""
        try:
            # 检查页面内容，判断是否已登录
            content = await self.page.content()
            if "需要先验证身份" in content or "统一身份认证" in content:
                return False
            return True
        except:
            return False
    
    async def filter_homework(self):
        """筛选你需要爬取的作业"""
        try:
            await self.page.get_by_role("link", name="显示 筛选器",timeout=1000).click()
        except:
            pass
        input("请在网页中选取你要爬取的作业，按回车继续")
        await self.page.get_by_role("button", name="执行").click()
        await self.page.get_by_role("link", name="全部显示").click()
        await self.page.wait_for_load_state('networkidle')#等待页面重新加载好
        return True

    async def get_homework_list(self):
        """获取作业列表"""
        # 识别有哪些同学的作业
        homework_list = await self.page.evaluate("""
            () => {
                const rows = document.querySelectorAll('tr');
                // 将 NodeList 转换为数组
                return Array.from(rows).map(row => row.innerText.trim());
            }
        """)
        return parse_homework_list(homework_list)
    
    async def download_homework(self, student_name: str, save_path: Optional[str] = None):
        """
        下载指定学生的作业
        
        Args:
            student_name: 学生姓名
            save_path: 保存路径（可选），如果不提供则使用默认路径
            
        Returns:
            Download: 下载对象，如果失败返回 None，如果已存在返回 "skipped"
        """
        try:
            # 确定最终保存路径
            final_save_path = None
            
            if save_path:
                # 如果 save_path 是目录或以路径分隔符结尾，使用建议的文件名
                if save_path.endswith(os.sep) or save_path.endswith('/') or save_path.endswith('\\'):#如果save_path是目录或以路径分隔符结尾，则不检查文件是否存在
                    # 这种情况需要先下载才能知道文件名，暂时跳过检查
                    print(f"save_path是目录或以路径分隔符结尾，不检查文件是否存在")
                    pass
                else:
                    # save_path 是完整文件路径
                    final_save_path = save_path
                    # 检查文件是否已存在
                    if os.path.exists(final_save_path) and os.path.isfile(final_save_path):
                        file_size = os.path.getsize(final_save_path)
                        print(f"⊘ 已存在，跳过: {student_name} -> {final_save_path} ({file_size} bytes)")
                        return "skipped"
            else:
                # 使用默认路径：当前目录下的 downloads/学生姓名/
                default_dir = Path("downloads") / student_name
                default_dir.mkdir(parents=True, exist_ok=True)
                # 需要先下载才能知道文件名，暂时跳过检查
                pass
            
            # 构建选择器文本（注意包含零宽字符 &#8203）
            rowheader_text = f"​ {student_name} 的尝试详情"
            link_text = f"​ {student_name} 的尝试详情"
            
            # 尝试多种方式点击进入详情页
            try:
                # 方法1: 先点击 rowheader，再点击 link
                await self.page.get_by_role("rowheader", name=rowheader_text, exact=False).click(timeout=5000)
                await asyncio.sleep(0.5)
                await self.page.get_by_role("link", name=link_text, exact=False).click(timeout=5000)
            except Exception as e1:
                try:
                    # 方法2: 直接点击 link（如果 rowheader 不存在）
                    await self.page.get_by_role("link", name=link_text, exact=False).click(timeout=5000)
                except Exception as e2:
                    try:
                        # 方法3: 使用包含学生姓名的链接（更宽松的匹配）
                        await self.page.get_by_role("link").filter(has_text=student_name).click(timeout=5000)
                    except Exception as e3:
                        try:
                            # 方法4: 使用 CSS 选择器（通过 title 属性）
                            await self.page.click(f'a[title*="{student_name}"]', timeout=5000)
                        except Exception as e4:
                            # 方法5: 使用包含学生姓名的任何可点击元素
                            await self.page.click(f'text={student_name}', timeout=5000)
            
            await asyncio.sleep(1)  # 等待页面加载
            
            # 等待文件列表加载
            try:
                await self.page.wait_for_selector('#currentAttempt_submissionList', timeout=10000)
            except:
                pass  # 如果找不到文件列表，继续尝试其他方法
            
            # 识别文件名
            detected_filename = None
            try:
                # 从文件列表中提取文件名（排除"提交文本"）
                file_links = await self.page.query_selector_all('#currentAttempt_submissionList li a.attachment.genericFile')
                for link in file_links:
                    text = await link.inner_text()
                    # 跳过"提交文本"，只获取实际文件名
                    if text and text.strip() != "提交文本" and ('.zip' in text or '.rar' in text or '.7z' in text or any(ext in text for ext in ['.pdf', '.doc', '.docx', '.txt'])):
                        detected_filename = text.strip()
                        print(f"识别到文件名: {detected_filename}")
                        break
            except Exception as e:
                print(f"识别文件名时出错: {e}")
            
            # 如果识别到文件名，优先使用识别的文件名检查文件是否存在
            if detected_filename:
                if save_path:
                    if save_path.endswith(os.sep) or save_path.endswith('/') or save_path.endswith('\\'):
                        # save_path 是目录，使用识别的文件名
                        final_save_path = os.path.join(save_path, detected_filename)
                    else:
                        # save_path 是完整路径，但优先使用识别的文件名（如果目录相同）
                        dir_path = os.path.dirname(save_path)
                        if dir_path:
                            final_save_path = os.path.join(dir_path, detected_filename)
                        else:
                            final_save_path = detected_filename
                else:
                    # 没有指定 save_path，使用默认目录 + 识别的文件名
                    default_dir = Path("downloads") / student_name
                    default_dir.mkdir(parents=True, exist_ok=True)
                    final_save_path = default_dir / detected_filename
                
                # 检查文件是否已存在
                if isinstance(final_save_path, Path):
                    if final_save_path.exists() and final_save_path.is_file():
                        file_size = final_save_path.stat().st_size
                        print(f"⊘ 已存在，跳过: {student_name} -> {final_save_path} ({file_size} bytes)")
                        # 返回上一页
                        await self.page.go_back()
                        await self.page.wait_for_load_state('networkidle')
                        return "skipped"
                else:
                    if os.path.exists(final_save_path) and os.path.isfile(final_save_path):
                        file_size = os.path.getsize(final_save_path)
                        print(f"⊘ 已存在，跳过: {student_name} -> {final_save_path} ({file_size} bytes)")
                        # 返回上一页
                        await self.page.go_back()
                        await self.page.wait_for_load_state('networkidle')
                        return "skipped"
            
            # 等待下载 - 优先使用文件列表中的下载按钮
            async with self.page.expect_download(timeout=30000) as download_info:
                try:
                    # 方法1: 使用文件列表中的下载按钮（dwnldBtn）
                    await self.page.click('a.dwnldBtn', timeout=5000)
                except:
                    try:
                        # 方法2: 使用下载面板的下载按钮
                        await self.page.wait_for_selector('#downloadPanel', timeout=5000)
                        await self.page.get_by_role("button", name="下载").click(timeout=5000)
                    except:
                        try:
                            # 方法3: 使用 ID 选择器
                            await self.page.click('#downloadPanelButton', timeout=5000)
                        except:
                            try:
                                # 方法4: 使用包含 "下载" 的链接
                                await self.page.get_by_role("link").filter(has_text="下载").click(timeout=5000)
                            except:
                                # 方法5: 使用 CSS 选择器
                                await self.page.click('a.download.button-1', timeout=5000)
            
            download = await download_info.value
            
            # 如果提供了保存路径，保存文件
            if save_path:
                # 如果 save_path 是目录或以路径分隔符结尾
                if save_path.endswith(os.sep) or save_path.endswith('/') or save_path.endswith('\\'):
                    os.makedirs(save_path, exist_ok=True)
                    # 优先使用识别的文件名，否则使用下载建议的文件名
                    if detected_filename:
                        final_save_path = os.path.join(save_path, detected_filename)
                        print(f'使用识别的文件名: {detected_filename}')
                    else:
                        suggested_filename = download.suggested_filename
                        final_save_path = os.path.join(save_path, suggested_filename)
                        print(f'使用下载建议的文件名: {suggested_filename}')
                    print(f'保存路径: {final_save_path}')
                else:
                    # save_path 是完整路径，但优先使用识别的文件名
                    if detected_filename:
                        # 使用识别的文件名，但保持相同的目录
                        dir_path = os.path.dirname(save_path)
                        if dir_path:
                            os.makedirs(dir_path, exist_ok=True)
                            final_save_path = os.path.join(dir_path, detected_filename)
                            print(f'使用识别的文件名（覆盖原路径）: {detected_filename}')
                        else:
                            final_save_path = detected_filename
                    else:
                        # 确保目录存在
                        dir_path = os.path.dirname(save_path)
                        if dir_path:
                            os.makedirs(dir_path, exist_ok=True)
                        final_save_path = save_path
                        print(f'使用指定的保存路径: {save_path}')
                
                # 再次检查文件是否存在（可能在下载过程中被创建）
                if os.path.exists(final_save_path) and os.path.isfile(final_save_path):
                    file_size = os.path.getsize(final_save_path)
                    print(f"⊘ 已存在，跳过: {student_name} -> {final_save_path} ({file_size} bytes)")
                    download.cancel()  # 取消下载
                    # 返回上一页
                    await self.page.go_back()
                    await self.page.wait_for_load_state('networkidle')
                    return "skipped"
                
                await download.save_as(final_save_path)
                print(f"✓ 已下载: {student_name} -> {final_save_path}")
            else:
                # 使用默认路径：当前目录下的 downloads/学生姓名/
                default_dir = Path("downloads") / student_name
                default_dir.mkdir(parents=True, exist_ok=True)
                # 优先使用识别的文件名，否则使用下载建议的文件名
                if detected_filename:
                    final_save_path = default_dir / detected_filename
                    print(f'使用识别的文件名: {detected_filename}')
                else:
                    suggested_filename = download.suggested_filename
                    final_save_path = default_dir / suggested_filename
                    print(f'使用下载建议的文件名: {suggested_filename}')
                
                # 检查文件是否已存在
                if final_save_path.exists() and final_save_path.is_file():
                    file_size = final_save_path.stat().st_size
                    print(f"⊘ 已存在，跳过: {student_name} -> {final_save_path} ({file_size} bytes)")
                    download.cancel()  # 取消下载
                    # 返回上一页
                    await self.page.go_back()
                    await self.page.wait_for_load_state('networkidle')
                    return "skipped"
                
                await download.save_as(str(final_save_path))
                print(f"✓ 已下载: {student_name} -> {final_save_path}")
            
            # 返回上一页
            await self.page.go_back()
            await self.page.wait_for_load_state('networkidle')
            
            return download
            
        except Exception as e:
            print(f"✗ 下载失败 {student_name}: {e}")
            # 尝试返回上一页
            try:
                await self.page.go_back()
                await self.page.wait_for_load_state('networkidle')
            except:
                pass
            return None
    
    async def download_all_homework(self, homework_list: List[Dict], download_dir: str = "downloads", 
                                     filter_func: Optional[Callable[[Dict], bool]] = None):
        """
        批量下载所有学生的作业
        
        Args:
            homework_list: 作业列表（从 get_homework_list() 获取）
            download_dir: 下载目录
            filter_func: 可选的过滤函数，用于筛选要下载的学生
                         例如: lambda hw: hw['student_name'] == '计勃帆'
        
        Returns:
            dict: 包含成功和失败统计的字典
        """
        if not homework_list:
            print("作业列表为空")
            return {'success': 0, 'failed': 0, 'total': 0}
        
        # 应用过滤函数
        if filter_func:
            homework_list = [hw for hw in homework_list if filter_func(hw)]
        
        total = len(homework_list)
        success_count = 0
        failed_count = 0
        skipped_count = 0
        
        print(f"\n开始批量下载，共 {total} 个作业...")
        print("=" * 60)
        
        for idx, homework in enumerate(homework_list, 1):
            student_name = homework['student_name']
            project_name = homework.get('project_name', 'LAB2')
            attempt_number = homework.get('attempt_number', 1)
            
            print(f"\n[{idx}/{total}] 正在处理: {student_name} ({project_name}, 尝试{attempt_number})")
            
            # 构建保存路径（目录路径，文件名将在下载时识别）
            safe_name = re.sub(r'[<>:"/\\|?*]', '_', student_name)+'_'+str(project_name)+'_'+str(attempt_number)  # 清理文件名中的非法字符
            save_path = os.path.join(download_dir, safe_name)
            
            # 注意：由于文件名需要在详情页中识别，这里无法提前检查文件是否存在
            # 文件存在性检查将在 download_homework 方法中进行
            
            download = await self.download_homework(student_name, save_path)
            
            if download == "skipped":
                skipped_count += 1
            elif download:
                success_count += 1
            else:
                failed_count += 1
            
            # 添加延迟，避免请求过快
            await asyncio.sleep(1)
        
        print("\n" + "=" * 60)
        print(f"下载完成！成功: {success_count}, 跳过: {skipped_count}, 失败: {failed_count}, 总计: {total}")
        
        return {
            'success': success_count,
            'skipped': skipped_count,
            'failed': failed_count,
            'total': total
        } 

    async def get_grading_list(self):
        """获取需要评分的学生列表"""
        if not await self.check_login_status():
            print("未登录，无法获取数据")
            return None
        
        print("正在获取评分列表...")
        
        # 等待页面内容加载
        await self.page.wait_for_load_state('networkidle')
        
        # 获取页面内容
        content = await self.page.content()
        
        # 可以在这里添加具体的数据提取逻辑
        # 例如：提取表格数据、学生信息等
        
        return content
    
    async def extract_table_data(self):
        """提取表格数据（需要评分的学生信息）"""
        try:
            # 等待表格加载
            await self.page.wait_for_selector('table', timeout=10000)
            
            # 提取表格数据
            table_data = await self.page.evaluate("""
                () => {
                    const table = document.querySelector('table');
                    if (!table) return null;
                    
                    const rows = Array.from(table.querySelectorAll('tr'));
                    return rows.map(row => {
                        const cells = Array.from(row.querySelectorAll('td, th'));
                        return cells.map(cell => cell.innerText.trim());
                    });
                }
            """)
            
            return table_data
        except Exception as e:
            print(f"提取表格数据时出错: {e}")
            return None
    
    async def take_screenshot(self, filename: str = "screenshot.png"):
        """截取页面截图"""
        await self.page.screenshot(path=filename, full_page=True)
        print(f"截图已保存: {filename}")
    
    async def close(self):
        """关闭浏览器"""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        print("浏览器已关闭")

# 修改 main 函数，支持 Cookie 登录
async def main():
    """主函数"""
    crawler = BlackboardCrawler(
        headless=False,
        use_cookies=True  # 使用 Cookie 登录
    )
    
    try:
        # 启动浏览器
        await crawler.start_browser()
        
        # 访问目标页面（会自动设置 Cookie）
        await crawler.navigate_to_target()
        
        # 检查登录状态
        if await crawler.check_login_status():
            print("✓ 已成功登录")
            
            # 提取表格数据
            await crawler.filter_homework()
            homework_list = await crawler.get_homework_list()
            
            print(f"\n获取到 {len(homework_list)} 个作业")
            
            # 批量下载所有作业
            # 如果需要只下载特定学生，可以使用 filter_func 参数
            # 例如：filter_func=lambda hw: hw['student_name'] in ['计勃帆', '霍星辰']
            stats = await crawler.download_all_homework(
                homework_list,
                download_dir="downloads"
            )
            
            # 截取截图
            await crawler.take_screenshot("G:\人工智能与机器学习基础\我负责的实验\作业评分\grading_page.png")
            
            # 保持浏览器打开一段时间，方便查看
            print("\n等待 10 秒后关闭...")
            await asyncio.sleep(10)
        else:
            print("登录失败，Cookie 可能已过期，请更新 Cookie 或使用手动登录")
    
    except Exception as e:
        print(f"发生错误: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # 关闭浏览器
        await crawler.close()

if __name__ == "__main__":
    asyncio.run(main())