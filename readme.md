# For TA-学生实验、作业抓取工具

## 环境构建

python -m venv TAscrapy
TAscrapy\Scripts\activate

## 使用说明

使用此Scrapy需要你手动设置自己Chrome的Cookie,获取流程如下:

1.在任意标签页点击鼠标右键，点击如下弹窗的“检查”按钮

![1765218975793](image/readme/1765218975793.png)

2.在上面输入网址，跳转到https://www.bb.ustc.edu.cn/，成功登录，点击"Application",我们可以看到cookie。

![1765219252009](image/readme/1765219252009.png)

3.按照settings.py的格式去配置cookie设置即可。

你也可以尝试不配置cookie自己登录，但本人没测试这段代码的可用性，在此不做保证。

## 具体使用

配置好虚拟环境和Cookies，运行browser.py即可。

## 备注

这个程序会在C盘搞一个文件缓存，可能会导致C盘内存被大量占用，望周知。
