# 配置部分
class Settings:

    def __init__(self):
        # 目标 URL
        TARGET_URL = "https://www.bb.ustc.edu.cn/webapps/gradebook/do/instructor/viewNeedsGrading?sortCol=attemptDate&sortDir=ASCENDING&showAll=true&editPaging=false&course_id=_30780_1&startIndex=0"
        # 浏览器
        self.BROWSER = "chrome"
        # 浏览器选项
        BROWSER_OPTIONS = {
            "headless": False
        }
        self.target_url = TARGET_URL
        self.browser_path = "C:\Program Files\Google\Chrome\Application\chrome.exe"
        self.download_path = "G:\人工智能与机器学习基础\我负责的实验\作业评分\LAB2"
        
        # Cookie 配置（用于直接登录）
        # 格式: [{"name": "cookie_name", "value": "cookie_value", "domain": "domain", "path": "path"}, ...]
        self.cookies = [
            {
                "name": "JSESSIONID",
                "value": "8CC47B07ED95D4A4DD3B4724B27F7154",
                "domain": "www.bb.ustc.edu.cn",
                "path": "/"
            },
            {
                "name": "JSESSIONID",
                "value": "69152060541D2120EEB0FB3FA9FFDE91",
                "domain": "www.bb.ustc.edu.cn",
                "path": "/webapps/portal"
            },
            {
                "name": "s_session_id",
                "value": "EFE2E08E9E270DA1DBAA0B05F2252FE6",
                "domain": "www.bb.ustc.edu.cn",
                "path": "/"
            },
            {
                "name": "session_id",
                "value": "E7EA1E2527BDB0E6EDF4662DC8A3093C",
                "domain": "www.bb.ustc.edu.cn",
                "path": "/"
            },
            {
                "name": "web_client_cache_guid",
                "value": "90ac1571-4072-4b44-8d82-09ce34b3058d",
                "domain": "www.bb.ustc.edu.cn",
                "path": "/"
            }
        ]
        
        # 是否使用 Cookie 登录（True: 使用Cookie, False: 手动登录）
        self.use_cookie_login = True


