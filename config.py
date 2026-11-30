# -*- coding: utf-8 -*-
# ============================================================
# 配置模板
# 只在你自己的电脑上填写；填写后不要把本文件发给别人。
# 分享前请确认 Cookie 和 api_key 都是空的。
# ============================================================

# 雨课堂域名：填浏览器地址栏里的域名部分（只到 .cn，后面不要带路径）
# 例：https://xxx.yuketang.cn ；如果没有学校子域名，填 https://www.yuketang.cn
BaseUrl = "https://www.yuketang.cn"

# 登录 Cookie：按《使用说明.md》第 6 步从浏览器复制，粘在引号中间
# 注意：Cookie 等于登录凭证，部分学校还会把账号密码写进 Cookie，绝不能外传
Cookie = ""

# DeepSeek API Key：按《使用说明.md》第 5 步创建，形如 sk-xxxxxxxx
api_key = ""

# 课程序号：双击 1-查看课程.bat 后看输出，把序号填在这里
COURSE_INDEX = 0  #课程索引序号从0开始，不是classid

# ---------- 以下一般不用改 ----------
# AI 接口地址与模型（默认 DeepSeek；换供应商时再改）
AI_URL = "https://api.deepseek.com/chat/completions"
AI_MODEL = "deepseek-v4-flash"
# 是否请求关闭“思考”以加快速度（仅 DeepSeek 新模型支持；换别家报错就改成 False）
AI_DISABLE_THINKING = True
