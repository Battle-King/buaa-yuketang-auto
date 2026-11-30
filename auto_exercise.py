#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""雨课堂随堂练/习题自动答题（只处理练习学习点，不碰视频、讨论、考试）

本文件基于开源项目 MengTL4/AutoYuketang 的练习模块整理：
  https://github.com/MengTL4/AutoYuketang
只保留「读取题目 -> 字体反解 -> 大模型作答 -> 逐题提交」这一条链路。

用法：
  python auto_exercise.py --list            列出课程，确认序号
  python auto_exercise.py --preview         只解码并显示题目，不提交（先验证能读懂题）
  python auto_exercise.py                   按 config.COURSE_INDEX 自动答题
  python auto_exercise.py --index 1         指定课程序号
  python auto_exercise.py --exercise 第三讲  只处理名称包含“第三讲”的习题
"""

import argparse
import logging
import os
import sys
import traceback
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
os.chdir(BASE_DIR)  # 让字体缓存 .cache 等相对路径落在本目录
sys.path.insert(0, str(BASE_DIR))

import config  # noqa: E402
from core.commonFunReq import CommonFunReq  # noqa: E402
from learnPoints.exerciseLearnPoint import ExerciseLearnPoint  # noqa: E402
from utils.tools import handleNodes  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("quiz-auto")


class Context:
    """模拟 yktMain，只提供练习模块需要的字段。"""

    def __init__(self):
        self.req = CommonFunReq()
        self.classroom_id = None
        self.university_id = None
        self.cid = None
        self.sign = None
        self.uv_id = None
        self.course_id = None
        self.user_id = None


def course_title(item):
    course = item.get("course") or {}
    return str(course.get("name") or item.get("name") or "(未命名课程)")


def fetch_courses(ctx):
    payload = ctx.req.getCourseList()
    if not isinstance(payload, dict):
        raise RuntimeError(f"课程列表不是 JSON：{str(payload)[:300]}")
    data = payload.get("data") or {}
    items = data.get("list") or []
    if not isinstance(items, list):
        raise RuntimeError(f"课程列表结构异常：{str(data)[:300]}")
    return items


def init_course(ctx, item):
    ctx.classroom_id = item.get("classroom_id")
    ctx.cid = ctx.classroom_id
    ctx.university_id = (item.get("course") or {}).get("university_id")
    if not ctx.classroom_id or not ctx.university_id:
        raise RuntimeError("课程信息里缺 classroom_id / university_id")

    ctx.req.headers["classroom-id"] = str(ctx.classroom_id)
    ctx.req.headers["university-id"] = str(ctx.university_id)
    ctx.req.session.headers.update(ctx.req.headers)

    detail_payload = ctx.req.getCourseDetail(ctx.classroom_id)
    detail = (detail_payload.get("data") if isinstance(detail_payload, dict) else None) or {}
    ctx.course_id = detail.get("course_id")
    ctx.uv_id = detail.get("uv_id")
    ctx.sign = detail.get("course_sign")
    if not ctx.uv_id or not ctx.sign:
        raise RuntimeError(f"课程详情缺少 uv_id / course_sign：{str(detail_payload)[:300]}")

    user_payload = ctx.req.getUserBasicInfo(ctx.uv_id, ctx.classroom_id)
    user_info = ((user_payload.get("data") or {}).get("user_info") or {}) if isinstance(user_payload, dict) else {}
    ctx.user_id = user_info.get("user_id")

    chapter_payload = ctx.req.getCourseInfo(
        cid=ctx.cid,
        sign=ctx.sign,
        uv_id=ctx.uv_id,
        classroom_id=ctx.classroom_id,
    )
    chapters = ((chapter_payload.get("data") or {}).get("course_chapter") or []) if isinstance(chapter_payload, dict) else []
    if not chapters:
        raise RuntimeError(f"课程目录为空：{str(chapter_payload)[:300]}")
    return handleNodes(chapters)


def preview_exercise(ep, limit):
    ep._ensure_decoded_problems()
    problems = ep.decoded_homeworkInfo or []
    if not problems:
        log.warning("没有读到题目")
        return
    log.info("共 %d 题，下面显示前 %d 题（仅解码，不提交）", len(problems), min(limit, len(problems)))
    for problem in problems[:limit]:
        try:
            payload = ep._problem_prompt_payload(problem)
        except Exception as exc:  # 个别题型不支持时跳过
            log.warning("解析题目失败：%s", exc)
            continue
        user = problem.get("user") or {}
        done = bool(user.get("my_answer") or user.get("my_answers"))
        print("-" * 64)
        print(f"[{payload['index']}] {payload['type_text']}{'（已作答，会跳过）' if done else ''}")
        print(payload["question"])
        for opt in payload["options"]:
            print(f"  {opt['key']}. {opt['value']}")
    print("-" * 64)


def run_exercises(ctx, nodes, args):
    exercises = [n for n in nodes if str(n.get("leaf_type")) == "6"]
    if args.exercise:
        exercises = [n for n in exercises if args.exercise in str(n.get("name") or "")]
    if not exercises:
        stats = {}
        for n in nodes:
            key = str(n.get("leaf_type"))
            stats[key] = stats.get(key, 0) + 1
        log.warning("没有找到习题学习点（leaf_type=6）。当前目录类型统计：%s", stats)
        log.warning("如果明明有随堂练，把这段输出发我，我按你的目录结构改。")
        return 1

    log.info("共发现 %d 个习题学习点", len(exercises))
    fail = 0
    for i, node in enumerate(exercises, 1):
        name = node.get("name") or node.get("id")
        log.info("[%d/%d] %s", i, len(exercises), name)
        ep = ExerciseLearnPoint(node)
        ep.initContext(ctx, ctx.req)
        try:
            ep.initProcess()
        except Exception as exc:
            log.error("读取题目失败：%s", exc)
            log.debug(traceback.format_exc())
            fail += 1
            continue

        if args.preview:
            preview_exercise(ep, args.limit)
            continue

        try:
            ep.runFinish()
        except Exception as exc:
            log.error("答题过程出错：%s", exc)
            log.debug(traceback.format_exc())
            fail += 1

        try:
            finished = ep.checkFinish()
        except Exception:
            finished = None
        if finished is True:
            log.info("%s：本学习点已全部作答 ✓", name)
        elif finished is False:
            log.warning("%s：还有未提交的题，看上面的日志", name)

    return 0 if fail == 0 else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description="雨课堂随堂练自动答题（仅练习学习点）")
    parser.add_argument("--list", action="store_true", help="只列出课程")
    parser.add_argument("--index", type=int, default=None, help="课程序号（覆盖 config.COURSE_INDEX）")
    parser.add_argument("--course", default=None, help="按课程名关键字选择")
    parser.add_argument("--exercise", default=None, help="只处理名称包含该关键字的习题")
    parser.add_argument("--preview", action="store_true", help="只解码并显示题目，不提交")
    parser.add_argument("--limit", type=int, default=5, help="preview 最多显示几道题")
    args = parser.parse_args(argv)

    cookie = str(getattr(config, "Cookie", "") or "").strip()
    if not cookie:
        log.error('还没填 Cookie：打开 config.py，把浏览器里的 Cookie 粘到 Cookie = "..." 里')
        return 2
    if not args.preview and not str(getattr(config, "api_key", "") or "").strip():
        log.warning("api_key 是空的：没法调用大模型答题（可先用 --preview 验证题目解码）")
        return 2

    ctx = Context()
    log.info("接口地址：%s", ctx.req.baseUrl)
    try:
        items = fetch_courses(ctx)
    except Exception as exc:
        log.error("获取课程列表失败：%s", exc)
        log.error("通常是 Cookie 失效或粘贴不完整；请重新复制一次（只复制值，不要带“Cookie:”前缀）。")
        return 2
    if not items:
        log.error("课程列表为空：确认账号已选课")
        return 2

    print("课程列表：")
    for i, item in enumerate(items):
        print(f"  [{i}] {course_title(item)}   classroom_id={item.get('classroom_id')}")
    if args.list:
        return 0

    if args.course:
        hits = [i for i, item in enumerate(items) if args.course in course_title(item)]
        if not hits:
            log.error("没有名称包含“%s”的课程", args.course)
            return 2
        index = hits[0]
        if len(hits) > 1:
            log.warning("匹配到多门课，使用第一个：[%d] %s", index, course_title(items[index]))
    else:
        index = args.index if args.index is not None else int(getattr(config, "COURSE_INDEX", 0))
    if index < 0 or index >= len(items):
        log.error("课程序号 %d 超出范围（0 ~ %d）", index, len(items) - 1)
        return 2
    log.info("已选择：[%d] %s", index, course_title(items[index]))

    try:
        nodes = init_course(ctx, items[index])
    except Exception as exc:
        log.error("读取课程目录失败：%s", exc)
        log.debug(traceback.format_exc())
        return 2
    return run_exercises(ctx, nodes, args)


if __name__ == "__main__":
    sys.exit(main())
