#!/usr/bin/env python3
"""
Generate structured 20-day final sprint data:
  1. data/schedule.json        (public-safe: zero PII, zero local absolute paths)
  2. local/resources.json      (gitignored: resourceId -> verified absolute Windows path)
  3. local/private-exams.json  (gitignored: exact exam rooms/seats & private notes)
  4. local/ZJU-2026秋冬期末冲刺日历_含考场座位.ics (gitignored: private full calendar)
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
LOCAL_DIR = ROOT / "local"
TZ_BJ = timezone(timedelta(hours=8))

# ---------------------------------------------------------------------------
# 1. Load gitignored local private catalogs (NEVER hardcoded in public source)
# ---------------------------------------------------------------------------
def load_local_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))

LOCAL_RESOURCES: dict[str, str] = load_local_json(LOCAL_DIR / "resources.json", {})
_PRIVATE_DATA = load_local_json(LOCAL_DIR / "private-exams.json", {"exams": {}, "classes": {}})
PRIVATE_EXAMS: dict[str, dict] = _PRIVATE_DATA.get("exams", {})
PRIVATE_CLASS_LOCATIONS: dict[str, str] = _PRIVATE_DATA.get("classes", {})

PREVIEWABLE_MD_IDS = {
    rid for rid, p in LOCAL_RESOURCES.items() if str(p).lower().endswith(".md")
}

# ---------------------------------------------------------------------------
# 2. Helper constructors for actions
# ---------------------------------------------------------------------------
def act_web(label: str, url: str, kind: str = "web") -> dict:
    return {"label": label, "kind": kind, "url": url}

def act_zy(label: str, url: str, ts: str) -> dict:
    return {"label": f"{label} ({ts})", "kind": "zhiyun", "url": url, "ts": ts}

def act_local(label: str, rid: str) -> dict:
    if LOCAL_RESOURCES and rid not in LOCAL_RESOURCES:
        raise ValueError(f"Unknown local resourceId: {rid}")
    is_md = rid in PREVIEWABLE_MD_IDS if LOCAL_RESOURCES else False
    return {"label": label, "kind": "local", "resourceId": rid, "previewable": is_md}

def task(
    tid: str,
    subject: str,
    slot: str,  # morning | afternoon | evening
    time_range: str,
    hours: float,
    title: str,
    detail: str,
    actions: list[dict] | None = None,
    priority: str = "core",  # must | core | flex | ddl
    tag: str | None = None,
) -> dict:
    return {
        "id": tid,
        "subject": subject,
        "slot": slot,
        "time": time_range,
        "hours": hours,
        "title": title,
        "detail": detail,
        "priority": priority,
        "tag": tag,
        "actions": actions or [],
    }

# ---------------------------------------------------------------------------
# 4. Subjects & War Room Metadata (public-safe)
# ---------------------------------------------------------------------------
SUBJECTS = [
    {
        "id": "cv",
        "name": "计算机视觉",
        "short": "CV",
        "credits": 2.0,
        "color": "#d97706",
        "examDate": "2027-01-08",
        "examTime": "14:00-16:00",
        "campus": "玉泉校区",
        "format": "闭卷全主观大题（概念简答 + 公式推导 + 画图 + 手算）",
        "redlines": [
            "结构光公式官方图纠偏：bf / (f·cotθ - x')，勿与双目图画混",
            "张正友标定最少图像数必须写明 s.t. K > 1（4内参≥2张，5内参≥3张）",
            "BN 初衷精准答：改变优化时的 Loss Landscape 曲面形状；BP 只算梯度不更新参数",
            "补齐学在缺页：04a Harris 推导 57 页 + BP 计算图 + Self-Attention 与 GNN 定性关系",
            "12-28 第 15 次复习课后第一时间核对本届最终删减考纲",
        ],
        "exerciseUrl": None,
        "videos": [
            {"tier": "S1", "title": "75059 L14 潘纲全书逐章复习提纲与避坑", "ts": "07:00-64:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1815199"},
            {"tier": "S2", "title": "75059 L16 潘纲期末答疑（全书必考推导逐题拆解）", "ts": "79:00-106:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046"},
            {"tier": "S3", "title": "88322 L04 本届 Harris 角点推导与自动尺度选择补缺", "ts": "67:25-96:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=1997451"},
            {"tier": "S4", "title": "75059 L16 Self-Attention + CNN/RNN/GNN 统一视角", "ts": "10:00-41:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046"},
            {"tier": "S5", "title": "75059 L16 Training Tips（Mini-Batch / BN / Momentum）", "ts": "41:00-62:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046"},
            {"tier": "S6", "title": "75059 L09 BP 计算图两道官方原题手算", "ts": "36:00-57:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1807568"},
            {"tier": "S7", "title": "70439 L14 夏班复习（图像分割 + 高频计算串联）", "ts": "00:10-22:48 / 85:13-97:11", "url": "https://classroom.zju.edu.cn/livingroom?course_id=70439&sub_id=1519115"},
            {"tier": "A7", "title": "88322 L09 本届单点光流与孔径错觉（避 75059 L06 错音轨）", "ts": "79:34-98:23", "url": "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2005406"},
        ],
        "weapons": [
            act_local("零基础因果速通讲义", "cv-causal"),
            act_local("历年真题逐题满分详解 (91题)", "cv-solutions"),
            act_local("期末核心备考指南", "cv-guide"),
            act_local("历年期末回忆卷 (2017-2025)", "cv-exams"),
            act_local("04a Harris 补缺课件", "cv-harris-04a"),
            act_local("25-26 L14 集中复习 PPT", "cv-review-2526-l14"),
            act_local("25-26 L16 注意力答疑 PPT", "cv-review-2526-l16"),
            act_local("2022 核心背诵笔记 (17页)", "cv-note-2022"),
        ],
    },
    {
        "id": "mg",
        "name": "毛概",
        "short": "毛概",
        "credits": 3.0,
        "color": "#dc2626",
        "examDate": "2027-01-09",
        "examTime": "14:00-16:00",
        "campus": "玉泉校区",
        "format": "2023版教材全闭卷（20单选+10多选+3简答+2辨析+2论述；平时60%+期末40%）",
        "redlines": [
            "辨析题首句必须明确判断对/错，严禁写「片面」（直接 0 分！）且对错均须展开 4-6 行",
            "卷面设最低过线要求（约 40 分），冲满绩需 85+；两道论述必须均衡写满（单题隐形上限约 14）",
            "A3 答题纸左上角必填：任课老师 + 具体上课时间（周一 6-8 节）+ 教务名单原序号（非考场签到号）",
            "已确认第 8 章大题不考、仅考客观题；猛攻导论/1/2/3/4/6 章 + 跨章「党的建设」与「十五五」热点",
            "严禁硬凑习思想水字数、严禁喊口号、严禁抄选择题题干",
        ],
        "exerciseUrl": "https://study.zjueva.net",
        "videos": [
            {"tier": "Top1", "title": "伏佳佳 82629 L12 答题方法论 + 9道样题天花板", "ts": "24:36-90:45", "url": "https://classroom.zju.edu.cn/livingroom?course_id=82629&sub_id=1941493"},
            {"tier": "Top2", "title": "陈晓伟 82042 L13 全书覆盖 + 样卷与 A3 答题纸规范", "ts": "05:45-91:45", "url": "https://classroom.zju.edu.cn/livingroom?course_id=82042&sub_id=1943457"},
            {"tier": "Top3", "title": "李凌羽 87638 L12 本学期最新逐页划重点 + 党代会法", "ts": "03:43-79:38", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87638&sub_id=2006931"},
            {"tier": "Top4", "title": "王立伟 66189 L14 58分钟全书逻辑框架串讲", "ts": "37:44-95:40", "url": "https://classroom.zju.edu.cn/livingroom?course_id=66189&sub_id=1463591"},
            {"tier": "Top5", "title": "庞虎 63866 L14 选择题词根口诀 + 5道辨析拆解", "ts": "38:12-129:30", "url": "https://classroom.zju.edu.cn/livingroom?course_id=63866&sub_id=1463235"},
            {"tier": "必听8m", "title": "王晓梅 74781 L13 集体流水阅卷避坑与救急技巧", "ts": "31:35-39:20", "url": "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575"},
            {"tier": "追更", "title": "陈晓伟 85966 L13（12-28 本学期最新复习课）", "ts": "12-28 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85966&sub_id=2015240"},
            {"tier": "追更", "title": "陶俊怡 87919 L13（01-04 本学期末次复习课）", "ts": "01-04 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214"},
        ],
        "weapons": [
            act_web("校内刷题器 (肖1000毛概前300题)", "https://study.zjueva.net", "exercise"),
            act_local("01 选择题必背与高频陷阱", "mg-choice"),
            act_local("02 主观题必背 (23辨析+9母题)", "mg-essay"),
            act_local("03 6学期历年真题精校全集", "mg-exams"),
            act_local("04 智云复习课精华整合", "mg-zhiyun"),
            act_local("4页目录框架背诵自检版", "mg-tree-4p"),
            act_local("鱼小象四大重点章手绘导图", "mg-yxx-maps"),
            act_local("伏佳佳全章自测 PDF", "mg-fjj-quiz"),
            act_local("巳汜大题万能套话导图", "mg-taohua"),
        ],
    },
    {
        "id": "cn",
        "name": "计算机网络",
        "short": "CN",
        "credits": 4.5,
        "color": "#2563eb",
        "examDate": "2027-01-11",
        "examTime": "10:30-12:30",
        "campus": "玉泉校区",
        "format": "全英文完全闭卷（80单选+20综合大题；无 A4 纸、严禁计算器；平时50%+期末50%）",
        "redlines": [
            "26-27 预计仍由高艺命题：不考实验代码/CLI配置，首部结构图卷面直接提供",
            "新增必看：SDN（控制/数据分离、OpenFlow 匹配-动作）；反转回考：STP 三步选举 & 自适应树搜索",
            "明确不考：5.6拥塞/5.7 QoS/5.8三层交换(仅懂VPN)、TCP Reno +3 MSS、BBR、QUIC/RTP、加解密底层细节",
            "五大低分率陷阱：Nyquist vs Shannon 取小(先转dB)、Reno 超时口径、Jacobson α 乘旧 SRTT、未发满整窗不+1、IP 首部 1B/4B/8B 三单位与先签名后加密",
            "12-29 高艺 87042 L16（SDN + 命题人总复习）务必第一时间追看",
        ],
        "exerciseUrl": "https://dou307.github.io/cn-exercises/",
        "videos": [
            {"tier": "追更P0", "title": "高艺 87042 L16（12-29 SDN + 命题人期末总复习）", "ts": "12-29 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87042"},
            {"tier": "追更", "title": "韩劲松 87579 L16（12-30 本班网络安全与不考表收尾）", "ts": "12-30 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87579"},
        ],
        "weapons": [
            act_web("CN 练习站 (879全英题)", "https://dou307.github.io/cn-exercises/", "exercise"),
            act_web("LKJ 核心英文百题 (直达)", "https://dou307.github.io/cn-exercises/#/zju/lkj100", "exercise"),
            act_web("40题浙大英文仿真模考", "https://dou307.github.io/cn-exercises/#/exam", "exercise"),
            act_local("智云全10师考情与不考红线", "cn-zhiyun"),
            act_local("核心考点与易混点精编", "cn-core"),
            act_local("高频中英术语与端口速查", "cn-terms"),
            act_local("25-26 计院回忆卷精析", "cn-exam-2526"),
            act_local("24-25 计院回忆卷", "cn-exam-2425"),
            act_local("LKJ100 162处批注PDF", "cn-lkj100"),
            act_local("韩劲松第8章网络安全50页", "cn-sec-50p"),
            act_local("许海涛 L16 STP/4-6章补漏PPT", "cn-xht-l16"),
            act_local("一二的夏季考前14页突击", "cn-sprint-14p"),
            act_local("Obsidian Ch1-7 笔记 (Ch1)", "cn-obs-1"),
        ],
    },
    {
        "id": "toc",
        "name": "计算理论",
        "short": "TOC",
        "credits": 2.0,
        "color": "#7c3aed",
        "examDate": "2027-01-12",
        "examTime": "08:00-10:00",
        "campus": "玉泉校区",
        "format": "三班统考全英文闭卷（期末70% + 平时30%；Ch4+Ch5 占 ≥50%；不考 P/NP 复杂度大题）",
        "redlines": [
            "必考 1 道英文原版教材定理原始证明（重点 Lemma 3.4.1、Thm 5.7.2、Thm 5.7.4、强版 CFL 泵引理 |vxy|≤n）",
            "Ch5 压轴归约题禁用一句 Rice 结论：第一行先写类别结论（占 3-5 分），归约方向严禁写反，交代非法编码处理，禁写 if M not halt, reject",
            "封闭性计数速记（并/交/补/连/星）：CFL 闭 3 项、Recursive 闭 5 项、R.E. 闭 4 项",
            "注意教材 a^n b^n c^n 全改 d 的设计 Bug、NFA 取补须先确化为完整 DFA、无限集不可默认写可数下标",
            "12-29 郑乾 87205 L16（20题全书闭卷模拟小测+讲评）务必追看",
        ],
        "exerciseUrl": None,
        "videos": [
            {"tier": "S1", "title": "顾实 87047 L15 原书证明声明 + Rice红线 + 37页复习题串讲", "ts": "00:32 / 31:00-97:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2013109"},
            {"tier": "S2", "title": "郑乾 87205 L15 Ch4+5占≥50% + 压轴归约与语言分类直觉", "ts": "05:28 / 09:40-66:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639"},
            {"tier": "S3", "title": "郑乾 87205 L13 本学期全新 40 道英文 Quiz1-2 逐题精讲", "ts": "43:49-97:26", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2006049"},
            {"tier": "S4", "title": "顾实 87047 L10 25-26 去年统考真题前四大题官方讲评", "ts": "27:11-55:30", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=1996871"},
            {"tier": "S5", "title": "金小刚 65571 L16 归约方向铁律 + Rice通用证法 + 命题人红线", "ts": "17:03 / 35:00-70:29", "url": "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453880"},
            {"tier": "A-强泵", "title": "顾实 87047 L11 强版 CFL 泵引理 |vxy|≤n + Basic TM", "ts": "03:40-14:48", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100"},
            {"tier": "A-UTM", "title": "金小刚 65571 L15 UTM 三带编码 + 停机问题 H/H1", "ts": "41:18-89:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879"},
            {"tier": "追更P0", "title": "郑乾 87205 L16（12-29 全书 20 题闭卷模拟小测 + 讲评）", "ts": "12-29 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194"},
        ],
        "weapons": [
            act_local("期末考点与题型速查手册", "toc-handbook"),
            act_local("智云全校精华与回放指南", "toc-zhiyun"),
            act_local("全校名师复习精华 65页 PDF", "toc-65p"),
            act_local("COMP481 归约官方详解", "toc-comp481"),
            act_local("26-27 郑乾 Quiz1-2 40题", "toc-zq-40"),
            act_local("21-26 历年回忆卷与勘误", "toc-exams"),
            act_local("23-24 朋辈真题精讲 PDF", "toc-peer-2324"),
            act_local("正则语言判断与证明题集", "toc-regular"),
            act_local("顾实 Ch4 补全课件", "toc-gs-ch4"),
            act_local("顾实 Ch5 补全课件", "toc-gs-ch5"),
            act_local("英文原版教材 (可检索)", "toc-textbook"),
            act_local("Obsidian TOC 笔记 (Ch1)", "toc-obs-1"),
        ],
    },
    {
        "id": "py",
        "name": "Python 程序设计",
        "short": "Python",
        "credits": 3.0,
        "color": "#059669",
        "examDate": "2027-01-12",
        "examTime": "15:30-17:30",
        "campus": "紫金港机房（跨校区！）",
        "format": "PTA 机考合卷 120 分钟（理论 70 分截止 16:40 + 实验 30 分截止 17:30；平时50%+期末50%）",
        "redlines": [
            "01-12 上午 10:00 玉泉考完 TOC 立刻转场紫金港，预留午餐 + 40min 强制午休",
            "理论考段不可开本地 IDE；实验 3 题优先保底至少完整 AC 1 题防斩杀，写完务必点「提交本题作答」",
            "本人 4 类高频惯性坑：禁 i++、字符串不可原地改、list.sort()/dict.update() 返回 None、print(a,b) 默认空格、ch.isdigit() 非函数",
            "理论考 1-8 章（往年排除 2.7/6.7.2/7.3/7.4/8.3-8.5，12-29 核对 L16 最终删节表），实验只考 1-6 章",
            "PTA 调试四招：复制样例看空格·、print(dir(str))/help()、exit(0)/exit(1) 二分排错、函数题只提交 def",
        ],
        "exerciseUrl": "https://dou307.github.io/py-exercises/",
        "videos": [
            {"tier": "追更P0", "title": "沈睿 86924 L16（12-29 期末总复习删节表 + 阶段测四讲评）", "ts": "12-29 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86924"},
        ],
        "weapons": [
            act_web("Python 练习站 (501全量题库)", "https://dou307.github.io/py-exercises/", "exercise"),
            act_web("沈睿历年阶段测四·理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"),
            act_web("沈睿历年阶段测四·实验 (5)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"),
            act_web("70分理论全真仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"),
            act_web("50分钟3题实验全真仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise"),
            act_web("本人历史错题专攻", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"),
            act_local("考前速查与高频易错清单", "py-obs-cheat"),
            act_local("期末30分编程高频模板速查", "py-templates"),
            act_local("考情考纲全解", "py-guide"),
            act_local("沈睿历年阶段测四全汇总", "py-s4"),
            act_local("mbq 29页理论笔记 PDF", "py-mbq-29p"),
        ],
    },
    {
        "id": "os",
        "name": "操作系统",
        "short": "OS",
        "credits": 5.0,
        "color": "#0284c7",
        "examDate": "2027-01-15",
        "examTime": "10:30-12:30",
        "campus": "玉泉校区",
        "format": "全英文半开卷（允许带 3 张双面 A4 纸；期末50%+实验30%+上机10%+平时10%）",
        "redlines": [
            "Lab 0-6 已全交、上机考已于 12-26 上午完成；Ch5 调度与 Ch9 主存已打底，考前享 01-12 晚~01-15 早 2.5 天专属冲刺期",
            "Monitor 与 Condition Variable 不在笔试范围；A4 必抄 Bounded Buffer / Readers-Writers 信号量解法与死锁四要素",
            "12-24 四师实锤强化：页面置换勿漏初始填满缺页、变参两级/混合索引定位、磁盘调度(SCAN/LOOK/C-SCAN/C-LOOK)至少考一题、RAID/分区/swap",
            "刷题精确闭环：os-exercises 浙大 251 题 100% 清零 + 王道 760 题至少推 430 道去重新题",
            "01-14 下午务必打印出最终 3 张双面 A4 纸（≥7.5pt 三栏）并做 3-5 秒纸面检索压测！",
        ],
        "exerciseUrl": "https://dou307.github.io/os-exercises/",
        "videos": [
            {"tier": "追更", "title": "伍赛 86634 L30（12-29 期末复习课）", "ts": "12-29 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634"},
            {"tier": "追更", "title": "伍赛 86634 L31（01-04 最后总复习课）", "ts": "01-04 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634"},
        ],
        "weapons": [
            act_web("OS 练习站 (1011全英题)", "https://dou307.github.io/os-exercises/", "exercise"),
            act_web("浙大真题与作业专区 (251题)", "https://dou307.github.io/os-exercises/#/zju", "exercise"),
            act_web("模考与随机组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise"),
            act_local("OS 补天计划与A4六面蓝图", "os-plan"),
            act_local("24-25 OS 回忆卷带答案 PDF", "os-exam-2425"),
            act_local("23-24 OS 回忆卷 7图 PDF", "os-exam-2324"),
            act_local("2016-2026 历年回忆卷汇编", "os-exams-all"),
            act_local("3张A4底板目录 (THiNK/NoughtQ)", "os-a4-dir"),
            act_local("伍赛复习 PPT (Ch1-5)", "os-review-1-5"),
            act_local("伍赛复习 PPT (Ch6-9)", "os-review-6-9"),
            act_local("Obsidian OS 笔记 (Ch1)", "os-obs-1"),
        ],
    },
    {
        "id": "ldsdt",
        "name": "大模型开发与测试",
        "short": "LDSDT",
        "credits": 2.5,
        "color": "#64748b",
        "examDate": "2027-01-03",
        "examTime": "23:59 截止",
        "campus": "玉泉校区（周四上午点名）",
        "format": "无统考；C 同学负责提交期末技术报告 PDF（预留 6h 占位，12-31 课后按队友进度弹性增减）",
        "redlines": [
            "12-31 (周四) 10:00-12:25 玉泉刚需点名课必到，当场确认 A/B 队友进度",
            "01-03 23:59 前由 C 同学在学在浙大提交期末技术报告 PDF，目标 01-02 晚提前定稿",
        ],
        "exerciseUrl": None,
        "videos": [],
        "weapons": [
            act_local("打开 LDSDT 项目目录", "ldsdt-dir"),
        ],
    },
]

# ---------------------------------------------------------------------------
# 5. Hard Deadlines & Syllabus-Update Radar (public-safe)
# ---------------------------------------------------------------------------
MILESTONES = [
    {"id": "ms-mg-1227", "date": "2026-12-27", "time": "13:25", "subject": "mg", "type": "class", "title": "毛概调课（平时分结算 + 期末复习课，必到！）", "detail": "玉泉教四（具体教室见钉钉群），记录本学期官方主观题最终缩小范围与教务名单原序号"},
    {"id": "ms-py-hw10", "date": "2026-12-27", "time": "23:00", "subject": "py", "type": "ddl", "title": "核验提醒：Python PTA 练习 10 截止", "detail": "编程 2 题已 AC、客观 9 题已交，22:30 前最后扫一眼确认无遗漏"},
    {"id": "ms-cn-lab6", "date": "2026-12-27", "time": "23:59", "subject": "cn", "type": "ddl", "title": "核验提醒：计网 Lab 6 提交截止", "detail": "学在浙大当前显示未交，确认已完成上传并留存提交回执"},
    {"id": "ms-cv-1228", "date": "2026-12-28", "time": "17:50", "subject": "cv", "type": "update", "title": "追更节点：CV 本届第 15 次复习课划最终考纲", "detail": "课后看智云或同步字幕，钉死目标检测/分割/Self-Attention 本届边界"},
    {"id": "ms-multi-1229", "date": "2026-12-29", "time": "18:00", "subject": "toc", "type": "update", "title": "超级追更日：高艺 CN L16 + 郑乾 TOC 20题模考 + 沈睿 Py L16 + 伍赛 OS L30", "detail": "晚间花 1h 高倍速精准抓取四门课本学期最终划纲与新题"},
    {"id": "ms-ldsdt-1231", "date": "2026-12-31", "time": "10:00", "subject": "ldsdt", "type": "class", "title": "大模型 LDSDT 点名课（必到 + 对齐队友进度）", "detail": "10:00-12:25 刚需到课；确认 A/B 队友交付时间后，在总控台增减 6h 占位块"},
    {"id": "ms-bs-1231", "date": "2026-12-31", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "核验提醒：B/S 性能对比作业截止", "detail": "本地 perf-lab 已有实验归档包，22:00 前检查并上传学在浙大"},
    {"id": "ms-ldsdt-ddl", "date": "2027-01-03", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "硬 DDL：大模型期末技术报告 PDF 提交", "detail": "按课程网站模板由 C 同学上传至学在浙大（计划 01-02 晚提前定稿）"},
    {"id": "ms-cn-hw6", "date": "2027-01-03", "time": "23:59", "subject": "cn", "type": "ddl", "title": "核验提醒：计网 hw6 提交截止", "detail": "确认第六次课后作业（含 Q6 8.704 kbps）已上传学在浙大"},
    {"id": "ms-rev-0104", "date": "2027-01-04", "time": "16:00", "subject": "os", "type": "update", "title": "追更节点：伍赛 OS L31 最后复习课 & 毛概陶俊怡/陈晓伟末课", "detail": "元旦调休周一补周四课；更新 OS A4 V1 与毛概主观题最终范围"},
    {"id": "ms-exam-cv", "date": "2027-01-08", "time": "14:00", "subject": "cv", "type": "exam", "title": "统考 #1：计算机视觉（2.0 学分）", "detail": "14:00-16:00 玉泉校区 · 闭卷全主观大题"},
    {"id": "ms-exam-mg", "date": "2027-01-09", "time": "14:00", "subject": "mg", "type": "exam", "title": "统考 #2：毛概（3.0 学分）", "detail": "14:00-16:00 玉泉校区 · 带教务原序号，辨析禁写「片面」"},
    {"id": "ms-toc-hw2", "date": "2027-01-09", "time": "23:59", "subject": "toc", "type": "ddl", "title": "核验提醒：计算理论第二次作业 HW2 截止", "detail": "本地已有 12 页排版 PDF，考完毛概后检查并上传学在浙大"},
    {"id": "ms-exam-cn", "date": "2027-01-11", "time": "10:30", "subject": "cn", "type": "exam", "title": "统考 #3：计算机网络（4.5 学分）", "detail": "10:30-12:30 玉泉校区 · 全英文闭卷（无A4、禁计算器）"},
    {"id": "ms-exam-toc", "date": "2027-01-12", "time": "08:00", "subject": "toc", "type": "exam", "title": "统考 #4：计算理论（2.0 学分）", "detail": "08:00-10:00 玉泉校区 · 考完立刻转场紫金港！"},
    {"id": "ms-exam-py", "date": "2027-01-12", "time": "15:30", "subject": "py", "type": "exam", "title": "统考 #5：Python 程序设计（3.0 学分）", "detail": "15:30-17:30 紫金港机房 · PTA 理论(70min) + 实验(50min)"},
    {"id": "ms-exam-os", "date": "2027-01-15", "time": "10:30", "subject": "os", "type": "exam", "title": "统考 #6：操作系统（5.0 学分 · 收官！）", "detail": "10:30-12:30 玉泉校区 · 务必带齐 3 张双面打印 A4 纸"},
    {"id": "ms-cn-proj", "date": "2027-01-17", "time": "23:59", "subject": "cn", "type": "ddl", "title": "考后收尾提醒：计网期末 Project 提交截止", "detail": "1000字+报告、视频 demo 与源码打包；考完 OS 有 2.5 天从容核验上传"},
]

# ---------------------------------------------------------------------------
# 6. Complete 20-Day Hour-by-Hour Sprint Schedule (2026-12-27 ~ 2027-01-15)
# ---------------------------------------------------------------------------
DAYS = [
    # ===================== PHASE 1: 黄金夯实期 (12-27 ~ 01-05) =====================
    {
        "date": "2026-12-27",
        "weekday": "周日",
        "phase": "黄金夯实期",
        "theme": "全线破冰：CN Ch1-2 + 毛概调课必到 + CV 主线一开局 + OS 启动",
        "alert": "刚需到课：下午毛概赵永帅调课（玉泉教四，平时分结算必到）；晚间核验 Python 练习 10 (23:00) & 计网 Lab 6 (23:59)。",
        "tasks": [
            task("d01-cn1", "cn", "morning", "08:00-09:00", 1.0,
                 "CN 摸清考情与不考红线 + Ch1 概述速通",
                 "速读智云全 10 师考情汇总（记牢不考清单与高艺命题风向），精读 Obsidian Ch1 概述，刷 cn-exercises Ch1 重点题。",
                 [act_local("智云考情汇总", "cn-zhiyun"), act_local("Obsidian CN Ch1", "cn-obs-1"), act_web("CN Ch1 刷题", "https://dou307.github.io/cn-exercises/#/ch/1", "exercise")], "must"),
            task("d01-cn2", "cn", "morning", "09:10-12:00", 2.8,
                 "CN Ch2 物理层深度攻坚 + 刷清 Ch2 题库",
                 "精读 Obsidian Ch2（吃透 Nyquist vs Shannon 取小 & dB 转换 31% 得分率陷阱、编码调制、PCM/T1/E1），刷通 cn-exercises Ch2。",
                 [act_local("Obsidian CN Ch2", "cn-obs-2"), act_web("CN Ch2 刷题", "https://dou307.github.io/cn-exercises/#/ch/2", "exercise")], "core"),
            task("d01-mg-cls", "mg", "afternoon", "13:15-16:00", 2.5,
                 "【必到】毛概赵永帅班调课（平时分结算 + 期末复习课）",
                 "玉泉教四（按钉钉群确切教室提前到场）。现场记下：① 本学期官方主观题精确范围；② 本人教务名单原序号；③ 平时分结算确认。",
                 [act_zy("本班智云留档", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "13:25"), act_local("毛概智云考情", "mg-zhiyun")], "must", "刚需到课"),
            task("d01-cv1", "cv", "afternoon", "16:20-18:10", 1.8,
                 "CV 零基础全景破冰：看 S1 复习课 + 读速通讲义序章与边缘/Hough",
                 "1.5x 看 75059 L14 复习课 S1 建立全书地图，顺手通读《零基础因果速通讲义》序章 + 主线一第 1-3 站（连通域/卷积/Canny/Hough）。",
                 [act_zy("S1 潘纲L14复习", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1815199", "07:00-64:00"), act_local("零基础速通讲义", "cv-causal")], "must"),
            task("d01-os1", "os", "evening", "19:00-21:00", 2.0,
                 "OS 笔试启动：Ch1-2(+2.1) 笔记 + 双轨 36 题",
                 "按《OS 补天计划》阶段 2：速览 Obsidian Ch1-2，完成 os-exercises 浙大专区 Ch1-2(+2.1) 16 题 + 王道 Ch1-2 20 题（含 Ch1 多空 1 题）。",
                 [act_local("Obsidian OS Ch1", "os-obs-1"), act_local("Obsidian OS Ch2", "os-obs-2"), act_web("OS Ch1 刷题", "https://dou307.github.io/os-exercises/#/ch/1", "exercise"), act_web("OS Ch2 刷题", "https://dou307.github.io/os-exercises/#/ch/2", "exercise")], "core"),
            task("d01-mg1", "mg", "evening", "21:10-22:40", 1.5,
                 "毛概阅卷红线吃透 + 选择题会议时间线起手",
                 "15min 读完《04 智云复习课精华整合》全部阅卷与答题红线；随后精背《01 选择题必背》导论与第 1-2 章会议著作时间线。",
                 [act_local("04 智云精华整合", "mg-zhiyun"), act_local("01 选择题必背", "mg-choice")], "core"),
            task("d01-ddl", "cn", "evening", "22:45-23:45", 0.5,
                 "DDL 核验：确认 Python 练习 10 (23:00) & 计网 Lab 6 (23:59) 提交",
                 "检查 PTA 练习 10 全部 11 题已保存/AC；确认学在浙大计网 Lab 6 已上传并回查状态；睡前 20min 复盘今日错题。",
                 [act_web("Python 练习10", "https://dou307.github.io/py-exercises/#/source/s16", "exercise")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2026-12-28",
        "weekday": "周一",
        "phase": "黄金夯实期",
        "theme": "CN Ch3 链路层硬骨头 + CV 主线一收官 & 同步本届考纲 + OS Ch3-4 + Python 补章",
        "alert": "追更节点：今日 16:15 CV 本届第 15 次复习课（课后第一时间核对本届最终考纲）；今日陈晓伟毛概本学期首场复习课出炉。",
        "tasks": [
            task("d02-cn3", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch3 数据链路层全攻（含反转回考 STP & 自适应树）",
                 "精读 Obsidian Ch3：成帧、海明距离/CRC、GBN/SR 滑动窗口（双向捎带 RTT+2T_frame）、CSMA/CD、802.11 RTS/CTS 暴露站、以太网/VLAN、STP 三步选举与自适应树搜索；刷通 cn-exercises Ch3。",
                 [act_local("Obsidian CN Ch3", "cn-obs-3"), act_local("许海涛 L16 STP补漏", "cn-xht-l16"), act_web("CN Ch3 刷题", "https://dou307.github.io/cn-exercises/#/ch/3", "exercise")], "must"),
            task("d02-cv2", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线一收官：Harris 补缺 + SIFT + RANSAC 概率 + 金字塔融合",
                 "看 88322 L04 视频 S3 补齐学在缺页（配 04a 课件），精读速通讲义主线一第 4-6 站；动手在草稿纸完整默写 Harris 矩阵 M 推导与 RANSAC 概率公式，做完对应历年真题（对照 05 详解）。",
                 [act_zy("S3 本届L04 Harris", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=1997451", "67:25-96:00"), act_local("04a Harris 补缺课件", "cv-harris-04a"), act_local("零基础速通讲义", "cv-causal"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d02-os2", "os", "evening", "19:00-21:00", 2.0,
                 "OS Ch3 进程 + Ch4 线程（59 题精确清零）",
                 "精读 Obsidian Ch3-4（五态图、fork/exec/wait 输出代码题、线程共享/私有项）；刷完 os-exercises 浙大 Ch3-4 全 34 题 + 王道 Ch3 15 题(含多空2) + Ch4 10 题。",
                 [act_local("Obsidian OS Ch3", "os-obs-3"), act_local("Obsidian OS Ch4", "os-obs-4"), act_web("OS Ch3 刷题", "https://dou307.github.io/os-exercises/#/ch/3", "exercise"), act_web("OS Ch4 刷题", "https://dou307.github.io/os-exercises/#/ch/4", "exercise")], "core"),
            task("d02-py1", "py", "evening", "21:10-22:40", 1.5,
                 "Python 补齐未学章：Ch6 函数 + Ch7 文件异常 + Ch8 OOP 理论",
                 "精读 Obsidian Ch6/7/8 与《考前速查与高频易错清单》（重点：可变默认参数、文件 r/w/a/with open、try-except-else-finally、__init__/self、冒泡/选择/二分手推）。",
                 [act_local("Obsidian Py Ch6", "py-obs-6"), act_local("Obsidian Py Ch7", "py-obs-7"), act_local("Obsidian Py Ch8", "py-obs-8"), act_local("Py 高频易错清单", "py-obs-cheat")], "core"),
            task("d02-sync", "cv", "evening", "22:45-23:55", 1.1,
                 "追更双检：CV 12-28 L15 本届最终划纲 + 毛概 01 选择题（3-4章）",
                 "30min 查看 CV 本届第 15 次复习课智云回放/字幕确认目标检测与分割是否保留；40min 背诵毛概《01 选择题必背》第 3-4 章。",
                 [act_local("CV 核心备考指南", "cv-guide"), act_local("毛概 01 选择题必背", "mg-choice"), act_zy("陈晓伟 12-28 新课", "https://classroom.zju.edu.cn/livingroom?course_id=85966&sub_id=2015240", "12-28回放")], "core", "追更节点"),
        ],
    },
    {
        "date": "2026-12-29",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "CN Ch4 网络层大头 + CV 主线二三维几何 + 超级追更日（四科末次复习课）",
        "alert": "超级追更日：高艺 CN L16 (SDN+总复习)、郑乾 TOC L16 (20题模考)、沈睿 Py L16 (删节表)、伍赛 OS L30 均于今日上课，晚间集中高效收割！",
        "tasks": [
            task("d03-cn4", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch4 网络层全面攻坚（跳过 5.6/5.7/5.8 省大把时间）",
                 "精读 Obsidian Ch4：CIDR/VLSM 聚合、最长前缀匹配、IPv4 首部三单位(1B/4B/8B)与分片、NAT/NAPT(Identification 不变)、ICMP、DV/RIP、LS/OSPF、BGP 热土豆、RPF、IPv6；刷通 cn-exercises Ch4。",
                 [act_local("Obsidian CN Ch4", "cn-obs-4"), act_web("CN Ch4 刷题", "https://dou307.github.io/cn-exercises/#/ch/4", "exercise")], "must"),
            task("d03-cv3", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线二彻底打穿：几何成像 + 张正友标定 + 双目/结构光/ICP",
                 "精读速通讲义主线二；手画练熟 4 张必考标准图（光圈景深、FOV、双目三角/Common FOV、结构光 bf/(f cot θ - x') 辅助线证法），练齐次投影矩阵与张正友 s.t. K>1 论证；卡壳处空降 A4/A5/A6 视频。",
                 [act_local("零基础速通讲义", "cv-causal"), act_zy("A4 张正友标定", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1810822", "75:00-96:00"), act_zy("A6 结构光官方图", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1813959", "15:00-45:00"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d03-os3", "os", "evening", "18:50-21:00", 2.1,
                 "OS Ch5 复盘 + Ch6-7 信号量 + Ch8 死锁（60 题）",
                 "精读 Obsidian Ch6-8（跳过 Monitor/CV！吃透 Bounded Buffer / Readers-Writers 信号量模板与银行家算法）；刷 os-exercises 浙大 Ch5 15题 + Ch6-8 15题 + 王道 Ch5/6-7/8 各 10 题（含 Ch5 多空 1）。",
                 [act_local("Obsidian OS Ch6", "os-obs-6"), act_local("Obsidian OS Ch7", "os-obs-7"), act_local("Obsidian OS Ch8", "os-obs-8"), act_web("OS Ch6 刷题", "https://dou307.github.io/os-exercises/#/ch/6", "exercise"), act_web("OS Ch8 刷题", "https://dou307.github.io/os-exercises/#/ch/8", "exercise")], "core"),
            task("d03-py2", "py", "evening", "21:10-22:45", 1.6,
                 "Python 沈睿历年阶段测四全通（42 理论 + 5 编程）",
                 "在 py-exercises 刷完沈睿历年阶段测四·理论 42 题（含 5 道 8/9 选 3）与实验 5 题（重点：统计选课人数两届连考），核对 12-29 沈睿 L16 删节表。",
                 [act_web("阶段测四·理论 42题", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"), act_web("阶段测四·实验 5题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"), act_zy("沈睿 L16 删节表", "https://classroom.zju.edu.cn/livingroom?course_id=86924", "12-29回放")], "core"),
            task("d03-zy", "cn", "evening", "22:50-24:00", 1.1,
                 "追更收割：高艺 CN L16 (SDN+划纲) & 伍赛 OS L30 重点记录",
                 "2x 速览高艺 87042 L16（重点记录 SDN 考法与命题人最后口头提示）及伍赛 OS L30 复习重点；郑乾 TOC L16 20 题留作 01-05 专项模考。",
                 [act_zy("高艺 CN L16", "https://classroom.zju.edu.cn/livingroom?course_id=87042", "12-29回放"), act_zy("伍赛 OS L30", "https://classroom.zju.edu.cn/livingroom?course_id=86634", "12-29回放")], "must", "追更节点"),
        ],
    },
    {
        "date": "2026-12-30",
        "weekday": "周三",
        "phase": "黄金夯实期",
        "theme": "CN Ch5 传输层核心 + CV 主线三 & PCA + OS Ch9-10 虚存 + 毛概肖1000刷题",
        "alert": None,
        "tasks": [
            task("d04-cn5", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch5 传输层全透（TCP 三握四挥/RTT/拥塞控制，排除 +3 MSS 与 BBR）",
                 "精读 Obsidian Ch5：UDP 伪首部、TCP 首部与 11 状态、韩劲松 seq/ack 口诀「零变新、非零加一、加一不变」、Jacobson α 乘旧 SRTT 陷阱、未发满整窗不+1 陷阱、Reno 锯齿大题与 Nagle/SWS；刷通 cn-exercises Ch5。",
                 [act_local("Obsidian CN Ch5", "cn-obs-5"), act_web("CN Ch5 刷题", "https://dou307.github.io/cn-exercises/#/ch/5", "exercise")], "must"),
            task("d04-cv4", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线三（光流 + 分割）+ 主线四前半（PCA 推导 / Eigenface / BoW）",
                 "精读速通讲义主线三与主线四第 1-2 站；看 88322 L09 A7（光流与理发店错觉）+ 夏班 S7（K-means 前中后/Mean Shift/Graph Cuts）；亲手推导一遍 PCA Var(z1)=a^T S a 区分随机变量分量，刷对应真题。",
                 [act_local("零基础速通讲义", "cv-causal"), act_zy("A7 本届光流", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2005406", "79:34-98:23"), act_zy("S7 夏班分割串联", "https://classroom.zju.edu.cn/livingroom?course_id=70439&sub_id=1519115", "00:10-22:48"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d04-os4", "os", "evening", "19:00-21:15", 2.2,
                 "OS Ch9 复盘 + Ch10 虚拟内存（60 题；盯紧初始填满缺页与 COW）",
                 "精读 Obsidian Ch10（吃透页面置换勿漏初始填满缺页、COW 双口径、Belady 异常、工作集与抖动）；刷 os-exercises 浙大 Ch9 全 20 题 + Ch10 10 题 + 王道 Ch9(15含多空1) + Ch10(15)。",
                 [act_local("Obsidian OS Ch9", "os-obs-9"), act_local("Obsidian OS Ch10", "os-obs-10"), act_web("OS Ch9 刷题", "https://dou307.github.io/os-exercises/#/ch/9", "exercise"), act_web("OS Ch10 刷题", "https://dou307.github.io/os-exercises/#/ch/10", "exercise")], "core"),
            task("d04-mg2", "mg", "evening", "21:25-23:55", 2.4,
                 "毛概选择题 5-8 章背完 + 校内刷题器刷肖 1000 毛概 1-150 题",
                 "精背《01 选择题必背》第 5-8 章 + 庞虎词根秒杀诀 + 10 大隐蔽坑；随后打开 study.zjueva.net 刷肖 1000 毛概部分前 150 题（只做毛概，不做习概）。",
                 [act_local("01 选择题必背", "mg-choice"), act_web("校内思政刷题器", "https://study.zjueva.net", "exercise")], "core"),
        ],
    },
    {
        "date": "2026-12-31",
        "weekday": "周四",
        "phase": "黄金夯实期",
        "theme": "大模型刚需点名课 + TOC Ch1-2 正则语言全穿 + OS Ch11/13 + Python 错题",
        "alert": "刚需到课：10:00-12:25 大模型 LDSDT 点名课（确认 A/B 队友进度，动态调整 6h 占位）；23:59 核验提交 B/S 性能对比作业！",
        "tasks": [
            task("d05-toc0", "toc", "morning", "08:00-09:40", 1.6,
                 "TOC 考纲摸底 + Ch1 集合/关系/可数性速通",
                 "速览《期末考点与题型速查手册》四师红线与勘误红榜，精读 Obsidian TOC Ch1（可数/不可数对角线、等价关系、闭包），做完 26-27 郑乾 Quiz 1 前半基础题。",
                 [act_local("TOC 考点速查手册", "toc-handbook"), act_local("Obsidian TOC Ch1", "toc-obs-1"), act_local("26-27 郑乾 Quiz1-2", "toc-zq-40")], "core"),
            task("d05-ldsdt-cls", "ldsdt", "morning", "09:50-12:30", 2.5,
                 "【必到】大模型 LDSDT 点名课 + 与队友 A/B 对齐期末报告素材",
                 "按时签到不漏点名；课间确认 A/B 队友最终代码/实验日志交付时间，确认 01-01/01-02 预留的 6h 占位是否需要加减（可直接在总控台增删任务）。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "刚需到课"),
            task("d05-toc2", "toc", "afternoon", "13:15-17:30", 4.2,
                 "TOC Ch2 有限自动机与正则语言彻底打穿",
                 "精读 Obsidian TOC Ch2（DFA/NFA 子集构造含空集死态、最小化 Myhill-Nerode、RE 互转、正则泵引理与封闭性陷阱）；刷《专题_正则语言判断与证明题集》高频题 + 看金小刚 L08 期中卷诊断（xwx^R / a^mb^n 等 6 陷阱）。",
                 [act_local("Obsidian TOC Ch2", "toc-obs-2"), act_local("正则语言专题题集", "toc-regular"), act_local("24-25 金小刚期中卷", "toc-jxg-mid"), act_zy("金小刚 L08 期中诊断", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1399964", "52:00-70:51")], "must"),
            task("d05-os5", "os", "evening", "19:00-20:45", 1.7,
                 "OS Ch11 磁盘调度(必考!) + Ch13 文件接口（40 题）",
                 "精读 Obsidian Ch11（重点吃透 SCAN/LOOK/C-SCAN/C-LOOK 端点与单双向服务、多盘面、RAID 0-6/swap）+ Ch13；刷浙大 Ch11(5)+Ch13(10)+Ch14(10) 与王道 Ch11(10)+Ch13(5)。",
                 [act_local("Obsidian OS Ch11", "os-obs-11"), act_local("Obsidian OS Ch13", "os-obs-13"), act_web("OS Ch11 刷题", "https://dou307.github.io/os-exercises/#/ch/11", "exercise"), act_web("OS Ch13 刷题", "https://dou307.github.io/os-exercises/#/ch/13", "exercise")], "core"),
            task("d05-py3", "py", "evening", "20:55-22:50", 1.9,
                 "Python 历史错题清零 + 23-24 理论卷 & 平行班理论题库",
                 "清空 py-exercises 本人历史错题（盯紧 7 道扣分惯性坑），刷完 23-24 理论期末卷 (20题) 与 25-26 平行班理论题库。",
                 [act_web("本人历史错题", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_web("23-24 理论期末卷", "https://dou307.github.io/py-exercises/#/source/cc98_2324_final", "exercise"), act_web("25-26 平行班理论", "https://dou307.github.io/py-exercises/#/source/cc98_2526_parallel", "exercise")], "core"),
            task("d05-bs-ddl", "ldsdt", "evening", "22:55-23:45", 0.5,
                 "DDL 核验：检查并上传 B/S 性能对比作业（23:59 截止）",
                 "打开 perf-lab 核查实验 zip 与报告完整性，上传学在浙大并确认状态变为「已交」。",
                 [act_local("打开 BS perf-lab 目录", "bs-perf-dir")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2027-01-01",
        "weekday": "周五",
        "phase": "黄金夯实期",
        "theme": "元旦全天攻坚：CN Ch6-7 & SDN 收尾 + CV 深度/BP/Attention + LDSDT 2h + OS 全书首轮收官",
        "alert": "元旦全天无课（净冲刺 12.5h+）：今日完成 CN 全 7 章+SDN、CV 全 4 条主线、OS 全 15 章首轮覆盖三连里程碑！",
        "tasks": [
            task("d06-cn67", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch6 应用层 + Ch7 网络安全（必考8-10分）+ SDN 专题全清",
                 "精读 Obsidian Ch6（DNS 迭代/递归、HTTP 持续/流水线、SMTP/POP3、Base64 STF5）与 Ch7 + 韩劲松第 8 章 50 页实拍（RSA p=17,q=11 手算、先私钥签名再公钥加密、PKI/TLS/IPsec 概念）+ SDN；刷通 cn-exercises Ch6 & Ch7。",
                 [act_local("Obsidian CN Ch6", "cn-obs-6"), act_local("Obsidian CN Ch7", "cn-obs-7"), act_local("韩劲松第8章50页", "cn-sec-50p"), act_web("CN Ch6 刷题", "https://dou307.github.io/cn-exercises/#/ch/6", "exercise"), act_web("CN Ch7 刷题", "https://dou307.github.io/cn-exercises/#/ch/7", "exercise")], "must"),
            task("d06-cv5", "cv", "afternoon", "13:00-16:00", 3.0,
                 "CV 主线四收官：全局卷积 Softmax + BP 手算 + CNN 参数 + Training Tips & Self-Attention",
                 "看 S6（75059 L09 BP 官方两题手算，亲手算完！）+ S4/S5（75059 L16 Self-Attention/GNN + BN 改 Loss Landscape/Momentum），读完速通讲义主线四第 3-4 站，练熟 CNN 权重 vs 连接数手算。",
                 [act_zy("S6 BP计算图两原题", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1807568", "36:00-57:00"), act_zy("S4/S5 Attention+BN", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "10:00-62:00"), act_local("零基础速通讲义", "cv-causal")], "must"),
            task("d06-ldsdt1", "ldsdt", "afternoon", "16:10-18:10", 2.0,
                 "【弹性占位 2/6h】大模型 LDSDT 期末技术报告骨架与数据汇集",
                 "按课程网站模板搭好技术报告结构，整合 A/B 队友会话记录与实验指标图表；若 12-31 确认工作量变化可随时调增/缩短。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d06-os6", "os", "evening", "19:00-21:30", 2.5,
                 "OS Ch14 变参两级索引 + Ch15 (ext2/VFS) + Ch12 I/O（60 题 · 全书首轮覆盖！）",
                 "精读 Obsidian Ch14/15/12（伍赛重点：两级/混合索引变参块大小算最大文件与访盘 I/O）；刷浙大 Ch14余4 + Ch15(3) + Ch12(2) + Ch6-8续21 = 30 题 + 王道 Ch14(15)+Ch12(15)。",
                 [act_local("Obsidian OS Ch14", "os-obs-14"), act_local("Obsidian OS Ch15", "os-obs-15"), act_local("Obsidian OS Ch12", "os-obs-12"), act_web("OS Ch14 刷题", "https://dou307.github.io/os-exercises/#/ch/14", "exercise"), act_web("OS Ch12 刷题", "https://dou307.github.io/os-exercises/#/ch/12", "exercise")], "must"),
            task("d06-cv-qa", "cv", "evening", "21:40-23:45", 2.0,
                 "CV 推导总验收：看 S2 期末答疑 + 刷 2017/2019 早年真题",
                 "看 75059 L16 S2 期末答疑（79:00-106:00，核对全部必考推导细节），动手做 2017-2019 早年真题并对照 05 详解逐题纠偏。",
                 [act_zy("S2 潘纲推导答疑", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "79:00-106:00"), act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "core"),
        ],
    },
    {
        "date": "2027-01-02",
        "weekday": "周六",
        "phase": "黄金夯实期",
        "theme": "TOC Ch3 CFG/PDA/强版泵引理 + LDSDT 报告定稿 (4/6h) + OS 浙大203题清零 + 毛概肖1000完结",
        "alert": "目标提前交稿：今日下午用 4h 占位完成大模型 LDSDT 期末技术报告定稿导出 PDF，彻底甩掉非统考负担！",
        "tasks": [
            task("d07-toc3", "toc", "morning", "08:00-12:00", 4.0,
                 "TOC Ch3 上下文无关语言 + PDA + 强版 CFL 泵引理 (|vxy|≤n)",
                 "精读 Obsidian TOC Ch3 + 顾实 Ch3 补页（看 87047 L11 03:40-14:48 强版泵引理）；吃透原书必考证明 Lemma 3.4.1 (CFG↔PDA)；刷 26-27 郑乾 Quiz 1-2 (40题) 中全部 Ch1-Ch3 题与 24-25 郑乾 Quiz 2 6 道高难计数陷阱。",
                 [act_local("Obsidian TOC Ch3", "toc-obs-3"), act_local("顾实 Ch3 强版泵补页", "toc-gs-ch3"), act_zy("顾实 L11 强版泵引理", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100", "03:40-14:48"), act_local("26-27 郑乾 40题", "toc-zq-40")], "must"),
            task("d07-ldsdt2", "ldsdt", "afternoon", "13:00-17:00", 4.0,
                 "【弹性占位 6/6h】大模型 LDSDT 期末技术报告撰稿定稿 & 导出 PDF",
                 "完成全文撰稿、实验结果分析表、排版校对并导出最终 PDF；检查无误后可直接提前上传学在浙大（原 DDL 01-03 23:59）。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d07-os7", "os", "evening", "18:50-21:20", 2.5,
                 "OS 浙大作业小测 203 题精确清零！+ 王道 22 题 + 精看 23-24 回忆卷",
                 "清完浙大专区剩余 38 题（Ch1-2 余10 + Ch5 余10 + Ch6-8 余7 + Ch10 余11 → 203 题 100% 闭环！）+ 王道核心章新题 22 题；精看 23-24 回忆卷 7 图 PDF。",
                 [act_web("OS 浙大专区", "https://dou307.github.io/os-exercises/#/zju", "exercise"), act_local("23-24 OS 7图回忆卷", "os-exam-2324")], "must"),
            task("d07-mg3", "mg", "evening", "21:30-23:55", 2.4,
                 "毛概肖 1000 151-300 题清零 + 精背第 2/3 章简答与辨析 1-12",
                 "在 study.zjueva.net 刷完肖 1000 毛概后 150 题（整理错题陷阱）；开始精背《02 主观题高频必背》第 2、3 章高频简答与前 12 道辨析标准答案。",
                 [act_web("校内思政刷题器", "https://study.zjueva.net", "exercise"), act_local("02 主观题高频必背", "mg-essay")], "core"),
        ],
    },
    {
        "date": "2027-01-03",
        "weekday": "周日",
        "phase": "黄金夯实期",
        "theme": "CN LKJ100 全清 + TOC Ch4 图灵机与原始递归 + OS A4 初稿 V1 + Python 编程专题",
        "alert": "硬 DDL 核验（23:59）：大模型 LDSDT 期末技术报告 PDF + 计网 hw6 均于今晚截止，21:30 前务必完成学在浙大上传回查！",
        "tasks": [
            task("d08-cn-lkj", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 核心题库突破：LKJ 核心英文百题 (100 题) 100% 刷通！",
                 "在 cn-exercises 直刷 LKJ 核心英文百题全 100 题，卡壳题立即对照 TH讠NK 162 处批注解析 PDF，并记下陌生英文网络术语；顺手核对韩劲松班 hw6。",
                 [act_web("CN LKJ100 在线刷", "https://dou307.github.io/cn-exercises/#/zju/lkj100", "exercise"), act_local("LKJ100 批注解析PDF", "cn-lkj100"), act_local("韩劲松班 hw1-6", "cn-hjs-hw")], "must"),
            task("d08-toc4", "toc", "afternoon", "13:00-17:30", 4.3,
                 "TOC Ch4 图灵机 + UTM 三带编码 + 原始递归 / μ-递归全透",
                 "精读 Obsidian TOC Ch4 + 顾实 Ch4 补全课件；看金小刚 65571 L15（UTM 二进制最小四码字 + 三带 U' 运行），掌握格局三大规范、宏子机器组合、教材 a^nb^nc^n Bug 与原始递归 vs μ-递归对角线证法。",
                 [act_local("Obsidian TOC Ch4", "toc-obs-4"), act_local("顾实 Ch4 补全课件", "toc-gs-ch4"), act_zy("金小刚 L15 UTM+停机", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879", "41:18-89:00"), act_local("金小刚 Ch4.5-5 原版", "toc-jxg-ch45")], "must"),
            task("d08-os8", "os", "evening", "19:00-21:15", 2.2,
                 "OS 定制 3 张双面 A4 初稿 (V1) + 44 题",
                 "以 THiNK 可编辑 Word（对照 NoughtQ PDF）搭出 6 面 A4 初稿 V1（必抄 Bounded Buffer/R-W 信号量、死锁四要素、磁盘四算法、变参 inode，留 1/3 空白给错题）；刷浙大历年综合前 6 题 + 王道薄弱章 38 题。",
                 [act_local("A4 底板目录", "os-a4-dir"), act_local("OS A4 六面蓝图", "os-plan"), act_web("OS 历年综合专题", "https://dou307.github.io/os-exercises/#/zju/zju-past-constructed", "exercise")], "core"),
            task("d08-py4", "py", "evening", "21:25-23:15", 1.8,
                 "Python 实验 30 分编程专项：历年实验真题 + 高频四类模板默写",
                 "对照《期末 30 分编程题高频套路与模板速查》，在 py-exercises 刷完历年实验真题 + 精选改编题 + 浙大版高频（求和/字符串清洗/字典统计/多关键字排序）。",
                 [act_local("编程高频模板速查", "py-templates"), act_web("历年实验真题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise"), act_web("浙大版 95 题库", "https://dou307.github.io/py-exercises/#/source/book", "exercise")], "core"),
            task("d08-ddl", "ldsdt", "evening", "23:20-23:50", 0.4,
                 "DDL 终检：确认 LDSDT 期末技术报告 & CN hw6 均已提交",
                 "登录学在浙大核查两项 23:59 截止作业均为「已交」且附件无损坏。",
                 [act_local("LDSDT 目录", "ldsdt-dir"), act_local("韩劲松班 hw6", "cn-hjs-hw")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2027-01-04",
        "weekday": "周一",
        "phase": "黄金夯实期",
        "theme": "TOC Ch5 不可判定性与归约压轴 + CV 2021-2023 真题 + 伍赛/毛概末课追更",
        "alert": "元旦调休周一补周四课：下午伍赛 OS L31 最后复习课 & 毛概陈晓伟/陶俊怡最后复习课，晚间同步最终范围并更新 OS A4 V1！",
        "tasks": [
            task("d09-toc5", "toc", "morning", "08:00-12:00", 4.0,
                 "TOC Ch5 不可判定性与归约压轴（禁用一句 Rice，吃透五要素！）",
                 "精读 Obsidian TOC Ch5 + 顾实 Ch5 补全课件；看郑乾 87205 L15（归约压轴与 R/RE/非RE 分类直觉）+ 金小刚 65571 L16（归约方向铁律 + Rice M_e/M*/M** 通用证法）；死磕 COMP481 官方详解前半。",
                 [act_local("Obsidian TOC Ch5", "toc-obs-5"), act_local("顾实 Ch5 补全课件", "toc-gs-ch5"), act_zy("郑乾 L15 归约分类", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639", "09:40-66:00"), act_local("COMP481 官方详解", "toc-comp481")], "must"),
            task("d09-cv6", "cv", "afternoon", "13:00-16:30", 3.5,
                 "CV 真题实战：闭卷手写 2020-2023 三场历年回忆卷",
                 "合上讲义，按题干手写推导、画图、BP 计算图与 CNN 参数算题（覆盖 2020-2023 三场），逐题对照《05 历年真题逐题满分详解》用红笔标出漏分点。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d09-os9", "os", "afternoon", "16:40-18:10", 1.5,
                 "OS 追看伍赛 L31 最后复习课 + 更新 A4 V1",
                 "课后 1.5x 速看伍赛 L31 最后复习课（确认全部考点删减与大题提示），立刻将新重点补入 A4 初稿 V1。",
                 [act_zy("伍赛 L31 最后复习课", "https://classroom.zju.edu.cn/livingroom?course_id=86634", "01-04回放"), act_local("A4 底板目录", "os-a4-dir")], "core", "追更节点"),
            task("d09-os10", "os", "evening", "19:00-20:45", 1.7,
                 "OS 历年综合后 6 题清零 (12/12) + 王道查漏 35 题",
                 "至此阶段 2 全部完成：浙大作业/小测/综合 215 题清零（仅留 24-25 整卷 36 题待 01-12 晚盲考），王道 245 道新题达成！",
                 [act_web("OS 历年综合专题", "https://dou307.github.io/os-exercises/#/zju/zju-past-constructed", "exercise"), act_web("OS 练习站查漏", "https://dou307.github.io/os-exercises/", "exercise")], "core"),
            task("d09-mg4", "mg", "evening", "21:00-23:50", 2.8,
                 "毛概同步 01-04 末课最终范围 + 精背导论/1/4/6章简答与辨析 13-23",
                 "15min 核对陶俊怡/陈晓伟 01-04 末课最终主观题章节范围；精背《02 主观题高频必背》导论、第 1/4/6 章核心简答与第 13-23 道高危辨析（含 5 道智云全员翻车辨析！）。",
                 [act_zy("陶俊怡 01-04 末课", "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214", "01-04回放"), act_local("02 主观题高频必背", "mg-essay")], "must"),
        ],
    },
    {
        "date": "2027-01-05",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "CN 许海涛/陆魁军题库全清 + TOC COMP481 收官 & 郑乾20题模考 + Python 首次全真模考",
        "alert": "黄金夯实期最后一天！今日完成 CN 全题库收官、TOC 65页精华+郑乾20题模考、Python 全真模考，明日起转入「考前双科封顶决战期」！",
        "tasks": [
            task("d10-cn-zju", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 浙大平行班作业小测全清（xht-quiz 20 + xht-hw 70 + lkj-hw 24）",
                 "在 cn-exercises 刷完许海涛小测/作业与陆魁军 22fall 大题（含 7 连十六进制抓包单选），快速过一遍韩劲松本班 hw1-6 53 题，确保 CN 879 题库核心全通！",
                 [act_web("许海涛小测 (20)", "https://dou307.github.io/cn-exercises/#/zju/xht-quiz", "exercise"), act_web("许海涛作业 (70)", "https://dou307.github.io/cn-exercises/#/zju/xht-hw", "exercise"), act_web("陆魁军大题 (24)", "https://dou307.github.io/cn-exercises/#/zju/lkj-hw", "exercise")], "must"),
            task("d10-toc6", "toc", "afternoon", "13:00-17:30", 4.3,
                 "TOC 全面合拢：COMP481 后半 + 65页名师合集 + 追看 12-29 郑乾 20 题闭卷模考",
                 "清完 COMP481 官方详解后半，快刷《全校名师期末复习要点与刷题精华合集》65 页并吃透 8 个原书必考定理证明骨架；空降看 12-29 郑乾 L16（20 题全书闭卷模拟小测 + 讲评）。",
                 [act_local("COMP481 官方详解", "toc-comp481"), act_local("全校名师 65 页精华", "toc-65p"), act_zy("郑乾 12-29 20题模考", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194", "12-29回放"), act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d10-py5", "py", "evening", "19:00-21:20", 2.3,
                 "Python 首次 120 分钟全真限时模拟（70min 理论 + 50min 3题实验）",
                 "严格按 01-12 考场节奏在 py-exercises 跑一遍「期末理论 70 分仿真」+「50 分钟 3 题实验仿真」，演练 dir()/help()/exit(0) 调试招式，记录耗时与错题。",
                 [act_web("理论 70 分仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"), act_web("实验 50 分钟仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise")], "must"),
            task("d10-os-warm1", "os", "evening", "21:30-22:10", 0.6,
                 "OS 碎片保温 (1/7)：浙大错题 10 题 + 王道未做新题 15 题",
                 "保持题感不断电，连错 2 次的概念直接补进 A4 V1 防坑区。",
                 [act_web("OS 错题与新题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
            task("d10-mg-rev", "mg", "evening", "22:15-23:55", 1.6,
                 "毛概 1.5x 看伏佳佳/陈晓伟样题精讲，定死高分答题范式",
                 "重点看伏佳佳 82629 L12 样题标答结构与陈晓伟 82042 L13 A3 答题纸示范，把「显性分点 + 政治规范词 + 写满篇幅」刻进肌肉记忆。",
                 [act_zy("伏佳佳 9道样题", "https://classroom.zju.edu.cn/livingroom?course_id=82629&sub_id=1941493", "47:48-74:44"), act_local("陈晓伟样卷答题纸", "mg-cxw-sample")], "core"),
        ],
    },

    # ===================== PHASE 2: 首考双线封顶期 (01-06 ~ 01-09) =====================
    {
        "date": "2027-01-06",
        "weekday": "周三",
        "phase": "考前封顶决战",
        "theme": "CV 封顶决战（最新 2024/2025 闭卷模考）+ 毛概 9 大论述母题与真题启动",
        "alert": "距离首考 CV (01-08) 仅 2 天、毛概 (01-09) 仅 3 天！今明两天重兵封顶 CV + 毛概，同时用 30min/日 守住 OS/CN/Python 题感。",
        "tasks": [
            task("d11-cv-mock1", "cv", "morning", "08:00-12:00", 4.0,
                 "CV 闭卷全真限时模考：2024 & 2025 最新两场完整回忆卷（91 题清零！）",
                 "严格闭卷各限 90 分钟手写 2024 与 2025 两场最新真题（全覆盖 Harris、张正友、结构光、光流、PCA、BP 计算图、CNN 参数、BN 与 Self-Attention），逐题对照《05 详解》逐项扣分复盘。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d11-cv-patch", "cv", "afternoon", "13:00-16:30", 3.5,
                 "CV 错题清零 + 14 章概念简答得分话术精背",
                 "逐项消灭全部 7 场 91 题中的失分推导与画图；精背《01 期末核心备考指南》中的高频概念题得分点（Marr、格式塔、边缘 4 不连续、Canny 5 步、SIFT 4 步、Bias-Variance、CNN vs Attention/GNN）。",
                 [act_local("CV 核心备考指南", "cv-guide"), act_local("2022 核心背诵17页", "cv-note-2022")], "must"),
            task("d11-os-warm2", "os", "afternoon", "16:45-17:30", 0.7,
                 "OS 碎片保温 (2/7) + CN 术语 15 分钟扫盲",
                 "os-exercises 浙大错题 10 + 王道新题 15；睡前/饭前顺手扫 15 分钟 CN 端口与缩写表。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise"), act_local("CN 端口速记", "cn-ports")], "core"),
            task("d11-mg5", "mg", "evening", "19:00-23:55", 4.8,
                 "毛概猛攻：背完 9 大材料论述母题 + 限时刷 23-24/24-25 两套精校卷",
                 "重点背透《02 主观题高频必背》9 大材料论述母题（尤其第 9 母题 26-27 跨章「党的建设」与「十五五五力跃升」），随后限时完成《03 历年真题全集》前 3 学期卷并逐题核对勘误解析。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("03 6学期真题精校", "mg-exams")], "must"),
        ],
    },
    {
        "date": "2027-01-07",
        "weekday": "周四",
        "phase": "考前封顶决战",
        "theme": "CV 考前最终演练（零盲区）+ 毛概最新 3 套真题 + Python/OS 保温",
        "alert": "明天下午 14:00 首考计算机视觉！今晚务必把 CV 所有必考推导和画图练到提笔就写，23:30 前结束保持好状态。",
        "tasks": [
            task("d12-cv-final1", "cv", "morning", "08:00-12:00", 4.0,
                 "CV 考前核心大题无提示盲默（7 大推导 + 5 张图 + 4 类数值算题）",
                 "一张白纸盲默：① Harris 矩阵 M & R；② RANSAC 概率；③ 张正友 2NK≥6K+4 (K>1)；④ 双目视差/FOV/光圈景深；⑤ 结构光 bf/(f cot θ - x')；⑥ 光流单点方程；⑦ PCA 协方差推导 + BP 计算图 + CNN 权重/连接数 + Self-Attention 矩阵式。",
                 [act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d12-cv-final2", "cv", "afternoon", "13:00-15:30", 2.5,
                 "CV 对照 25-26 L14/L16 官方复习 PPT 逐页查漏 + 7 条避坑清单过目",
                 "快速翻一遍 25-26 L14 复习提纲 PPT 与 L16 答疑 PPT（对照 12-28 本届最新删减），确保零盲区、零符号笔误。",
                 [act_local("25-26 L14 复习PPT", "cv-review-2526-l14"), act_local("25-26 L16 答疑PPT", "cv-review-2526-l16")], "must"),
            task("d12-py-warm", "py", "afternoon", "15:45-17:30", 1.7,
                 "Python 剩余理论新题清扫 + OS 碎片保温 (3/7)",
                 "1.2h 扫清 py-exercises 剩余理论弱项与 mbq 29 页笔记易错点；30min 完成 OS 保温 25 题（浙大错题 10 + 王道新题 15）。",
                 [act_web("Python 练习站", "https://dou307.github.io/py-exercises/", "exercise"), act_local("mbq 29页理论笔记", "py-mbq-29p"), act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
            task("d12-mg6", "mg", "evening", "19:00-23:30", 4.3,
                 "毛概最新 3 套真题（含 25-26 春夏全卷 & 海宁卷）+ 伏佳佳全章盖答案自测",
                 "限时刷完《03 历年真题全集》剩余 3 学期最新回忆卷；拿《伏佳佳全章自测 PDF》盖住答案快速口头自检，圈出还不熟的简答/辨析留给明晚考完 CV 集中突击。",
                 [act_local("03 6学期真题精校", "mg-exams"), act_local("伏佳佳全章自测", "mg-fjj-quiz"), act_local("01 选择题必背", "mg-choice")], "must"),
        ],
    },
    {
        "date": "2027-01-08",
        "weekday": "周五",
        "phase": "考试周决战",
        "theme": "【统考 #1】计算机视觉 14:00-16:00 → 考后晚间毛概总决战！",
        "alert": "统考 #1：计算机视觉 14:00-16:00（玉泉校区，提前 20 分钟带证件/黑色签字笔/直尺入场）。考完即刻切换毛概终极背诵！",
        "tasks": [
            task("d13-cv-pre", "cv", "morning", "08:00-12:00", 3.8,
                 "CV 考前最后 4 小时：只看速通讲义 + 错题红笔 + 5 张标准图",
                 "不再刷偏题怪题！把 7 大推导、5 张图、BN/BP/Self-Attention 精准踩分句与 7 条考前避坑再过一遍，12:00 吃午饭+小憩 30min。",
                 [act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d13-exam-cv", "cv", "afternoon", "13:30-16:15", 2.5,
                 "🔥 统考 #1：计算机视觉（14:00-16:00）",
                 "全主观闭卷大题：字迹清晰、公式先写定义再推导、画图必标坐标轴与光心/辅助线、计算题分步写式防粗心扣分！",
                 [], "must", "正式考试"),
            task("d13-mg-sprint1", "mg", "evening", "17:00-23:45", 5.8,
                 "毛概终极总决战：全 6 套错题清零 + 23 辨析 + 9 母题 + 四大章手绘导图",
                 "考完 CV 休整 45min 立刻开干：① 逐道过完 23 道高频辨析（死守禁写「片面」）；② 默背 9 大论述母题与高频简答；③ 复刷全 6 套回忆卷客观错题与《01 选择题必背》高频陷阱；④ 查清并记牢教务名单原序号！",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("01 选择题必背", "mg-choice"), act_local("03 6学期真题精校", "mg-exams"), act_local("鱼小象四大章导图", "mg-yxx-maps")], "must"),
            task("d13-os-warm4", "os", "evening", "23:45-24:10", 0.4,
                 "OS 碎片保温 (4/7)：快速 25 题打卡（可选，累则合并至明日）",
                 "保持 OS 题感不断线，15 题王道新题 + 10 题错题。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "flex"),
        ],
    },
    {
        "date": "2027-01-09",
        "weekday": "周六",
        "phase": "考试周决战",
        "theme": "【统考 #2】毛概 14:00-16:00 → 核验交 TOC HW2 → 晚间全面切入 CN 36h 总决战！",
        "alert": "统考 #2：毛概 14:00-16:00（A3 答题纸左上角必填：任课老师 + 上课时间 + 教务名单原序号！）；今晚 23:59 计算理论 HW2 截止！",
        "tasks": [
            task("d14-mg-pre", "mg", "morning", "08:00-12:30", 4.3,
                 "毛概考前最后 4.5 小时全盘极速扫描",
                 "① 拿《4 页目录框架自检版》逐节盲背查漏；② 过会议著作时间线 + 10 大隐蔽坑；③ 8 分钟听王晓梅 74781 L13 阅卷避坑；④ 速览《巳汜万能套话导图》与鱼小象 4 张导图；12:30 午餐休整。",
                 [act_local("4页目录自检版", "mg-tree-4p"), act_local("01 选择题必背", "mg-choice"), act_zy("王晓梅 8min 阅卷避坑", "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575", "31:35-39:20"), act_local("巳汜万能套话图", "mg-taohua")], "must"),
            task("d14-exam-mg", "mg", "afternoon", "13:30-16:15", 2.5,
                 "🔥 统考 #2：毛概（14:00-16:00）",
                 "先填好左上角原序号与上课时间；辨析严禁写「片面」；简答写满 4-6 行、两道论述均衡留足 30 分钟以上，用足 2 小时不提前交卷！",
                 [], "must", "正式考试"),
            task("d14-toc-hw2", "toc", "afternoon", "16:45-17:15", 0.5,
                 "DDL 核验：检查并上传计算理论 HW2（23:59 截止）",
                 "打开本地 12 页排版 PDF 确认无误后上传学在浙大，确认状态「已交」。",
                 [act_local("打开 TOC HW2 PDF", "toc-hw2-pdf")], "ddl", "DDL 核验"),
            task("d14-cn-sprint1", "cn", "evening", "18:30-23:25", 4.8,
                 "CN 36 小时总决战启动：限时模考 25-26 & 24-25 计院真题 + 五大低分率陷阱清零",
                 "闭卷限时做完 25-26 秋冬 & 24-25 秋冬两场计院回忆卷（无计算器手算！），逐条复盘邱劲松 GradeBook 五大 31%-59% 低分率陷阱与许海涛 L16 补漏（STP/自适应树/海明距离）。",
                 [act_local("25-26 计院回忆卷", "cn-exam-2526"), act_local("24-25 计院回忆卷", "cn-exam-2425"), act_local("智云全10师考情与陷阱", "cn-zhiyun")], "must"),
            task("d14-os-warm5", "os", "evening", "23:30-24:00", 0.5,
                 "OS 碎片保温 (5/7)：浙大错题 10 + 王道新题 15",
                 "快速完成每日 25 题保温打卡。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
        ],
    },

    # ===================== PHASE 3: 硬核三连考总决战 (01-10 ~ 01-12) =====================
    {
        "date": "2027-01-10",
        "weekday": "周日",
        "phase": "考试周决战",
        "theme": "CN (4.5学分) 决战主战场全天拉满 + 晚间 TOC 预热 + OS 保温",
        "alert": "明天 10:30 考 4.5 学分重头戏《计算机网络》（全英闭卷无计算器）！今天集中火力把 CN 全真卷、错题本与五大计算题彻底打穿。",
        "tasks": [
            task("d15-cn-mock", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 历年真题二连击（23-24 / 21-22 / 18-19 A卷）+ 两套 40 题全英仿真模考",
                 "先刷 23-24、21-22 与 18-19 A 卷大题，再用 cn-exercises 跑两套「40 题浙大计院英文仿真」练全英文读题速度（目标 ≥ 90%）。",
                 [act_local("历年回忆卷导航", "cn-exam-nav"), act_web("CN 40题英文仿真", "https://dou307.github.io/cn-exercises/#/exam", "exercise")], "must"),
            task("d15-cn-calc", "cn", "afternoon", "13:00-17:30", 4.3,
                 "CN 无计算器五大计算大题手算清零 + 全站错题本清零 + SDN/网络安全总复盘",
                 "手算练熟：① Nyquist/Shannon(先转 dB 取小)；② 子网划分/路由聚合/IPv4 分片(1B/4B/8B)；③ GBN/SR 效率与 TCP 拥塞锯齿/Jacobson RTT；④ RSA 手算与 Base64 编码；⑤ Wireshark 16 进制抓包逐跳转发。随后清空 cn-exercises #/wrong 错题本。",
                 [act_web("CN 全站错题清零", "https://dou307.github.io/cn-exercises/#/wrong", "exercise"), act_local("核心考点与易混点精编", "cn-core"), act_local("网络安全专题PDF", "cn-sec-pdf")], "must"),
            task("d15-cn-wrap", "cn", "evening", "19:00-21:00", 2.0,
                 "CN 考前速记收口：一二的夏季 14 页突击 + 中英术语/端口全过",
                 "精过《一二的夏季 14 页考前突击》与《中英文术语与端口号速查表》，彻底扫清生词障碍（如 piggybacking / exposed station / fragmentation / non-persistent）。",
                 [act_local("一二的夏季 14页突击", "cn-sprint-14p"), act_local("CN 中英术语与端口", "cn-terms")], "must"),
            task("d15-toc-warm", "toc", "evening", "21:10-23:10", 2.0,
                 "TOC 预热启动：重过速查手册封闭性 3/5/4 表 + 勘误红榜 + HW2 12 题",
                 "明天考完 CN 就只剩一下午+一晚备战 TOC 早八，今晚提前 2h 唤醒 TOC 全书框架与 HW2 8 道真题改编题！",
                 [act_local("TOC 考点速查手册", "toc-handbook"), act_local("顾实班 HW1-2 题面", "toc-hw")], "core"),
            task("d15-os-warm6", "os", "evening", "23:15-23:45", 0.5,
                 "OS 碎片保温 (6/7)：浙大错题 10 + 王道新题 15",
                 "快速保温打卡，确保 24:00 前睡护明天 10:30 CN 考试。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
        ],
    },
    {
        "date": "2027-01-11",
        "weekday": "周一",
        "phase": "考试周决战",
        "theme": "【统考 #3】计算机网络 10:30-12:30 → 下午+晚间 TOC 早八总决战（23:30 强制熄灯！）",
        "alert": "统考 #3：计算机网络 10:30-12:30（禁计算器！）。今晚 23:30 强制熄灯睡觉，护航明天 08:00 早八 TOC + 15:30 紫金港 Python 魔鬼双考日！",
        "tasks": [
            task("d16-cn-pre", "cn", "morning", "08:00-10:00", 1.8,
                 "CN 考前最后 2 小时极速扫雷（五大陷阱 + 端口 + SDN）",
                 "快速过一遍五大低分率陷阱、IP 首部三单位、端口号与 SDN 核心要点，10:00 提前进场（严禁带计算器进考场！）。",
                 [act_local("CN 智云考情陷阱", "cn-zhiyun"), act_local("CN 端口速记", "cn-ports")], "must"),
            task("d16-exam-cn", "cn", "morning", "10:15-12:40", 2.3,
                 "🔥 统考 #3：计算机网络（10:30-12:30 · 4.5 学分）",
                 "80 单选注意控速（≤75min），留足 45min 稳拿 20 分计算大题；遇生词可举手请监考老师解释！",
                 [], "must", "正式考试"),
            task("d16-toc-sprint1", "toc", "afternoon", "13:30-18:00", 4.3,
                 "TOC 总决战上篇：限时刷近五年真题 (21-26) + 23-24 朋辈精讲",
                 "考完 CN 午饭休整 50min 后立刻全速冲刺 TOC：逐套精刷 21-26 历年回忆卷与 23-24 朋辈精讲 PDF，盯死 Ch4+Ch5 占 ≥50% 的压轴归约大题与语言分类判别。",
                 [act_local("21-26 历年回忆卷", "toc-exams"), act_local("23-24 朋辈真题精讲", "toc-peer-2324"), act_zy("顾实 L10 去年真题讲评", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=1996871", "27:11-55:30")], "must"),
            task("d16-toc-sprint2", "toc", "evening", "19:00-22:15", 3.2,
                 "TOC 总决战下篇：无提示默写 8 个原书必考定理证明 + 归约五要素 + 强版泵引理",
                 "逐个默写必考英文证明骨架（重点：Lemma 3.4.1 CFG↔PDA、强版 CFL 泵引理 |vxy|≤n、Thm 5.7.2 dovetailing、Thm 5.7.4、停机问题对角线、Rice 通用证法 M_e/M*/M**）；过完 6 处答案与 PPT 勘误红榜。",
                 [act_local("TOC 考点速查手册", "toc-handbook"), act_local("全校名师 65 页精华", "toc-65p"), act_local("英文原版教材", "toc-textbook")], "must"),
            task("d16-py-os", "py", "evening", "22:20-23:30", 1.1,
                 "Python 45min 考场模板热身 + OS 碎片保温收官 (7/7) → 23:30 强制熄灯！",
                 "快速扫一眼 Python《考前速查易错清单》与 3 类编程模板；20min 完成最后一次 OS 保温 25 题（累计 105 题新题达成！）。23:30 准时关灯睡觉！",
                 [act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程高频模板", "py-templates"), act_web("OS 保温收官", "https://dou307.github.io/os-exercises/#/review", "exercise")], "must", "23:30 熄灯"),
        ],
    },
    {
        "date": "2027-01-12",
        "weekday": "周二",
        "phase": "考试周决战",
        "theme": "【魔鬼双考 + 跨校区】08:00 玉泉 TOC → 玉泉→紫金港转场 → 15:30 紫金港 Python → 晚间启动 OS 2.5天专属决战！",
        "alert": "跨校区铁律：10:00 考完 TOC 立刻从玉泉出发去紫金港（绝不卡点！），紫金港吃午饭 + 强制午睡 40 分钟回血再冲 Python！",
        "tasks": [
            task("d17-toc-pre", "toc", "morning", "07:00-07:45", 0.7,
                 "TOC 考前 45 分钟速扫：封闭性 3/5/4 表 + 归约五要素 + 非法编码提醒",
                 "提前到玉泉教7，不看新难题，只巩固核心红线（禁用一句 Rice、第一行先写类别结论、禁写 if M not halt reject）。",
                 [act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d17-exam-toc", "toc", "morning", "08:00-10:00", 2.0,
                 "🔥 统考 #4：计算理论（08:00-10:00 · 玉泉）",
                 "稳扎稳打切勿空卷！归约大题先写类别结论拿稳基础分，证明题写清构造与双向推导。",
                 [], "must", "正式考试"),
            task("d17-transfer", "py", "morning", "10:15-12:40", 1.0,
                 "🚌 玉泉 → 紫金港跨校区转移 + 午餐 + 40 分钟强制午休回血",
                 "10:15 校车/打车直奔紫金港计算中心附近；11:15 午餐，11:50-12:30 强制闭眼午休 40 分钟恢复下午机考专注力。",
                 [], "must", "跨校区转场"),
            task("d17-py-pre", "py", "afternoon", "12:40-15:05", 2.4,
                 "Python 紫金港考前 2.5 小时极速冲刺（理论错题 + 3 类编程模板）",
                 "在 py-exercises 复刷错题本与 4 类本人惯性坑，重默求和/字符串清洗/词频多键排序三类代码骨架，回顾 PTA 调试四招（print(dir()), exit(0)/exit(1)），15:10 进紫金港计算中心机房。",
                 [act_web("Python 错题冲刺", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程模板速查", "py-templates")], "must"),
            task("d17-exam-py", "py", "afternoon", "15:30-17:30", 2.0,
                 "🔥 统考 #5：Python 程序设计（15:30-17:30 · 紫金港机房）",
                 "理论段 (至16:40) 细心查 .0 与 None；实验段 (至17:30) 优先保底快速 AC 第 1 题防斩杀，每题写完务必点「提交本题作答」！",
                 [], "must", "正式考试"),
            task("d17-os-launch", "os", "evening", "20:00-23:30", 3.5,
                 "OS 2.5 天专属决战启动：限时 120min 盲考 24-25 完整真题（浙大 251 题 100% 清零！）",
                 "考完 Python 回玉泉吃顿好的休整 2h！20:00 启动：全程查 A4 V1 限时 120min 独立模考 24-25 OS 回忆卷（同步完成 os-exercises #/zju/zju-2024-final 36 题 → 251 题全清！），随后 1h 复盘 Sv39 页表与 COW 缺页口径。",
                 [act_local("24-25 OS 回忆卷PDF", "os-exam-2425"), act_web("OS 24-25 整卷 36 题", "https://dou307.github.io/os-exercises/#/zju/zju-2024-final", "exercise"), act_local("OS 补天计划", "os-plan")], "must"),
        ],
    },

    # ===================== PHASE 4: OS 5.0学分专属收官决战 (01-13 ~ 01-15) =====================
    {
        "date": "2027-01-13",
        "weekday": "周三",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 专属决战 Day 2：五大高频大题手算清零 + 王道 80 题模考 + 伍赛复习 PPT 全扫雷",
        "alert": "其余 5 门统考已全部结束！现在全火力倾泻给 5.0 学分大头 OS，目标稳冲 90+ 满绩！",
        "tasks": [
            task("d18-os-big5", "os", "morning", "08:00-12:00", 4.0,
                 "OS 五大高频大题亲手算通清零（每类手算 ≥ 2 题）",
                 "① CPU 调度（含 25-26 同款 CPU→I/O→CPU 混合甘特图）；② 信号量 P/V 填空（前驱图/Bounded Buffer/Readers-Writers）；③ 内存/Sv39 三级页表/二↔十六进制/TLB EAT/COW 与页面置换（勿漏初始填满缺页！）；④ 银行家算法 4 步与 RAG；⑤ 磁盘调度四算法（张治坤点名必考）+ 变参两级/混合索引 I/O（伍赛重点）+ RAID 0-6。",
                 [act_local("2016-2026 历年回忆卷汇编", "os-exams-all"), act_local("OS 补天计划与大题清单", "os-plan")], "must"),
            task("d18-os-mock", "os", "afternoon", "13:00-17:30", 4.3,
                 "OS 全站错题清零 + 王道题库 2 套 40 题未做新题模拟（80 题，目标 ≥ 88%）",
                 "先清空 os-exercises 浙大+王道全部错题本与收藏夹；随后在组卷面板选「王道题库 + 只出未做过的」依次交卷完成 2 套 40 题模拟（精确达 430 道去重新题基线），把高频易混英文句全部抄入 A4 草稿。",
                 [act_web("OS 错题与收藏清零", "https://dou307.github.io/os-exercises/#/review", "exercise"), act_web("OS 模考组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise")], "must"),
            task("d18-os-ppt", "os", "evening", "19:00-23:00", 3.8,
                 "OS 逐页扫雷伍赛全部复习 PPT + 整理最终 3 张双面 A4 定稿内容",
                 "逐页扫描 OS_Review_Chapters_1-5、6-9 及后续 Ch10-13 复习 PPT 与 sys2 截图，把所有易忘定义、公式、二/十六进制速查表、scause/satp 位域与个人错题防坑墙全部排版入 6 面 A4 Word/PDF。",
                 [act_local("伍赛复习 Ch1-5", "os-review-1-5"), act_local("伍赛复习 Ch6-9", "os-review-6-9"), act_local("A4 底板 THiNK Word", "os-a4-think"), act_local("NoughtQ 25-26 A4参考", "os-a4-nq")], "must"),
        ],
    },
    {
        "date": "2027-01-14",
        "weekday": "周四",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 专属决战 Day 3：3 张双面 A4 终版打印 + 纸面检索压测 + 第二套全真模拟",
        "alert": "必做硬动作：今日下午务必去打印店双面打印最终 3 张 A4 纸（6 面、字号 ≥ 7.5pt），并用真实纸质 A4 跑完第二套限时模考！23:00 睡！",
        "tasks": [
            task("d19-os-a4", "os", "morning", "08:00-11:30", 3.5,
                 "OS 3 张双面 A4（6 面）排版终稿定版 + 核对六面必塞清单",
                 "严格按《OS 补天计划》六面蓝图核验：P1 Ch1-4、P2 调度+信号量(删Monitor/CV)、P3 死锁+主存、P4 虚存+Sv39/二↔十六进制、P5 磁盘四算法+RAID+I/O、P6 变参inode+ext2/VFS+错题墙；导出高清 PDF（字号≥7.5pt，横向三栏不乱折行）。",
                 [act_local("OS A4 六面蓝图", "os-plan"), act_local("A4 底板目录", "os-a4-dir")], "must"),
            task("d19-os-print", "os", "afternoon", "12:30-14:00", 1.0,
                 "🖨️ 打印店双面打印最终 3 张 A4 纸 + 10 题 3-5 秒纸面检索压测",
                 "拿到真实纸质 3 张 A4 后，用荧光笔给 6 个大区块加色标边框，随机抽 10 个公式/定义做 3-5 秒翻找实测，确保考场零卡顿！",
                 [], "must", "必打纸质A4"),
            task("d19-os-mock2", "os", "afternoon", "14:15-17:30", 3.2,
                 "OS 手持纸质 3 张 A4 限时 120min 第二套综合真题模考",
                 "从历年回忆卷汇编组合 20-21/21-22/25-26 大题 + 季江民小测混合卷，严格卡表：小题 ≤45min、3 道大题 ≤65min、留 10min 重算加减乘除。",
                 [act_local("历年回忆卷汇编", "os-exams-all"), act_web("OS 季江民小测", "https://dou307.github.io/os-exercises/#/zju/zju-2021-jjm-quiz", "exercise")], "must"),
            task("d19-os-chill", "os", "evening", "19:00-22:30", 3.0,
                 "OS 模考复盘 + 手写补记 A4 空白角 + 23:00 睡前准备",
                 "只复盘两套模考错题，将最后 2-3 个易错细节手写补进纸质 A4 留白处；装好证件、笔与 3 张 A4 纸，23:00 准时睡觉！",
                 [act_local("24-25 OS 回忆卷", "os-exam-2425"), act_local("23-24 OS 回忆卷", "os-exam-2324")], "core", "23:00 熄灯"),
        ],
    },
    {
        "date": "2027-01-15",
        "weekday": "周五",
        "phase": "OS 5.0 专属收官",
        "theme": "【统考 #6 · 收官】操作系统 10:30-12:30！全部 6 门统考圆满完结！",
        "alert": "收官之战：务必带齐 3 张双面打印 A4 纸 + 证件！考完彻底放松，记得 01-17 23:59 前核验提交计网期末 Project 即可完美放假！",
        "tasks": [
            task("d20-os-pre", "os", "morning", "08:00-10:00", 1.8,
                 "OS 考前最后 2 小时：手持 3 张 A4 纸熟悉六面分区与高频坑点",
                 "对照自己手上的 3 张纸质 A4 默过一遍 6 面分区索引与五大计算易错点，10:00 提前进场。",
                 [act_local("OS 补天计划", "os-plan")], "must"),
            task("d20-exam-os", "os", "morning", "10:15-12:40", 2.3,
                 "🔥 统考 #6：操作系统（10:30-12:30 · 5.0 学分 · 收官！）",
                 "小题先秒、不确定标记后翻 A4；严防在 1.5 分小题耗掉大题演算时间；计算题留 10 分钟复核算术与进制转换！",
                 [], "must", "正式考试"),
            task("d20-after", "cn", "afternoon", "15:00-16:00", 0.5,
                 "考后轻提醒：确认 01-17 23:59 计网期末 Project 收尾安排",
                 "6 门统考全部胜利收官！考完先好好吃顿大餐休息，明天到 01-17 抽空核验并上传计网期末 Project（1000字+报告、demo 视频与源码包）。",
                 [act_local("计网期末 Project 目录", "cn-project-dir")], "ddl", "01-17 截止"),
        ],
    },
]


# ---------------------------------------------------------------------------
# 7. RFC 5545 .ics Calendar Builder (both public-sanitized & private-full)
# ---------------------------------------------------------------------------
def escape_ics(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def fold_ics_line(line: str) -> str:
    # RFC 5545 75-octet fold
    encoded = line.encode("utf-8")
    if len(encoded) <= 75:
        return line
    out = []
    cur = ""
    cur_bytes = 0
    for ch in line:
        b = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if cur_bytes + b > limit:
            out.append(cur)
            cur = " " + ch
            cur_bytes = 1 + b
        else:
            cur += ch
            cur_bytes += b
    if cur:
        out.append(cur)
    return "\r\n".join(out)


def fmt_dt_local(date_str: str, hhmm: str) -> str:
    return date_str.replace("-", "") + "T" + hhmm.replace(":", "") + "00"


def build_ics(include_private: bool) -> str:
    dtstamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FinalSprint//ZJU 2026-2027 Finals Planner//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:2026-2027秋冬期末冲刺日历",
        "X-WR-TIMEZONE:Asia/Shanghai",
        "BEGIN:VTIMEZONE",
        "TZID:Asia/Shanghai",
        "BEGIN:STANDARD",
        "DTSTART:19700101T000000",
        "TZOFFSETFROM:+0800",
        "TZOFFSETTO:+0800",
        "TZNAME:CST",
        "END:STANDARD",
        "END:VTIMEZONE",
    ]

    def add_event(uid: str, date_str: str, start: str, end: str, summary: str, desc: str, location: str = "", alarm_min: int | None = 30):
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{uid}@final-sprint")
        lines.append(f"DTSTAMP:{dtstamp}")
        lines.append(f"DTSTART;TZID=Asia/Shanghai:{fmt_dt_local(date_str, start)}")
        lines.append(f"DTEND;TZID=Asia/Shanghai:{fmt_dt_local(date_str, end)}")
        lines.append(f"SUMMARY:{escape_ics(summary)}")
        if location:
            lines.append(f"LOCATION:{escape_ics(location)}")
        if desc:
            lines.append(f"DESCRIPTION:{escape_ics(desc)}")
        if alarm_min is not None:
            lines.append("BEGIN:VALARM")
            lines.append("ACTION:DISPLAY")
            lines.append(f"TRIGGER:-PT{alarm_min}M")
            lines.append(f"DESCRIPTION:{escape_ics(summary)}")
            lines.append("END:VALARM")
        lines.append("END:VEVENT")

    # 1. Six Official Exams (with 60m + 180m awareness via 60m alarm)
    for subj in SUBJECTS:
        if subj["id"] == "ldsdt":
            continue
        start, end = subj["examTime"].split("-")
        loc = subj["campus"]
        extra = ""
        if include_private and subj["id"] in PRIVATE_EXAMS:
            pe = PRIVATE_EXAMS[subj["id"]]
            loc = f"{pe['location']}（座{pe['seat']}）"
            extra = f"\n备注：{pe['classNote']}"
        add_event(
            f"exam-{subj['id']}",
            subj["examDate"],
            start,
            end,
            f"【期末考试】{subj['name']}（{subj['credits']}学分）",
            f"考核形式：{subj['format']}{extra}",
            location=loc,
            alarm_min=60,
        )

    # 2. Mandatory Classes & Cross-Campus Transfer & Print Shop
    add_event(
        "cls-mg-1227",
        "2026-12-27",
        "13:25",
        "15:50",
        "【必到调课】毛概平时分结算 + 期末复习课",
        "赵永帅班调课，要求必到；现场记录本学期主观题最终范围与教务名单原序号。",
        location=PRIVATE_CLASS_LOCATIONS.get("cls-mg-1227", "玉泉校区（见钉钉群）") if include_private else "玉泉校区（见钉钉群）",
        alarm_min=30,
    )
    add_event(
        "cls-ldsdt-1231",
        "2026-12-31",
        "10:00",
        "12:25",
        "【必到点名课】大模型 LDSDT + 确认队友进度",
        "4次必点名刚需课；课上确认 A/B 队友交付进度，在总控台增减 6h 占位。",
        location=PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-1231", "玉泉校区") if include_private else "玉泉校区",
        alarm_min=20,
    )
    add_event(
        "transfer-0112",
        "2027-01-12",
        "10:15",
        "12:30",
        "【跨校区转移】玉泉 → 紫金港 + 午餐与 40min 强制午休",
        "10:00 考完计算理论立刻出发前往紫金港，严防迟到；11:50-12:30 闭眼回血迎战 15:30 Python 机考。",
        location="玉泉 → 紫金港",
        alarm_min=15,
    )
    add_event(
        "print-os-a4",
        "2027-01-14",
        "12:30",
        "13:30",
        "【必做】打印 OS 最终 3 张双面 A4 纸 + 纸面检索压测",
        "双面打印 6 面 A4（字号≥7.5pt），荧光笔划 6 区后用纸质版跑第二套模考。",
        location="打印店",
        alarm_min=15,
    )

    # 3. Hard DDL Warnings (advance check reminders)
    ddl_events = [
        ("ddl-py-hw10", "2026-12-27", "22:15", "22:45", "【DDL核验】Python PTA 练习 10 (23:00 截止)", "编程 2 题已 AC，最后确认 9 道客观题无遗漏。"),
        ("ddl-cn-lab6", "2026-12-27", "22:45", "23:15", "【DDL核验】计网 Lab 6 提交确认 (23:59 截止)", "登录学在浙大确认 Lab 6 已上传。"),
        ("ddl-bs-perf", "2026-12-31", "22:00", "22:30", "【DDL核验】B/S 性能实验提交确认 (23:59 截止)", "确认本地归档包已上传学在浙大。"),
        ("ddl-ldsdt-cn", "2027-01-03", "21:30", "22:15", "【硬DDL核验】大模型期末技术报告 & 计网 hw6 (23:59 截止)", "确保两项均在学在浙大显示「已交」。"),
        ("ddl-toc-hw2", "2027-01-09", "16:45", "17:15", "【DDL核验】计算理论 HW2 上传确认 (23:59 截止)", "考完毛概后检查本地 12 页 PDF 并上传学在浙大。"),
        ("ddl-cn-proj", "2027-01-17", "20:00", "21:00", "【DDL核验】计网期末 Project 提交确认 (23:59 截止)", "确认报告（1000字+）、视频 demo 与源码包全部上传学在浙大。"),
    ]
    for uid, d, s, e, title, desc in ddl_events:
        add_event(uid, d, s, e, title, desc, alarm_min=15)

    # 4. Daily 3-Block Rhythm Kickoffs (Morning / Afternoon / Evening — non-spammy!)
    slot_meta = {
        "morning": ("08:00", "08:15", "上午攻坚开干"),
        "afternoon": ("13:00", "13:15", "下午主线开干"),
        "evening": ("19:00", "19:15", "晚间刷题保温开干"),
    }
    for day in DAYS:
        d = day["date"]
        for slot_key, (st, en, label) in slot_meta.items():
            slot_tasks = [t for t in day["tasks"] if t["slot"] == slot_key and t.get("tag") != "正式考试"]
            if not slot_tasks:
                continue
            titles = "；".join(t["title"] for t in slot_tasks)
            total_h = sum(t["hours"] for t in slot_tasks)
            add_event(
                f"rhythm-{d}-{slot_key}",
                d,
                st,
                en,
                f"【{label}·{total_h:.1f}h】{slot_tasks[0]['title'][:28]}",
                f"本时段计划（约 {total_h:.1f}h）：\n" + "\n".join(f"- [{t['time']}] {t['title']}" for t in slot_tasks) + "\n\n打开总控台勾选打卡与一键直开资料。",
                alarm_min=5,
            )

    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_ics_line(line) for line in lines) + "\r\n"


def main() -> int:
    # Verify every local resource exists on disk!
    missing = [f"{rid} -> {path}" for rid, path in LOCAL_RESOURCES.items() if not os.path.exists(path)]
    if missing:
        print("ERROR: Missing local resource paths:", file=sys.stderr)
        for m in missing:
            print("  -", m, file=sys.stderr)
        return 1

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOCAL_DIR.mkdir(parents=True, exist_ok=True)

    # Compute summary stats
    subject_hours: dict[str, float] = {s["id"]: 0.0 for s in SUBJECTS}
    total_tasks = 0
    for day in DAYS:
        for t in day["tasks"]:
            total_tasks += 1
            if t["subject"] in subject_hours:
                subject_hours[t["subject"]] = round(subject_hours[t["subject"]] + t["hours"], 2)

    schedule_payload = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(TZ_BJ).strftime("%Y-%m-%d %H:%M"),
        "dateRange": {"start": DAYS[0]["date"], "end": DAYS[-1]["date"], "days": len(DAYS)},
        "strategy": {
            "mode": "全面均衡冲满绩 · 极限拉满 (08:00-24:00)",
            "rhythm": "上午硬核推导(CN/TOC) · 下午主线理解(CV/LDSDT) · 晚间刷题保温(OS/Python/毛概)",
            "ldsdtNote": "大模型 LDSDT 暂留 6h 占位（01-01 2h + 01-02 4h），12-31 上午点名课对齐队友进度后可在总控台弹性增减。",
        },
        "companion": {
            "defaultUrl": "http://127.0.0.1:8768",
            "syncRepo": "dou307/final-sprint-progress",
            "syncFile": "final-sprint-v1.json",
        },
        "subjects": SUBJECTS,
        "milestones": MILESTONES,
        "days": DAYS,
        "stats": {
            "totalTasks": total_tasks,
            "subjectHours": subject_hours,
            "totalHours": round(sum(subject_hours.values()), 2),
        },
    }

    (DATA_DIR / "schedule.json").write_text(
        json.dumps(schedule_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    if PRIVATE_EXAMS:
        private_ics = build_ics(include_private=True)
        (LOCAL_DIR / "ZJU-2026秋冬期末冲刺日历_含考场座位.ics").write_bytes(private_ics.encode("utf-8"))

    public_ics = build_ics(include_private=False)
    (DATA_DIR / "finals-2026-public.ics").write_bytes(public_ics.encode("utf-8"))

    print(
        f"OK: Generated schedule ({len(DAYS)} days, {total_tasks} tasks, {schedule_payload['stats']['totalHours']}h), "
        f"{len(LOCAL_RESOURCES)} verified local resources, and public/private .ics calendars."
    )
    print("Subject hours:", subject_hours)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
