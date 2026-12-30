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
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from task_steps_public import PUBLIC_TASK_STEPS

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
_VIDEO_MMSS_RE = re.compile(r"(?<!:)\b(\d{1,3}):(\d{2})\b(?!:)")


def _mmss_to_hms(match: re.Match[str]) -> str:
    mins = int(match.group(1))
    secs = int(match.group(2))
    total = mins * 60 + secs
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def fmt_video_ts(raw: str) -> str:
    """Format video playback timestamps unambiguously as '回放 HH:MM:SS-HH:MM:SS' (never MM>=60 or clock-like MM:SS)."""
    text = str(raw or "").strip()
    if not text or not _VIDEO_MMSS_RE.search(text):
        return text
    converted = _VIDEO_MMSS_RE.sub(_mmss_to_hms, text)
    return converted if converted.startswith("回放") else f"回放 {converted}"


def act_web(label: str, url: str, kind: str = "web") -> dict:
    return {"label": label, "kind": kind, "url": url}

def act_zy(label: str, url: str, ts: str) -> dict:
    clean_ts = fmt_video_ts(ts)
    return {"label": f"{label} ({clean_ts})", "kind": "zhiyun", "url": url, "ts": clean_ts}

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
    tier: str = "core",  # core | extra
    buffer: str | None = None,
) -> dict:
    extra = PUBLIC_TASK_STEPS.get(tid, {})
    return {
        "id": tid,
        "subject": subject,
        "slot": slot,
        "time": time_range,
        "buffer": buffer or "",
        "hours": hours,
        "title": title,
        "detail": detail,
        "priority": priority,
        "tier": "extra" if tier == "extra" else "core",
        "tag": tag,
        "actions": actions or [],
        "subtasks": extra.get("subtasks", []),
        "check": extra.get("check", ""),
        "trap": extra.get("trap", ""),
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
        "format": "闭卷全主观大题（概念 + 推导 + 画图 + 计算）",
        "redlines": [
            "结构光公式：bf / (f·cotθ - x')，勿与双目图画混",
            "张正友标定必写 s.t. K > 1（4内参≥2张，5内参≥3张）",
            "BN 初衷：改变 Loss Landscape（ICS 已被实验否定，青霉素辨析），记测试期滑动平均 μ̄ ← p·μ̄ + (1-p)·μ^t；BP 只算梯度不更新参数",
            "补齐缺页：04b 原生 Harris Part1（已100%覆盖04a）+ BP 计算图 + Self-Attention/GNN + 12-28 新传 17_TrainingTips",
            "12-28 L15 + 12-30 L16 结课最终定锤：恢复迭代 LK 三步闭环、Graph Cuts 降非重点、目标检测锁死自然语言 4 点、畸变答透镜+光圈位置；L16 亲自补讲 CS231n 两道 BP 计算图原题（f(x,y,z)=(x+y)z 与 Sigmoid，定性为计算题、拟发钉钉群）；00:58:12 起 LMMs 仅作前沿了解；课后承诺数学推导会给起始公式与条件、不考刁钻偏题；平时作业尽量 01-08 14:00 考前经校内 FTP 交齐",
        ],
        "exerciseUrl": None,
        "videos": [
            {"tier": "S0", "title": "88322 L15 本届 12-28 官方逐章划重点 + Self-Attention 续讲", "ts": "07:31-76:54 / 77:40-98:11", "url": "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749"},
            {"tier": "S0b", "title": "88322 L16 本届 12-30 结课（Self-Attention收尾 + CS231n BP计算图两原题 + TrainingTips + 作业/推导口头承诺）", "ts": "02:50-26:39 / 26:39-34:53 / 35:06-58:09 / 93:38-97:30", "url": "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2017014"},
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
            act_local("Obsidian CV 10章图文笔记总目录", "cv-obs-index"),
            act_local("CV 功利精简版 PPT 目录 (18份378页·-75%)", "cv-slides-trim-dir"),
            act_local("CV PPT 必看与跳读速查索引", "cv-slides-trim-idx"),
            act_local("零基础因果速通讲义", "cv-causal"),
            act_local("04a Harris 精简版 PPT", "cv-trim-04a"),
            act_local("16_Self-Attention 精简版 PPT", "cv-trim-16"),
            act_local("17_TrainingTips 精简版 PPT (21页)", "cv-trim-17"),
            act_local("CV 本届 L16 结课纪要与作业/BP/推导要求 (12-30)", "cv-l16-recap"),
            act_local("CV 88322 L16 12张核心截图 (含BP两原题)", "cv-l16-imgs"),
            act_local("CV 平时作业 FTP 规则与实用参考", "cv-ref"),
            act_local("CV 原版完整课件目录 (19份留档)", "cv-slides-dir"),
            act_local("历年期末回忆卷 (2017-2025)", "cv-exams"),
            act_local("历年真题逐题满分详解 (91题)", "cv-solutions"),
            act_local("25-26 L14 集中复习 PPT", "cv-review-2526-l14"),
            act_local("25-26 L16 注意力答疑 PPT", "cv-review-2526-l16"),
            act_local("2022 核心背诵笔记 (17页)", "cv-note-2022"),
            act_local("期末核心备考指南 (考前冲刺用)", "cv-guide"),
            act_local("CV 考前速查与高频易错清单 (考前冲刺用)", "cv-obs-cheat"),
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
        "format": "2023版全闭卷（20单选+10多选+3简答+2辨析+2论述；平60%+末40%）",
        "redlines": [
            "辨析首句判对/错，禁写「片面」（0分），对错均展开 4-6 行（警惕三个代表缺项陷阱）",
            "本学期实锤卷面最低过线约 40 分，冲满绩 85+；简答建议写 6-8 行同时控时护两道论述均衡写满（单题隐形上限约 14）；论述两道小题必须按题号分开作答防漏答",
            "考场硬红线：试卷与答题卷左上角均必填「任课老师 + 周一6-8节 + 教务名单原序号（非签到号）」，写对 +1 分、写错 -1 分",
            "12-29 四师互证（赵永帅/陈晓伟/王晓梅/傅夏仙）：客观题全书（教材原话，毛邓重点、三代与科发各约 1-2 题），主观题聚焦导论/1/2/3/4/6 章 + 党建（二十届五中全会全面从严治党/民主集中制四个服从）/十五五/长征90周年+建军百年；三大法宝禁混入“活的灵魂”或建国后“巩固国防”；第 5/7/8 章免大题",
            "禁凑习思想、禁喊口号、禁抄题干、禁留白（借用经典原著/课堂讨论得分），信审慎第一直觉勿乱改",
        ],
        "exerciseUrl": "https://study.zjueva.net",
        "videos": [
            {"tier": "本班必听8m", "title": "赵永帅 86025 L12（12-27 本班期末范围、原句与答题策略）", "ts": "74:09-82:17", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807"},
            {"tier": "必听5m(26-27最新)", "title": "王晓梅 86821 L14（12-29 早班：阅卷红线、原序号±1分与论述分题作答）", "ts": "29:21-34:31", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86821&sub_id=2016552"},
            {"tier": "同日午班互证", "title": "王晓梅 86754 L14（12-29 午班：官方范围单页+原序号与控时护论述提醒）", "ts": "04:00-15:45 / 140:40-141:22", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86754&sub_id=2016523"},
            {"tier": "本班师平行班", "title": "赵永帅 86804 L13（12-29 导论切入、辨析方法与现实材料方向）", "ts": "86:07-100:18", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86804&sub_id=2016575"},
            {"tier": "弱印证2m", "title": "高永 87246 L14（12-29 开头选择题口头提示：教材原话/三代科发各1-2题）", "ts": "04:24-06:10", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87246&sub_id=2016209"},
            {"tier": "本学期首选", "title": "陈晓伟 86411 L13（12-28 午班：官方范围页+全题型样卷+1723句全字幕）", "ts": "03:59-12:00 / 20:14-29:48 / 79:59-85:24", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86411&sub_id=2015680"},
            {"tier": "Top1", "title": "伏佳佳 82629 L12 答题方法论 + 9道样题天花板", "ts": "24:36-90:45", "url": "https://classroom.zju.edu.cn/livingroom?course_id=82629&sub_id=1941493"},
            {"tier": "Top2", "title": "陈晓伟 82042 L13 全书覆盖 + 样卷与 A3 答题纸规范", "ts": "05:45-91:45", "url": "https://classroom.zju.edu.cn/livingroom?course_id=82042&sub_id=1943457"},
            {"tier": "Top3", "title": "李凌羽 87638 L12 本学期最新逐页划重点 + 党代会法", "ts": "03:43-79:38", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87638&sub_id=2006931"},
            {"tier": "Top4", "title": "王立伟 66189 L14 58分钟全书逻辑框架串讲", "ts": "37:44-95:40", "url": "https://classroom.zju.edu.cn/livingroom?course_id=66189&sub_id=1463591"},
            {"tier": "Top5", "title": "庞虎 63866 L14 选择题词根口诀 + 5道辨析拆解", "ts": "38:12-129:30", "url": "https://classroom.zju.edu.cn/livingroom?course_id=63866&sub_id=1463235"},
            {"tier": "必听8m", "title": "王晓梅 74781 L13 集体流水阅卷避坑与救急技巧", "ts": "31:35-39:20", "url": "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575"},
            {"tier": "同日互证", "title": "陈晓伟 85966 L13（12-28 早班：官方范围、四大热点与答题规范）", "ts": "04:40-09:49 / 30:53-37:57 / 66:30-70:55", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85966&sub_id=2015240"},
            {"tier": "补漏参考", "title": "高永 87885 L12（12-26 第七章三个代表客观题讲授）", "ts": "25:45-78:28", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87885&sub_id=2076829"},
            {"tier": "追更", "title": "陶俊怡 87919 L13（01-04 本学期末次复习课）", "ts": "01-04 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214"},
        ],
        "weapons": [
            act_web("校内刷题器 (肖1000毛概前300题)", "https://study.zjueva.net", "exercise"),
            act_local("陈晓伟 12-28 官方范围/全题型样卷 (6页)", "mg-cxw-1228"),
            act_local("赵永帅 12-27 期末范围与题型分值 (1页)", "mg-zys-1227"),
            act_local("高永 12-26 第七章三个代表客观题 (3页)", "mg-gy-ch7"),
            act_local("01 选择题必背与高频陷阱", "mg-choice"),
            act_local("02 主观题必背 (24辨析+9母题)", "mg-essay"),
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
        "format": "全英闭卷（26-27官宣 70短单选+30填空/计算大题；无A4、按手算准备；平50%+末50%）",
        "redlines": [
            "12-29 命题人高艺 L16 三师合拢最终定调：今年仍由高艺命题、70 短英文选择 + 30 填空/计算大题（难度较去年略简单，重心在网络层与传输层）；考场提供 IPv4/TCP 报头图，不翻译专业术语",
            "【12-29 口径修正】高艺官方复习 PPT 第 137 页明确采用 TCP Reno 3-dup-ACK 完整两阶段：先暂设 cwnd = ssthresh + 3 MSS 进入快速恢复，完整 ACK 后回到 ssthresh；超时回 1 MSS（答题看清问快速恢复瞬间还是退出后）",
            "新增与点名必记：SDN（控制/数据分离、OpenFlow、Google B4，跳过 NDN/仿真）；回考 STP 三步选举 & 自适应树；高艺特别点名记 Wi-Fi 802.11 帧 3 地址、HMAC 不防抵赖对比、PGP 与全部核心计算题",
            "安全与跳过红线：必会对称 ECB/CBC、Public-Key Signature E_B(D_A(P)) 先签后加密次序图、RSA 4 步、Challenge-Response、CA/PKI/TLS；明确跳过 5.6-5.8、OFDM、移动 IPv4、CUBIC/BBR/DCTCP/MPTCP/QUIC、IPsec 细节、DES/AES 轮次与 SHA-1 手算",
            "12-30 三班收官合拢（韩劲松 87579 / 董玮 87398 / 邱劲松 87746，全院 CN 已结课）：三次预警全英文专业术语；HTTP 持久连接一律按单 TCP 作答、PPP 默认不确认直接丢弃、802.11b 速率最低、Socket 区分 TCP 多连接/UDP 单 socket（不考写代码）；五大陷阱（Nyquist/Shannon 取小、Reno 两阶段/超时、Jacobson α×旧SRTT、未满窗不+1、IP 1B/4B/8B + 先签名后加密）",
        ],
        "exerciseUrl": "https://dou307.github.io/cn-exercises/",
        "videos": [
            {"tier": "12-30本班P0", "title": "韩劲松 87579 L16（本班 Ch8 网络安全收尾 + 40 分钟全课程总复习）", "ts": "105:53-112:08 / 112:09-152:18", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87579&sub_id=2016689"},
            {"tier": "12-30真题P0", "title": "董玮 87398 L16（助教高频错题与 25-26 期末 TCP 真题全解 + 全书回顾）", "ts": "102:51-121:10 / 122:43-149:15", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87398&sub_id=2016850"},
            {"tier": "12-30全纲P1", "title": "邱劲松 87746 L16（9 页极简英文全纲 + 67 分钟自顶向下串讲）", "ts": "75:17-142:07", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87746&sub_id=2017333"},
            {"tier": "12-29命题人", "title": "高艺 87042 L16（命题人亲讲 SDN/OpenFlow + 全 8 章 143 页官方总复习）", "ts": "26:47-31:23 / 42:22-142:06 / 142:15-143:53", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87042&sub_id=2016350"},
            {"tier": "12-28官宣", "title": "陆系群 86282 L15（看过真卷初稿：70选+30大题 + 安全必考 E_B(D_A(P))）", "ts": "03:33-04:15 / 78:16-78:40 / 145:31-149:50", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86282&sub_id=2015130"},
            {"tier": "12-28官宣", "title": "卜凯 86110 L15（真卷体感：短题干单选 + 计算加量 + 考试时间页）", "ts": "148:08-148:25 / 152:20-159:35", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86110&sub_id=2015547"},
            {"tier": "12-28本班", "title": "韩劲松 86013 L15（Project 改录屏 Presentation + 预告周三 87579 L16 总复习）", "ts": "03:06-05:23 / 143:10-148:19", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86013&sub_id=2015298"},
        ],
        "weapons": [
            act_web("CN 练习站 (995全英题·已滤超纲)", "https://dou307.github.io/cn-exercises/", "exercise"),
            act_web("LKJ 核心英文百题直刷 (100题)", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj100", "exercise"),
            act_web("韩劲松 26-27 本班作业直刷 (51题)", "https://dou307.github.io/cn-exercises/#/zju-practice/hjs-hw", "exercise"),
            act_web("浙大历年期末真题直刷 (57题)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"),
            act_web("智云陷阱与 SDN 直刷 (17题)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-extra", "exercise"),
            act_web("40题浙大英文仿真模考", "https://dou307.github.io/cn-exercises/#/exam?preset=zju40", "exercise"),
            act_local("Obsidian Ch1-7 笔记 (Ch1)", "cn-obs-1"),
            act_local("韩劲松 Ch1-Ch8 功利精简版 PPT 目录 (919页·-50%)", "cn-slides-trim-dir"),
            act_local("CN 功利性备考 PPT 必看与跳过导航", "cn-slides-trim-idx"),
            act_local("韩劲松 Ch8 网络安全精简版 PPT (80页)", "cn-trim-8"),
            act_local("许海涛 L16 STP/4-6章补漏PPT", "cn-xht-l16"),
            act_local("韩劲松 Ch1-Ch8 原版课件目录 (留档)", "cn-slides-dir"),
            act_local("CN 笔记精简清单与恢复说明", "cn-obs-trim-log"),
            act_local("25-26 计院回忆卷精析", "cn-exam-2526"),
            act_local("24-25 计院回忆卷", "cn-exam-2425"),
            act_local("LKJ100 162处批注PDF", "cn-lkj100"),
            act_local("核心考点与易混点精编 (首轮后用)", "cn-core"),
            act_local("高频中英术语与端口速查 (考前用)", "cn-terms"),
            act_local("12-28 四班考情实录 (70选+30大题)", "cn-1228-recap"),
            act_local("智云全10师考情与不考红线 (首轮后用)", "cn-zhiyun"),
            act_local("12-29 命题人高艺 L16 总复习与 SDN 实录 (首轮后用)", "cn-1229-gy"),
            act_local("12-30 韩劲松及周三三班 L16 收官实录 (首轮后用)", "cn-1230-recap"),
            act_local("高艺命题人官方总复习 PPT (143页 PDF·首轮后用)", "cn-gy-143p"),
            act_local("一二的夏季考前14页突击 (考前用)", "cn-sprint-14p"),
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
        "format": "三班统考全英试卷（12-29双师官宣允许中文作答！6道大题大概率无多选；末70%+平30%；Ch4+Ch5≥50%；不考P/NP）",
        "redlines": [
            "【12-29 重大利好】顾实与郑乾双师官宣：英文试卷正式允许使用中文作答（建议中文推理配严谨数学符号）；今年 6 道大题（去年 7 道），大概率不出多选题；杨莹春再确认不考 P/NP complexity",
            "必考 1 道原书定理证明（郑乾划横线 6 项白名单）：Lemma 3.4.1 / 强版 CFL 泵 |vxy|≤n / 多带↔单带 O(t(|x|+t)) 复杂度证明 / 无限制文法↔R.E. 等价性 / Thm 5.7.2-5.7.4 / NTM 三带 BFS",
            "Ch5 归约禁一句 Rice：首行写类别结论(3-5分)，方向勿反，写非法编码，禁写 if M not halt reject",
            "封闭性计数（并/交/补/连/星）：CFL 3 项、Recursive 5 项、R.E. 4 项",
            "避坑：教材 a^nb^nc^n 全改 d Bug、NFA 取补先确化完整 DFA、无限集勿写可数下标；60p 分类题集跳过超纲页 p.49 与 p.58-59 部分判断（留 p.50），避开 p.46/p.37 错印",
        ],
        "exerciseUrl": "https://dou307.github.io/toc-exercises/",
        "videos": [
            {"tier": "12-29结课P0", "title": "郑乾 87205 L16（全新 Quiz 3 22 题模拟讲评 + 6 项证明白名单 + 允许中文作答）", "ts": "30:54-49:47 / 54:14-69:20 / 69:42-94:40", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194"},
            {"tier": "12-29结课P0", "title": "顾实 87047 L16（允许中文作答 + 25-26 A 卷官方 10 页答案精讲 + Quiz 2 10 题）", "ts": "03:14-06:28 / 09:00-53:10 / 73:03-95:08", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2016363"},
            {"tier": "12-29结课P1", "title": "杨莹春 86778 L16（考前纲要 + 回放 01:46:11 确认不考 complexity/P-NP）", "ts": "98:00-103:31 / 106:11-106:20", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86778&sub_id=2016546"},
            {"tier": "S1", "title": "顾实 87047 L15 原书证明声明 + Rice红线 + 37页复习题串讲", "ts": "00:32 / 31:00-97:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2013109"},
            {"tier": "S2", "title": "郑乾 87205 L15 Ch4+5占≥50% + 压轴归约与语言分类直觉", "ts": "05:28 / 09:40-66:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639"},
            {"tier": "S3", "title": "郑乾 87205 L13 本学期全新 40 道英文 Quiz1-2 逐题精讲", "ts": "43:49-97:26", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2006049"},
            {"tier": "S4", "title": "顾实 87047 L10 25-26 去年统考真题前四大题官方讲评", "ts": "27:11-55:30", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=1996871"},
            {"tier": "S5", "title": "金小刚 65571 L16 归约方向铁律 + Rice通用证法 + 命题人红线", "ts": "17:03 / 35:00-70:29", "url": "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453880"},
            {"tier": "A-强泵", "title": "顾实 87047 L11 强版 CFL 泵引理 |vxy|≤n + Basic TM", "ts": "03:40-14:48", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100"},
            {"tier": "A-UTM", "title": "金小刚 65571 L15 UTM 三带编码 + 停机问题 H/H1", "ts": "41:18-89:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879"},
        ],
        "weapons": [
            act_web("TOC 练习站 (双梯队总览)", "https://dou307.github.io/toc-exercises/#/home", "exercise"),
            act_web("TOC 核心客观真题 (114题)", "https://dou307.github.io/toc-exercises/#/bank/core", "exercise"),
            act_web("TOC 全部客观真题 (138题)", "https://dou307.github.io/toc-exercises/#/bank/all", "exercise"),
            act_web("语言分类必考辨析 (40题)", "https://dou307.github.io/toc-exercises/#/classify/languages", "exercise"),
            act_web("封闭性 3/5/4 矩阵盲测", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"),
            act_web("原书证明 & Ch5 归约自测卡 (18)", "https://dou307.github.io/toc-exercises/#/cards", "exercise"),
            act_web("20题 30m 分层限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"),
            act_web("TOC 错题与收藏", "https://dou307.github.io/toc-exercises/#/wrong", "exercise"),
            act_local("Obsidian TOC 笔记 (Ch1)", "toc-obs-1"),
            act_local("顾实 Ch1-Ch5 功利精简课件目录 (267页·-28%)", "toc-slides-trim-dir"),
            act_local("顾实 Ch1 精简版课件 (31页)", "toc-trim-ch1"),
            act_local("顾实 Ch2 精简版课件 (62页)", "toc-trim-ch2"),
            act_local("顾实 Ch3 精简版课件 (70页)", "toc-trim-ch3"),
            act_local("顾实 Ch4 精简版课件 (68页)", "toc-trim-ch4"),
            act_local("顾实 Ch5 精简版课件 (36页)", "toc-trim-ch5"),
            act_local("英文原版教材 (可检索)", "toc-textbook"),
            act_local("TOC 笔记精简清单与恢复说明", "toc-obs-trim-log"),
            act_local("正则语言判断与证明题集", "toc-regular"),
            act_local("26-27 郑乾 Quiz1-2 40题", "toc-zq-40"),
            act_local("26-27 顾实班 Quiz 1 (10题含答案)", "toc-gs-q1"),
            act_local("26-27 顾实 Quiz 2 (Ch3-5 10题含证明)", "toc-gs-q2"),
            act_local("26-27 郑乾 Quiz 3 原卷PDF (22题·入站21题)", "toc-zq-q3"),
            act_local("25-26 TOC 期末 A 卷官方原卷", "toc-exam-2526a"),
            act_local("17-27 考点分类英文详解 (60页)", "toc-classified-60p"),
            act_local("21-26 历年回忆卷与勘误", "toc-exams"),
            act_local("23-24 朋辈真题精讲 PDF", "toc-peer-2324"),
            act_local("COMP481 归约官方详解", "toc-comp481"),
            act_local("12-29 结课三班追更全汇总 (Q3+Q2+25-26官解)", "toc-1229-recap"),
            act_local("顾实课件必看页与定理证明速查索引 (考前用)", "toc-slides-trim-idx"),
            act_local("全校名师复习精华 65页 PDF (考前用)", "toc-65p"),
            act_local("智云全校精华与回放指南 (首轮后用)", "toc-zhiyun"),
            act_local("期末考点与题型速查手册 (考前冲刺用)", "toc-handbook"),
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
        "campus": "跨校区上机考场",
        "format": "PTA 机考 120m（理论 15:30-16:40 共 70m，提前 1m 开放 + 实验 16:40-17:30 共 50m 无缝切换；平50%+末50%）",
        "redlines": [
            "【12-30 学在已交复核】学在浙大《考试须知》作业已显示「已交」（12-31 23:59 截止，计平时作业分，留存截图即可）",
            "01-12 10:00 玉泉 TOC 结束立刻跨校区转场；必带实体身份证/学生证/校园卡（电子卡无效），东门入场/西门离场，考前 20m 到位（换机 5m 内不补时，草稿纸统一发放）",
            "官方 OMS 硬红线：全程勿退 OMS（理论切实验若遇并发延迟切勿关闭 OMS），理论 15:30-16:40（70m，提前 1m 开放，选择性填空每题随手保存）连开记事本都会截屏记违规！结束直接无缝切实验 16:40-17:30（50m），每题必点「提交本题作答」，脚下勿踢断网线",
            "12-29/12-30 沈睿与沈钦仙双师实锤：已取消早年「实验必须完整 AC 一题」硬限制（改按测试点踩点给分，全卷仅设一条约 50-55 分合卷及格线）；排序算法/全排列/DP/if __name__=='__main__' 均不考，OOP 仅阅读级（8.1-8.2）；理论除 2.7/6.7.2/7.3/7.4/8.3-8.5，实验除 2.7/6.7.2；01-04 08:00 补周四机房自由答疑（无新课）",
            "惯性坑警示（含阶段测四 6 道新错题）：禁 i++、str 不可变、sort/update→None、可变默认参数 def app(L=[])、r+ 可读写、'x' 抛 FileExistsError、dict(Jan=31) 键值与 len(set)",
        ],
        "exerciseUrl": "https://dou307.github.io/py-exercises/",
        "videos": [
            {"tier": "12-29本班P0", "title": "沈睿 86924 L16（期末删节表实拍 + 阶段测四讲评 + 不考手写排序/OOP阅读级）", "ts": "04:01-10:34 / 56:29-90:40 / 94:50-96:54", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86924&sub_id=2016128"},
            {"tier": "12-30平行班P1", "title": "沈钦仙 87435 L16（合卷及格线 + 不考排序/全排列/DP + 考场实操）", "ts": "05:49-07:40 / 76:54-89:14", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87435&sub_id=2017210"},
            {"tier": "12-29平行班P1", "title": "沈睿 86997 L16（取消必须 AC 一题旧规 + 01-04 补 12-31 自由答疑确认）", "ts": "54:30-54:45 / 71:44-72:11", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86997&sub_id=2016165"},
            {"tier": "12-29平行班P1", "title": "沈睿 86998 L16（排除全排列/冒泡/选择排序 + 二次确认按点给分）", "ts": "06:14-06:36 / 62:50-63:04 / 91:45-92:02", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86998&sub_id=2016166"},
            {"tier": "12-29提醒", "title": "沈钦仙 86996 L16（机房 IDE 与理论段开记事本亦截屏红线）", "ts": "03:18-07:04 / 95:05-96:00", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86996&sub_id=2016164"},
            {"tier": "12-28官宣", "title": "李峰 85923 L15（官方4页《考试须知》+删节表+综合复习）", "ts": "16:58-22:31 / 78:27-82:55", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85923&sub_id=2015494"},
            {"tier": "12-28官宣", "title": "郑阳明 85920 L15（考试须知与 OMS 考场全流程）", "ts": "40:16-45:35", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85920&sub_id=2015491"},
            {"tier": "12-28补充", "title": "孟炳泉 85922 L15（实验复习与进制转换特判 0）", "ts": "75:18-75:36 / 98:13-98:18", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85922&sub_id=2015493"},
        ],
        "weapons": [
            act_web("Python 练习站 (500题·366理论+134编程)", "https://dou307.github.io/py-exercises/", "exercise"),
            act_web("沈睿历年阶段测四·理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"),
            act_web("沈睿历年阶段测四·实验 (5)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"),
            act_web("70分理论全真仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"),
            act_web("50分钟3题实验全真仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise"),
            act_web("本人历史错题专攻", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"),
            act_local("Python 精简冲刺版课件目录 (164页·-66%)", "py-slides-trim-dir"),
            act_local("Python 课件必看与跳过速查索引", "py-slides-trim-idx"),
            act_local("26-27 官方《考试须知》完整 PDF (12-29)", "py-notice-pdf"),
            act_local("26-27 官方 Python 复习指导 PDF (12-29)", "py-review-guide"),
            act_local("沈睿 L16 课堂删节表实拍 (12-29)", "py-sr-l16-scope"),
            act_local("沈睿历年阶段测四全汇总", "py-s4"),
            act_local("mbq 29页理论笔记 PDF", "py-mbq-29p"),
            act_local("Python 笔记精简清单与恢复说明", "py-obs-trim-log"),
            act_local("考情考纲全解", "py-guide"),
            act_local("智云多师字幕考情索引", "py-zhiyun-idx"),
            act_local("期末30分编程高频模板速查 (考前用)", "py-templates"),
            act_local("考前速查与高频易错清单 (考前冲刺用)", "py-obs-cheat"),
        ],
    },
    {
        "id": "os",
        "name": "操作系统",
        "short": "OS",
        "credits": 5.0,
        "color": "#db2777",
        "examDate": "2027-01-15",
        "examTime": "10:30-12:30",
        "campus": "玉泉校区",
        "format": "全英半开卷（3 张双面 A4；末50%+实30%+机10%+平10%）",
        "redlines": [
            "Lab 0-6 与上机考已完成；考前享 01-12 晚~01-15 早 2.5 天专属期；12-31 停课，01-04 L31 为末课；无判断题，全英禁问词义",
            "【12-29 伍赛 L30 重大预警】复习课专讲 Timestamp-Ordering（R-TS/W-TS 读写时间戳回滚判定）例题，A4 面 3 须增补 4 行回滚公式防突袭（Monitor/CV 仍不考）",
            "L30 点名必考与 A4 补丁：CPU 甘特图+WT/TAT/RT、多线程 join+exec、N 线程 Reusable Barrier、三段复合 EAT (401.2μs) 与干净/脏页反推、冷启动缺页、MBR vs VBR、128GB/8KB 最小 FAT 3 字节陷阱 (48MB)",
            "刷题闭环：浙大 285 题（6 套含 26-27 复习精选 28 题，已入站 Ch6/Ch11 五道伍赛随堂原题）全清 + 王道去重新题 ≥430 道",
            "01-14 下午双面打印 3 张 A4（≥7.5pt 三栏）并做 3-5 秒纸面检索压测",
        ],
        "exerciseUrl": "https://dou307.github.io/os-exercises/",
        "videos": [
            {"tier": "12-29本班P0", "title": "伍赛 86634 L30（12-29 期末复习课：Ch13 I/O + 21 组高仿真样题含 Timestamp-Ordering）", "ts": "03:21-18:54 / 19:31-69:01 / 69:03-98:21", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2015940"},
            {"tier": "12-29印证P1", "title": "季江民 87105 L31（全英文禁问词义 + 同步信号量填空印证）", "ts": "31:53-32:42 / 61:56-63:41", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87105&sub_id=2037970"},
            {"tier": "追更", "title": "伍赛 86634 L31（01-04 14:15 补周四课 · 最后总复习课，12-31 学生节停课）", "ts": "01-04 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2017754"},
        ],
        "weapons": [
            act_web("OS 练习站 (1040全英题)", "https://dou307.github.io/os-exercises/", "exercise"),
            act_web("浙大真题与作业专区 (285题/6套)", "https://dou307.github.io/os-exercises/#/zju", "exercise"),
            act_web("24-25 OS 期末整卷直刷 (37题)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?i=0", "exercise"),
            act_web("26-27 复习课件与薄弱精选直刷 (28题)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2026-focus-drill?i=0", "exercise"),
            act_web("OS 全站错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"),
            act_web("模考与随机组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise"),
            act_local("Obsidian OS 笔记 (Ch1)", "os-obs-1"),
            act_local("OS 功利精简版 PDF 目录 (15份574页·-61%)", "os-slides-trim-dir"),
            act_local("伍赛 OS 原版课件目录 (留档)", "os-slides-dir"),
            act_local("OS 笔记精简清单与恢复说明", "os-obs-trim-log"),
            act_local("24-25 OS 回忆卷带答案 PDF", "os-exam-2425"),
            act_local("23-24 OS 回忆卷 7图 PDF", "os-exam-2324"),
            act_local("2016-2026 历年回忆卷汇编", "os-exams-all"),
            act_local("伍赛复习精简 PDF (Ch1-5 · 首轮后用)", "os-trim-rev-1-5"),
            act_local("伍赛复习精简 PDF (Ch6-9 · 首轮后用)", "os-trim-rev-6-9"),
            act_local("12-29 伍赛 L30 复习课逐题精要与 A4 补丁 (首轮后用)", "os-1229-l30"),
            act_local("OS PPT 必看索引与 6 面 A4 缩排蓝图 (制A4用)", "os-slides-trim-idx"),
            act_local("OS 补天计划与A4六面蓝图 (制A4用)", "os-plan"),
            act_local("3张A4底板目录 (THiNK/NoughtQ · 制A4用)", "os-a4-dir"),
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
        "campus": "玉泉校区（12-31 上午 Lab 4 验收 · 01-04 10:00 期末现场展示）",
        "format": "无统考；12-31 上午 Lab 4 现场验收；01-03 23:59 C 同学交期末报告 PDF（A/B 交会话记录 6）；01-04 10:00-12:25 补周四课期末现场展示",
        "redlines": [
            "12-31（周四）学生节全校停课，但上午 09:00-12:00 需参加 LDSDT Lab 4 现场验收（上午全占、已清空其他学习任务）",
            "01-03 23:59 截止：C 同学交期末报告 PDF（目标 01-02 定稿）、A/B 队友提交《会话记录 6》；01-03 下午预留 2.0h 专门制作期末展示 PPT",
            "01-04（周一）补 12-31 周四课：10:00-12:25 必到现场进行 LDSDT 期末展示与验收（智云 88673 L8），务必带齐 PPT、演示环境与报告材料",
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
    {"id": "ms-mg-1227", "date": "2026-12-27", "time": "13:25", "subject": "mg", "type": "class", "title": "毛概调课（必到）", "detail": "教学楼（教室见钉钉群），记主观题范围与教务原序号"},
    {"id": "ms-py-hw10", "date": "2026-12-27", "time": "23:00", "subject": "py", "type": "ddl", "title": "Python PTA 练习 10 截止", "detail": "已出分：11/11 AC，50/50 满分（wrong: 0）"},
    {"id": "ms-cn-lab6", "date": "2026-12-27", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网 Lab 6 截止", "detail": "确认学在浙大已上传"},
    {"id": "ms-cv-1228", "date": "2026-12-28", "time": "17:50", "subject": "cv", "type": "update", "title": "CV L15 划考纲", "detail": "核对检测/分割/Self-Attention 边界"},
    {"id": "ms-multi-1229", "date": "2026-12-29", "time": "18:00", "subject": "toc", "type": "update", "title": "四科末课追更", "detail": "高艺 CN L16 / 郑乾 TOC Quiz 3 (22题原卷·入站21题) / 沈睿 Py L16 / 伍赛 OS L30"},
    {"id": "ms-ldsdt-lab4-1231", "date": "2026-12-31", "time": "09:00-12:00", "subject": "ldsdt", "type": "class", "title": "LDSDT Lab 4 现场验收（上午全占）", "detail": "12-31 学生节停课但上午需到场完成 Lab 4 现场验收；上午已清空其他学习安排"},
    {"id": "ms-bs-1231", "date": "2026-12-31", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "B/S 性能实验截止（学在已交）", "detail": "12-30 学在核验性能对比与期末大程均显示「已交」；考前复核留证即可"},
    {"id": "ms-py-notice-1231", "date": "2026-12-31", "time": "23:59", "subject": "py", "type": "ddl", "title": "Python 学在《考试须知》截止（学在已交）", "detail": "12-30 学在核验已显示「已交」；留存确认截图即可"},
    {"id": "ms-nlp-check", "date": "2027-01-02", "time": "20:00", "subject": "ldsdt", "type": "ddl", "title": "NLP 课程大作业（36分）交付渠道与回执核验", "detail": "学在 NLP 为 0 作业，本地含报告/PPT录屏/代码要求，务必与队友确认最终提交渠道与回执"},
    {"id": "ms-ldsdt-ddl", "date": "2027-01-03", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "LDSDT 期末报告 PDF & 会话记录 6 截止", "detail": "C 同学交期末报告 PDF（目标 01-02 定稿），同步核对 A/B 队友提交《会话记录 6》与明日展示 PPT/演示包"},
    {"id": "ms-cn-hw6", "date": "2027-01-03", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网 hw6 截止", "detail": "21:30 前核验 hw6（含 Q6 8.704 kbps）已上传"},
    {"id": "ms-ldsdt-1231", "date": "2027-01-04", "time": "10:00-12:25", "subject": "ldsdt", "type": "class", "title": "LDSDT 期末现场展示与验收（补 12-31 周四课）", "detail": "12-31 学生节全校停课，01-04 10:00-12:25 补周四课并现场进行期末展示（智云 88673 L8），务必带齐 PPT 与演示环境"},
    {"id": "ms-rev-0104", "date": "2027-01-04", "time": "16:00", "subject": "os", "type": "update", "title": "补周四课全科追更（OS 四班 / 毛概七班 / Python 答疑）", "detail": "12-31 学生节停课补周四课：Python 08:00 答疑 / LDSDT 10:00 期末现场展示 / OS 四班 14:15 末课 / 毛概 7 班末课"},
    {"id": "ms-makeup-0105", "date": "2027-01-05", "time": "10:00-12:25", "subject": "ldsdt", "type": "class", "title": "补 01-01 周五课：B/S 可选展示 & 飞盘/LDSDT 实验确认", "detail": "01-01 元旦停课补周五课：10:00-12:25 B/S(88164 L15)可选现场展示(已交文档录屏可免到)；08:00 飞盘与 14:15 LDSDT 实验按群确认是否已结课"},
    {"id": "ms-cv-hw-check", "date": "2027-01-07", "time": "20:00", "subject": "cv", "type": "ddl", "title": "CV 平时作业 FTP 提交回执核验（考前口头要求）", "detail": "12-30 CV L16 老师口头强调尽量考前交齐作业；学在无条目，务必核查校内 FTP 提交回执"},
    {"id": "ms-exam-cv", "date": "2027-01-08", "time": "14:00-16:00", "subject": "cv", "type": "exam", "title": "统考 #1：计算机视觉", "detail": "14:00-16:00 玉泉 · 闭卷全主观（13:30 到场候考）"},
    {"id": "ms-exam-mg", "date": "2027-01-09", "time": "14:00-16:00", "subject": "mg", "type": "exam", "title": "统考 #2：毛概", "detail": "14:00-16:00 玉泉 · 试卷与答题卷左上角双填原序号(对+1/错-1)，辨析禁「片面」（13:30 到场候考）"},
    {"id": "ms-toc-hw2", "date": "2027-01-09", "time": "23:59", "subject": "toc", "type": "ddl", "title": "计算理论 HW2 截止", "detail": "本地 12 页 PDF，考完毛概上传学在浙大"},
    {"id": "ms-exam-cn", "date": "2027-01-11", "time": "10:30-12:30", "subject": "cn", "type": "exam", "title": "统考 #3：计算机网络", "detail": "10:30-12:30 玉泉 · 全英闭卷无计算器（10:15 到场候考）"},
    {"id": "ms-exam-toc", "date": "2027-01-12", "time": "08:00-10:00", "subject": "toc", "type": "exam", "title": "统考 #4：计算理论", "detail": "08:00-10:00 玉泉 · 考完立刻去紫金港（07:45 到场候考）"},
    {"id": "ms-exam-py", "date": "2027-01-12", "time": "15:30-17:30", "subject": "py", "type": "exam", "title": "统考 #5：Python", "detail": "15:30-17:30 紫金港 · 15:10 东门到场；理论 15:30-16:40（70m）+ 实验 16:40-17:30（50m，无缝切换）"},
    {"id": "ms-exam-os", "date": "2027-01-15", "time": "10:30-12:30", "subject": "os", "type": "exam", "title": "统考 #6：操作系统", "detail": "10:30-12:30 玉泉 · 带 3 张双面 A4（10:15 到场候考）"},
    {"id": "ms-cn-proj", "date": "2027-01-17", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网期末 Project 截止", "detail": "1000字+报告、demo 视频与源码包"},
]

# ---------------------------------------------------------------------------
# 6. Complete 20-Day Hour-by-Hour Sprint Schedule (2026-12-27 ~ 2027-01-15)
# ---------------------------------------------------------------------------
DAYS = [
    # ===================== 历史基线 (12-27 ~ 12-28 · 已过日期，CN Ch1 笔记+前60题已完成) =====================
    {
        "date": "2026-12-27",
        "weekday": "周日",
        "phase": "起步归档",
        "theme": "【历史归档】CN Ch1 概述已完成（笔记 + 前 60 题）+ 毛概调课与 DDL 归档",
        "alert": "【历史归档】12-27～12-28 事务已过；未开工科目已按零基础正课精学节奏重排至 12-29 14:00 起。",
        "tasks": [
            task("d01-cn1", "cn", "morning", "08:00-10:30", 2.5,
                 "CN 考情红线 + Ch1 概述（笔记 + 前 60 题已完成）",
                 "已精读智云考情汇总与 Obsidian Ch1，并在 cn-exercises 完成 Ch1 前 60 题；剩余 32 题归入第二梯队选刷池。",
                 [act_local("智云考情汇总", "cn-zhiyun"), act_local("Obsidian CN Ch1", "cn-obs-1"), act_local("本班 Ch1 PPT", "cn-ppt-1"), act_web("CN Ch1 浙大直刷", "https://dou307.github.io/cn-exercises/#/practice/1?pool=zju", "exercise")], "must"),
            task("d01-mg-cls", "mg", "afternoon", "13:15-16:00", 2.8,
                 "【必到】毛概赵永帅班调课（含签到与留档）",
                 "记主观题精确范围（导论+1/2/3/4/6章）、本人教务名单原序号、确认平时分结算（13:15-16:00 共 2.8h 含签到与拍档）。",
                 [act_zy("本班智云留档", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "12-27 调课回放"), act_local("毛概智云考情", "mg-zhiyun")], "must", "刚需到课"),
            task("d01-ddl", "cn", "evening", "22:45-23:15", 0.5,
                 "DDL 核验：Python 练习 10 & 计网 Lab 6",
                 "Python PTA 练习 10 已核验 11/11 全交（50/50）；核查学在浙大计网 Lab 6 已交。",
                 [act_web("Python 练习10", "https://dou307.github.io/py-exercises/#/source/s16", "exercise")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2026-12-28",
        "weekday": "周一",
        "phase": "事务归档",
        "theme": "【历史归档】事务处理日（原 12-28 全部 5 项任务已顺移至 12-29～01-03，零遗漏）",
        "alert": "【历史归档】12-28 原排程 5 项任务已全部顺移至 12-29 起，当日无待办任务。",
        "tasks": [],
    },

    # ===================== PHASE 1: 黄金夯实期 (12-29 14:00 正式重启 ~ 01-05) =====================
    {
        "date": "2026-12-29",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "14:00 零基础正课重启：CN Ch2 + CV 主线一破冰 (笔记+精简PPT) + OS Ch1-2 + 跳读边界核对",
        "alert": "已重构为零基础按章精学策略：起步不看概括性的全书总复习与考前速查（全部后置到各科首轮学完后的冲刺期），直接按「章笔记 + 精简版 PPT + 刷题」推进。",
        "tasks": [
            task("d01-cn2", "cn", "afternoon", "14:00-17:00", 3.0,
                 "CN Ch2 物理层：笔记 + 精简 PPT + 浙大 44 题",
                 "精读 Obsidian Ch2（Nyquist/Shannon 取小、dB 换算、编码调制、CDMA 内积、PCM/T1/E1），波形图卡壳直接翻韩劲松 Ch2 精简版 PPT（48页）；在 cn-exercises 刷清第一梯队浙大 Ch2 44 题。",
                 [act_local("Obsidian CN Ch2", "cn-obs-2"), act_local("韩劲松 Ch2 精简 PPT", "cn-trim-2"), act_local("CN PPT 必看导航", "cn-slides-trim-idx"), act_web("CN Ch2 浙大 44 题直刷", "https://dou307.github.io/cn-exercises/#/practice/2?pool=zju", "exercise")], "must"),
            task("d01-cv1", "cv", "evening", "18:15-20:45", 2.5,
                 "CV 主线一破冰：Ch1-3 笔记 + 02/03 精简版 PPT + 速通讲义",
                 "跳过全书总复习视频与考前速查（均已后置至首轮学完后的考前冲刺）；直接按章精读 Obsidian CV Ch1-3、02/03 精简版 PPT 与速通讲义 1-3 站，吃透连通域/卷积/Canny/Hough 图解。",
                 [act_local("Obsidian CV 总目录", "cv-obs-index"), act_local("Obsidian CV Ch1", "cv-obs-1"), act_local("Obsidian CV Ch2", "cv-obs-2"), act_local("Obsidian CV Ch3", "cv-obs-3"), act_local("PPT 02 精简版", "cv-trim-02"), act_local("PPT 03 精简版", "cv-trim-03"), act_local("零基础速通讲义", "cv-causal")], "must"),
            task("d01-os1", "os", "evening", "21:00-23:00", 2.0,
                 "OS Ch1-2(+2.1) 精简笔记 + 精简课件 + 浙大 30 题",
                 "速览已精简 Obsidian OS Ch1-2（系统调用/双模式/OS 结构图翻伍赛 Ch1-2 精简 PDF）；在 os-exercises 刷清第一梯队浙大 Ch1-2(+2.1) 30 题（Ch1-2 408 91 题归下方选刷池）。",
                 [act_local("Obsidian OS Ch1", "os-obs-1"), act_local("Obsidian OS Ch2", "os-obs-2"), act_local("伍赛 Ch1 精简 PDF", "os-trim-1"), act_local("伍赛 Ch2 精简 PDF", "os-trim-2"), act_web("OS Ch1 浙大 (14)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=1&bank=zju", "exercise"), act_web("OS Ch2 浙大 (13)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2&bank=zju", "exercise"), act_web("OS Ch2.1 浙大 (3)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2.1&bank=zju", "exercise")], "core"),
            task("d02-sync", "cv", "evening", "23:05-23:50", 0.8,
                 "跳读范围核对：CV PPT 跳页目录 + 毛概范围页（不碰考前速查）",
                 "20m 仅核对《CV PPT 必看与跳读索引》确认各章可跳页（《CV 考前速查与高频易错清单》与《备考指南》已全部后置至 01-06～01-08 考前冲刺）；25m 核对毛概陈晓伟 6 页范围样卷与赵永帅 1 页范围单。",
                 [act_local("CV PPT 跳读索引", "cv-slides-trim-idx"), act_local("陈晓伟 12-28 全题型样卷 (6页)", "mg-cxw-1228"), act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227")], "core", "范围定锚"),
            task("d01-cn1-extra", "cn", "evening", "选刷", 1.0,
                 "【选刷·408】CN Ch1 概述剩余 32 题补漏",
                 "已完成 Ch1 前 60 题，剩余非核心 408 题归入第二梯队按薄弱点选刷。",
                 [act_web("CN Ch1 408 直刷", "https://dou307.github.io/cn-exercises/#/practice/1?pool=core", "exercise")], "flex", "408 选刷", tier="extra"),
            task("d03-cn2-408", "cn", "evening", "选刷", 1.5,
                 "【选刷·408】CN Ch2 物理层 408 常规 50 题",
                 "非重点章 408 拓展题库，按 Nyquist/Shannon/CDMA 薄弱点抽刷。",
                 [act_web("CN Ch2 408 直刷 (50)", "https://dou307.github.io/cn-exercises/#/practice/2?pool=core", "exercise")], "flex", "408 选刷", tier="extra"),
            task("d03-os1-408", "os", "evening", "选刷", 2.0,
                 "【选刷·408】OS Ch1-2 概述与结构 408 常规 91 题",
                 "非重点章 408 拓展题库（Ch1 56 题 + Ch2 35 题），按错题薄弱概念抽刷。",
                 [act_web("OS Ch1 408 直刷 (56)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=1&bank=408", "exercise"), act_web("OS Ch2 408 直刷 (35)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2&bank=408", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },
    {
        "date": "2026-12-30",
        "weekday": "周三",
        "phase": "黄金夯实期",
        "theme": "CN Ch3 上 (4h) + CV 主线一收官 (4h · 笔记+PPT) + OS Ch3-4 (3h) + 毛概起步",
        "alert": "重点章 CN Ch3 已拆为两天共 7.5h（今日笔记+精简 PPT+浙大 85 题，明日 408 163 题攻坚），拒绝赶工！",
        "tasks": [
            task("d02-cn3", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 重点章 Ch3 链路层（上）：笔记 + 精简 PPT + STP + 浙大 85 题",
                 "精读 Ch3（成帧/CRC/海明、GBN/SR 效率 RTT+2T_frame、CSMA/CD、802.11 帧 3 地址与 RTS/CTS、VLAN、STP 三步选举、自适应树），协议图翻韩劲松 Ch3/Ch4 精简 PPT；刷通浙大 Ch3 85 题。",
                 [act_local("Obsidian CN Ch3", "cn-obs-3"), act_local("韩劲松 Ch3 精简 PPT", "cn-trim-3"), act_local("韩劲松 Ch4 精简 PPT", "cn-trim-4"), act_local("许海涛 L16 STP补漏", "cn-xht-l16"), act_web("CN Ch3 浙大 85 题直刷", "https://dou307.github.io/cn-exercises/#/practice/3?pool=zju", "exercise")], "must"),
            task("d02-cv2", "cv", "afternoon", "13:00-17:00", 4.0,
                 "CV 主线一收官：Harris + SIFT + RANSAC + 金字塔（笔记+精简 PPT）",
                 "读 Obsidian CV Ch4-5、讲义 4-6 站与 04a/04b/10 精简版 PPT（Harris 推导卡壳再看 L04 单章正课片段）；默写 Harris M 推导与 RANSAC 概率公式；刷主线一真题对 05 详解。",
                 [act_local("Obsidian CV Ch4 Harris/SIFT", "cv-obs-4"), act_local("Obsidian CV Ch5 拼接/RANSAC", "cv-obs-5"), act_local("PPT 04a Harris 精简版", "cv-trim-04a"), act_local("PPT 04b SIFT 精简版", "cv-trim-04b"), act_local("PPT 10 拼接 精简版", "cv-trim-10"), act_zy("L04 Harris单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=1997451", "67:25-96:00"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d02-os2", "os", "evening", "18:50-21:50", 3.0,
                 "OS 重点章 Ch3 进程 + Ch4 线程：笔记 + 精简课件 + 浙大 43 题 + 408 核心",
                 "精读 Obsidian OS Ch3-4（进程五态、fork 树与多线程 join+exec 翻伍赛 Ch3-4 精简 PDF）；刷通浙大 Ch3-4 全 43 题（29+14）并完成 408 进程/线程核心题。",
                 [act_local("Obsidian OS Ch3", "os-obs-3"), act_local("Obsidian OS Ch4", "os-obs-4"), act_local("伍赛 Ch3 精简 PDF", "os-trim-3"), act_local("伍赛 Ch4 精简 PDF", "os-trim-4"), act_web("OS Ch3 浙大 (29)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=3&bank=zju", "exercise"), act_web("OS Ch3 408 (64)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=3&bank=408", "exercise"), act_web("OS Ch4 浙大 (14)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=4&bank=zju", "exercise"), act_web("OS Ch4 408 (24)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=4&bank=408", "exercise")], "must"),
            task("d01-mg1", "mg", "evening", "22:00-23:40", 1.7,
                 "毛概本班 1 页范围 + 选择题导论/1-2章精背",
                 "先用 10m 看赵永帅 12-27 1 页范围与 8m 指导回放定界（《04 智云全书精华》已后置至 01-07 考前复盘）；再按章精背《01 选择题必背》导论与 1-2 章（标出教材 P3 与 P17 确定性原句）。",
                 [act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227"), act_zy("赵永帅本班8m指导", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "74:09-82:17"), act_local("01 选择题必背", "mg-choice")], "core"),
        ],
    },
    {
        "date": "2026-12-31",
        "weekday": "周四",
        "phase": "黄金夯实期",
        "theme": "【上午 Lab 4 现场验收】LDSDT Lab 4 验收 (上午全占) + CN Ch3 408 + 毛概 + CV 主线二",
        "alert": "12-31 全校学生节停课，但上午 09:00-12:00 需完成 LDSDT Lab 4 现场验收（上午无其他学习安排）；原周四 LDSDT 正课改至 01-04 10:00-12:25 期末现场展示；B/S 性能实验与 Python《考试须知》学在均已交。",
        "tasks": [
            task("d05-ldsdt-lab4", "ldsdt", "morning", "09:00-12:00", 3.0,
                 "【必到】LDSDT Lab 4 现场验收（上午全占）",
                 "上午全程用于 LDSDT Lab 4 现场演示与验收（不安排其他复习任务）；验收结束留 75m 午餐休整，13:15 再启动下午 CN 主线。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "现场验收", buffer="08:45 提前到场调试"),
            task("d05-cn3-408", "cn", "afternoon", "13:15-16:45", 3.5,
                 "CN 重点章 Ch3 链路层（下）：408 重点 163 题攻坚与复盘",
                 "集中刷通 CN Ch3 408 核心题库（CRC/海明码、GBN/SR 窗口与效率、CSMA/CD 退避与最小帧长、交换机/VLAN），错题自动收藏即时复盘。",
                 [act_web("CN Ch3 408 必刷 (163)", "https://dou307.github.io/cn-exercises/#/practice/3?pool=core", "exercise"), act_local("Obsidian CN Ch3", "cn-obs-3")], "must"),
            task("d04-mg2", "mg", "afternoon", "16:55-18:15", 1.3,
                 "毛概选择 3-8 章必背 + 高永第七章精选",
                 "速背《01 选择题必背》3-8 章（第 5 章免大题但客观题权重极高）+ 高永第七章精选 + 10 大坑。",
                 [act_local("高永第七章客观题精选 (3页)", "mg-gy-ch7"), act_local("01 选择题必背", "mg-choice"), act_web("校内思政刷题器", "https://study.zjueva.net", "exercise")], "core"),
            task("d03-cv3", "cv", "evening", "19:00-22:15", 3.3,
                 "CV 主线二：成像几何 + 张正友 + 双目/结构光/ICP（笔记+精简 PPT）",
                 "读 Obsidian CV Ch7-8、讲义主线二并对照 06/07 精简版 PPT 几何光路图（标定与结构光卡壳再看单章正课片段）；手画 4 图并练齐次投影与 s.t. K>1。",
                 [act_local("Obsidian CV Ch7 成像/标定", "cv-obs-7"), act_local("Obsidian CV Ch8 双目/结构光", "cv-obs-8"), act_local("PPT 06 标定 精简版", "cv-trim-06"), act_local("PPT 07 双目/结构光 精简版", "cv-trim-07"), act_local("零基础速通讲义", "cv-causal"), act_zy("A4 张正友单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1810822", "75:00-96:00"), act_zy("A6 结构光单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1813959", "15:00-45:00"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d05-bs-ddl", "ldsdt", "evening", "22:25-22:55", 0.5,
                 "已交复核：B/S 性能实验 & Python《考试须知》（学在均已交）",
                 "12-30 学在核验两项（含 B/S 期末大程）均已显示「已交」；今晚快速确认附件与截图留证无误即可。",
                 [act_local("打开 BS perf-lab 目录", "bs-perf-dir"), act_local("12-29 Python 考试须知 PDF", "py-notice-pdf")], "ddl", "已交复核"),
            task("d05-course-audit", "ldsdt", "evening", "22:55-23:30", 0.6,
                 "非统考交付与补课核验：LDSDT 展示分工 + NLP 大作业 + CV FTP 回执",
                 "睡前 35m 线上收口：对齐 LDSDT A/B 队友报告/会话记录 6 与 01-04 期末展示 PPT 分工；核对 NLP 36 分提交渠道、CV FTP 回执及 01-05 补周五课出勤确认。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir"), act_local("CV 平时作业与 FTP 规则", "cv-ref")], "core", "防漏核验"),
        ],
    },
    {
        "date": "2027-01-01",
        "weekday": "周五",
        "phase": "黄金夯实期",
        "theme": "【元旦法定停课】CN Ch4 上 + CV 主线三 + TOC Ch1 起步 + LDSDT 报告骨架 + OS Ch5-8 上",
        "alert": "2026-11-23 教务置顶通知明确 01-01（周五）元旦停课、改至 01-05（周二）补课；重点章 CN Ch4 网络层（30 分大题核心）拆为两天共 7.3h 攻坚。",
        "tasks": [
            task("d03-cn4", "cn", "morning", "08:00-11:30", 3.5,
                 "CN 重点章 Ch4 网络层（上 · 30分核心）：笔记 + 精简 PPT + 浙大 72 题",
                 "跳过 5.6/5.7/5.8 与移动 IPv4！精读 Obsidian Ch4 并对照韩劲松 Ch5 精简 PPT（195页：CIDR/VLSM、最长前缀、IPv4 1B/4B/8B 分片、NAT、ICMP、RIP/OSPF/BGP 热土豆、RPF、IPv6、SDN/Google B4）；刷通浙大 Ch4 72 题（高艺全书总复习已后置至 01-06）。",
                 [act_local("Obsidian CN Ch4", "cn-obs-4"), act_local("韩劲松 Ch5 精简 PPT (195页)", "cn-trim-5"), act_web("CN Ch4 浙大 72 题直刷", "https://dou307.github.io/cn-exercises/#/practice/4?pool=zju", "exercise")], "must"),
            task("d04-cv4", "cv", "afternoon", "12:30-15:10", 2.7,
                 "CV 主线三（迭代 LK 光流/分割）+ PCA/Eigenface/BoW（笔记+精简 PPT）",
                 "读已同步 L15 划纲的 Obsidian CV Ch9 & Ch6 并对照 05/08/09/11 精简版 PPT（光流孔径错觉卡壳再看 A7 单章正课片段，不再看概括性夏班总复习）；重点吃透迭代 LK 三步闭环、K-means/Mean Shift 与 PCA 第一主成分。",
                 [act_local("Obsidian CV Ch9 光流/分割", "cv-obs-9"), act_local("Obsidian CV Ch6 PCA/识别", "cv-obs-6"), act_local("PPT 05 PCA 精简版", "cv-trim-05"), act_local("PPT 08 光流 精简版", "cv-trim-08"), act_local("PPT 09 分割 精简版", "cv-trim-09"), act_local("PPT 11 BoW 精简版", "cv-trim-11"), act_zy("A7 本届光流单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2005406", "79:34-98:23"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d05-toc0", "toc", "afternoon", "15:20-16:50", 1.5,
                 "TOC 起步 Ch1 集合/关系/可数性（笔记 + 顾实 31 页精简课件）",
                 "起步不看全书考前速查手册（已后置至 01-10～01-12 冲刺期）；直接精读 Obsidian TOC Ch1 并对照顾实 Ch1 精简课件（31页），手推康托尔对角线并刷 toc-exercises Ch1 真题与郑乾 Quiz1 基础题。",
                 [act_local("Obsidian TOC Ch1", "toc-obs-1"), act_local("顾实 Ch1 精简课件 (31页)", "toc-trim-ch1"), act_web("TOC 核心真题 (114)", "https://dou307.github.io/toc-exercises/#/bank/core", "exercise"), act_local("26-27 郑乾 Quiz1-2", "toc-zq-40")], "core"),
            task("d06-ldsdt1", "ldsdt", "afternoon", "16:55-18:25", 1.5,
                 "【占位 1.5/5.0h】LDSDT 报告骨架与 01-04 期末展示素材汇集",
                 "按与队友对齐的交付进度搭报告结构，汇总日志、图表与 01-04 期末现场展示的核心素材。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d03-os3", "os", "evening", "19:05-22:50", 3.8,
                 "OS 重点章 Ch5 调度 + Ch6-7 信号量 + Ch8 死锁（上）：笔记 + 精简课件 + 浙大 87 题",
                 "精读 Obsidian OS Ch5-8 并对照伍赛 Ch5-7 精简 PDF（跳过 Monitor/CV，本章内顺手记 N 线程 Reusable Barrier 与 Timestamp-Ordering 回滚；L30 全书总复习已后置至 01-06）；刷通浙大 Ch5-8 87 题。",
                 [act_local("Obsidian OS Ch6", "os-obs-6"), act_local("Obsidian OS Ch7", "os-obs-7"), act_local("Obsidian OS Ch8", "os-obs-8"), act_local("伍赛 Ch5 精简 PDF", "os-trim-5"), act_local("伍赛 Ch6 精简 PDF", "os-trim-6"), act_local("伍赛 Ch7 精简 PDF", "os-trim-7"), act_web("OS Ch5 浙大 (35)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=5&bank=zju", "exercise"), act_web("OS Ch6 浙大 (25)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=6&bank=zju", "exercise"), act_web("OS Ch7 浙大 (15)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=7&bank=zju", "exercise"), act_web("OS Ch8 浙大 (12)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=8&bank=zju", "exercise")], "must"),
        ],
    },
    {
        "date": "2027-01-02",
        "weekday": "周六",
        "phase": "黄金夯实期",
        "theme": "CN Ch4 408 攻坚 + LDSDT 报告定稿 (3.5h) + 毛概辨析 1-12 + CV 主线四 + OS 408",
        "alert": None,
        "tasks": [
            task("d07-cn4-408", "cn", "morning", "08:00-11:45", 3.8,
                 "CN 重点章 Ch4 网络层（下）：408 重点 177 题 + CIDR/分片手算",
                 "禁用计算器攻坚 CN Ch4 408 核心题库（含 30 道综合计算：CIDR 子网划分、路由聚合、IPv4 1B/4B/8B 分片偏移、NAT 与 OSPF/BGP），复盘错题。",
                 [act_web("CN Ch4 408 必刷 (177)", "https://dou307.github.io/cn-exercises/#/practice/4?pool=core", "exercise"), act_local("Obsidian CN Ch4", "cn-obs-4")], "must"),
            task("d07-ldsdt2", "ldsdt", "afternoon", "12:45-16:15", 3.5,
                 "【占位 5.0/5.0h】LDSDT 报告定稿导出 PDF（DDL 01-03 23:59）",
                 "完成撰稿、结果表、校对并导出 PDF 交 C 同学上传（DDL 01-03 23:59），同时提醒 A/B 提交会话记录 6；明日下午预留专门 2.0h 制作 01-04 期末展示 PPT。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d07-mg3", "mg", "afternoon", "16:25-17:45", 1.3,
                 "毛概肖 1000 速刷 + 第 2/3 章简答与辨析 1-12",
                 "速刷肖 1000 毛概高频错题（第 151-300 题）；背《02 主观题必背》第 2-3 章简答与辨析 1-12（严禁写「片面」）。",
                 [act_web("校内思政刷题器", "https://study.zjueva.net", "exercise"), act_local("02 主观题高频必背", "mg-essay")], "core"),
            task("d06-cv5", "cv", "evening", "18:45-21:25", 2.7,
                 "CV 主线四收官：BP 手算 + CNN + BN + Self-Attention（笔记+精简 PPT）",
                 "读 Obsidian CV Ch10 并对照 12/15/16/17 精简版 PPT 与 12-30 L16 结课纪要（亲自补讲 CS231n 两道 BP 计算图原题定性计算题；00:58:12 起 LMMs 仅了解；课后承诺推导给起始式）；锁死目标检测自然语言 4 点、CNN 参数计算、BN 滑动平均与 Self-Attention 矩阵式。",
                 [act_local("Obsidian CV Ch10 深度/Attention", "cv-obs-10"), act_local("CV L16 结课纪要 (12-30)", "cv-l16-recap"), act_local("CV L16 核心截图 (含BP两原题)", "cv-l16-imgs"), act_local("PPT 12 BP/CNN 精简版", "cv-trim-12"), act_local("PPT 15 检测 精简版", "cv-trim-15"), act_local("PPT 16 Attention 精简版", "cv-trim-16"), act_local("PPT 17 TrainingTips 精简版", "cv-trim-17"), act_zy("S0b 本届 L16 BP补讲+结课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2017014", "26:39-58:09"), act_zy("S6 BP计算图两原题", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1807568", "36:00-57:00"), act_zy("S0 L15 Self-Attention段", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "77:40-98:11")], "must"),
            task("d07-os-proc408", "os", "evening", "21:35-23:35", 2.0,
                 "OS 重点章 Ch3-8 进程/同步/死锁 408 核心攻坚",
                 "在 os-exercises 第一梯队集中刷 408 Ch2（进程调度、信号量 P/V、死锁与银行家）高频核心题，错题自动收藏并记入 A4 要点。",
                 [act_web("OS Ch5 408 (57)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=5&bank=408", "exercise"), act_web("OS Ch6 408 (53)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=6&bank=408", "exercise"), act_web("OS Ch7 408 (28)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=7&bank=408", "exercise"), act_web("OS Ch8 408 (46)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=8&bank=408", "exercise")], "must"),
        ],
    },
    {
        "date": "2027-01-03",
        "weekday": "周日",
        "phase": "黄金夯实期",
        "theme": "CN Ch5 上 + TOC Ch2 + LDSDT 期末展示 PPT (2h) + OS Ch9-10 上 + Py 速检",
        "alert": "下午专门预留 2.0h 制作明日 10:00 LDSDT 期末现场展示 PPT 并演练讲稿！23:59 硬 DDL：LDSDT 期末报告 PDF（+确认 A/B 会话记录 6）& 计网 hw6（22:00 终检锁定回执）。",
        "tasks": [
            task("d04-cn5", "cn", "morning", "08:00-11:30", 3.5,
                 "CN 重点章 Ch5 传输层（上 · 30分核心）：笔记 + 精简 PPT + 浙大 51 题",
                 "跳过 BBR/CUBIC/QUIC！精读 Obsidian Ch5 并对照韩劲松 Ch6 精简 PPT（179页：UDP 伪首部、TCP 11 状态、seq/ack 口诀、Jacobson α×旧SRTT、未满窗不+1、Reno 两阶段 ssthresh+3 MSS→ssthresh、Nagle/SWS）；刷通浙大 Ch5 51 题。",
                 [act_local("Obsidian CN Ch5", "cn-obs-5"), act_local("韩劲松 Ch6 精简 PPT (179页)", "cn-trim-6"), act_web("CN Ch5 浙大 51 题直刷", "https://dou307.github.io/cn-exercises/#/practice/5?pool=zju", "exercise")], "must"),
            task("d05-toc2", "toc", "afternoon", "12:45-16:15", 3.5,
                 "TOC Ch2 自动机与正则语言（笔记+顾实精简课件）",
                 "读 Ch2 并对照顾实 Ch2 精简版课件（62页：子集构造含空集死态、Myhill-Nerode、RE 互转、正则泵引理、封闭性）；在线刷 toc-exercises Ch2 真题与顾实 Quiz1 + 60p 分类题集。",
                 [act_web("TOC 核心真题 (114)", "https://dou307.github.io/toc-exercises/#/bank/core", "exercise"), act_web("语言分类速判 (40)", "https://dou307.github.io/toc-exercises/#/classify/languages", "exercise"), act_local("Obsidian TOC Ch2", "toc-obs-2"), act_local("顾实 Ch2 精简课件", "toc-trim-ch2"), act_local("26-27 顾实 Quiz1", "toc-gs-q1"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_local("正则语言专题题集", "toc-regular"), act_zy("金小刚 L08 期中诊断", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1399964", "52:00-70:51")], "must"),
            task("d08-ldsdt-ppt", "ldsdt", "afternoon", "16:25-18:25", 2.0,
                 "【必做】制作 LDSDT 期末现场展示 PPT 与演练讲稿（2.0h）",
                 "基于昨日定稿报告抽取系统架构、核心方法、评测数据与 Demo 截图完成 01-04 期末展示 PPT（导出 PPTX + 防错位 PDF），并与队友核对分工页后完整演练 1 遍。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "展示 PPT"),
            task("d04-os4", "os", "evening", "19:00-22:00", 3.0,
                 "OS 重点章 Ch9 主存 + Ch10 虚存（上）：笔记 + 精简课件 + 浙大 66 题",
                 "精读 Obsidian Ch9-10 并对照伍赛 Ch8/Ch9 精简 PDF（多级页表/Sv39、三段复合 EAT 401.2μs、初始填满缺页、COW 双口径、Belady、抖动）；刷通浙大 Ch9-10 66 题。",
                 [act_local("Obsidian OS Ch9", "os-obs-9"), act_local("Obsidian OS Ch10", "os-obs-10"), act_local("伍赛 Ch8 精简 PDF", "os-trim-8"), act_local("伍赛 Ch9 精简 PDF", "os-trim-9"), act_web("OS Ch9 浙大 (32)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=9&bank=zju", "exercise"), act_web("OS Ch10 浙大 (34)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=10&bank=zju", "exercise")], "must"),
            task("d08-ddl", "ldsdt", "evening", "22:00-22:30", 0.5,
                 "DDL 终检：LDSDT 报告 & A/B 会话记录 6 & CN hw6 + 明日展示 PPT 终检",
                 "22:00 核查学在浙大 LDSDT 报告 PDF 与计网 hw6 状态「已交」，确认 A/B 队友已交会话记录 6 且明日 10:00 期末现场展示 PPT/演示包就绪（避免 23:45 卡点！）。",
                 [act_local("LDSDT 目录", "ldsdt-dir"), act_local("韩劲松班 hw6", "cn-hjs-hw")], "ddl", "DDL 核验"),
            task("d02-py1", "py", "evening", "22:35-23:15", 0.7,
                 "Python 速检（省笔记）：PTA 历史错题 + 阶段测四新错题 + 官方删节表",
                 "四次小测已覆盖全书，直接按错题诊断：25m 清 PTA 历史错题与阶段测四 6 道新错题；15m 核对 12-29 沈睿删节表实拍、官方复习指导与精简课件跳读索引（《考前速查清单》后置至 01-11～01-12 考前用）。",
                 [act_web("PTA 历史错题 (18题)", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_local("12-29 沈睿删节表实拍", "py-sr-l16-scope"), act_local("12-29 官方复习指导 PDF", "py-review-guide"), act_local("Python 精简课件索引 (164页)", "py-slides-trim-idx"), act_local("Python 精简冲刺版目录", "py-slides-trim-dir")], "core"),
            task("d08-py-ch-extra", "py", "evening", "选刷", 2.0,
                 "【选刷】Python 第 1–8 章常规巩固题库（按薄弱章抽刷）",
                 "已有基础，8 章常规题不列入主线必做，仅针对易错章按需抽刷。",
                 [act_web("Python 第 1-8 章题库", "https://dou307.github.io/py-exercises/#/chapter", "exercise")], "flex", "选刷拓展", tier="extra"),
        ],
    },
    {
        "date": "2027-01-04",
        "weekday": "周一",
        "phase": "黄金夯实期",
        "theme": "【补 12-31 周四课】CV 首轮串讲 + LDSDT 10:00 期末现场展示 + TOC Ch3 + CV 真题 + CN/OS 408",
        "alert": "12-31 学生节停课今日补周四课：10:00-12:25 LDSDT 必到期末现场展示（智云 88673 L8，09:30 起预留 30m 到场调试）；08:00-09:35 Python 沈睿实验答疑课（可选）；14:15 伍赛 OS L31 安排在 01-06 首轮学完后 2x 速听；16:15 NLP L23 按群确认是否已结课。",
        "tasks": [
            task("d06-cv-qa", "cv", "morning", "08:00-09:30", 1.5,
                 "CV 首轮后总复习验收：S1/S2 串讲答疑 + 2017/2019 精选真题",
                 "CV 四主线已于 01-02 全部学完！2x 挑看 S2 潘纲推导答疑与 S1/S0 薄弱段串起全书；限时做 2017-2019 精选真题对 05 详解，09:30 收尾预留 30m 前往 LDSDT 展示教室。",
                 [act_zy("S2 潘纲推导答疑", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "79:00-106:00"), act_zy("S1 潘纲L14全书复习", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1815199", "07:00-64:00"), act_zy("S0 本届L15划纲串讲", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "07:31-76:54"), act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "core"),
            task("d05-ldsdt-cls", "ldsdt", "morning", "10:00-12:25", 2.4,
                 "【必到】LDSDT 期末现场展示与验收（补 12-31 周四课 · 88673 L8）",
                 "12-31 学生节全校停课，今日补周四课！10:00-12:25 必到现场进行 LDSDT 期末 PPT 展示与项目验收，提前到场调试投屏/演示环境并记录现场反馈。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "期末展示", buffer="09:40 提前到场 · 调试 PPT/演示"),
            task("d09-py-lab-qa", "py", "morning", "选刷", 1.6,
                 "【选去·补周四课】Python 沈睿实验答疑课（08:00-09:35）",
                 "12-29 沈睿 L16 确认 01-04 有实验课可现场问编程题（无录播）；如有编程卡壳可与 CV 串讲互换前往机房答疑。",
                 [act_web("Python 历年实验真题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise")], "flex", "补课答疑", tier="extra"),
            task("d07-toc3", "toc", "afternoon", "13:15-16:15", 3.0,
                 "TOC Ch3 CFL + PDA + 强版泵引理 (|vxy|≤n)",
                 "读 Ch3 + 顾实 Ch3 精简版课件（70页，强版泵卡壳看 L11 单章片段）；用自测卡手写 Lemma 3.4.1 与强版泵；在线刷 Ch3 真题与分类题。",
                 [act_web("TOC 核心真题 (114)", "https://dou307.github.io/toc-exercises/#/bank/core", "exercise"), act_web("证明自测卡 (18)", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch3", "toc-obs-3"), act_local("顾实 Ch3 精简课件", "toc-trim-ch3"), act_zy("顾实 L11 强版泵引理", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100", "03:40-14:48"), act_local("26-27 郑乾 40题", "toc-zq-40")], "must"),
            task("d09-cv6", "cv", "afternoon", "16:25-18:05", 1.7,
                 "CV 闭卷手写 2020-2023 高频真题",
                 "挑核心推导/画图/BP/CNN 算题限时手写，逐题对 05 详解红笔纠偏。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d09-cn5-408", "cn", "evening", "18:55-21:20", 2.4,
                 "CN 重点章 Ch5 传输层（下）：408 重点 106 题 + Reno/RTT 手算",
                 "攻坚 CN Ch5 408 核心题库（含 20 道综合大题：TCP 三次握手/四次挥手、seq/ack、RTT 估算、拥塞控制锯齿与流控），彻底夯实 Ch5。",
                 [act_web("CN Ch5 408 必刷 (106)", "https://dou307.github.io/cn-exercises/#/practice/5?pool=core", "exercise"), act_local("Obsidian CN Ch5", "cn-obs-5")], "must"),
            task("d09-os-mem408", "os", "evening", "21:25-23:35", 2.2,
                 "OS 重点章 Ch9-10 内存/虚存 408 重点 166 题攻坚",
                 "在 os-exercises 第一梯队攻坚 408 Ch3（地址翻译、多级页表、TLB/EAT、页面置换算法、工作集与抖动），彻底打牢 OS 最高频大题区。",
                 [act_web("OS Ch9 408 (99)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=9&bank=408", "exercise"), act_web("OS Ch10 408 (67)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=10&bank=408", "exercise")], "must"),
        ],
    },
    {
        "date": "2027-01-05",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "【补 01-01 周五课】CN Ch6-7/SDN + TOC Ch4 + Py 阶段测四 + OS Ch11-15 首轮收官",
        "alert": "01-01 元旦停课今日补周五课：10:00-12:25 B/S(88164 L15) 可选现场展示（已交文档录屏可免到）；08:00 飞盘与 14:15 LDSDT 实验按群确认是否已结课！今晚完成 CN 全 7 章 + OS 全 15 章首轮收官。",
        "tasks": [
            task("d06-cn67", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch6 应用层 + Ch7 安全 + SDN：笔记 + 精简 PPT + 浙大 53 题 + Ch7 24 题",
                 "精读 Ch6（DNS/HTTP/SMTP/Base64）+ Ch7 + 韩劲松 Ch7/Ch8 精简 PPT（130页/80页，必拿对称 ECB/CBC、E_B(D_A(P)) 次序图、RSA 4步、HMAC 不防抵赖、PGP/Challenge-Response/CA/TLS；跳过 IPsec 细节与 DES/AES 轮次）+ SDN；刷清浙大 Ch6(38)+Ch7(15) 及 Ch7 24 题（高艺 143 页总复习已后置至明日 01-06）。",
                 [act_local("Obsidian CN Ch6", "cn-obs-6"), act_local("Obsidian CN Ch7", "cn-obs-7"), act_local("韩劲松 Ch7 精简 PPT (130页)", "cn-trim-7"), act_local("韩劲松 Ch8 精简 PPT (80页)", "cn-trim-8"), act_web("CN Ch6 浙大 (38)", "https://dou307.github.io/cn-exercises/#/practice/6?pool=zju", "exercise"), act_web("CN Ch7 浙大 (15)", "https://dou307.github.io/cn-exercises/#/practice/7?pool=zju", "exercise"), act_web("CN Ch7 补充 (24)", "https://dou307.github.io/cn-exercises/#/practice/7?pool=core", "exercise")], "must"),
            task("d08-toc4", "toc", "afternoon", "13:00-16:30", 3.5,
                 "TOC Ch4 图灵机 + UTM + 原始/μ-递归",
                 "读精简定稿 Obsidian Ch4 + 顾实 Ch4 精简课件（68页，重点盯紧郑乾白名单：多带↔单带 O(t(|x|+t)) 与无限制文法↔R.E.）；UTM 编码卡壳看金小刚 L15 单章片段；在线刷 Ch4 真题与机制自测卡。",
                 [act_web("TOC 核心真题 (114)", "https://dou307.github.io/toc-exercises/#/bank/core", "exercise"), act_web("UTM/NTM 自测卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch4", "toc-obs-4"), act_local("顾实 Ch4 精简课件", "toc-trim-ch4"), act_zy("金小刚 L15 UTM+停机", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879", "41:18-89:00")], "must"),
            task("d03-py2", "py", "afternoon", "16:40-18:10", 1.5,
                 "Python 必刷：沈睿阶段测四（42 理论 + 5 实验）",
                 "纯刷题无须看笔记：限时刷阶段测四理论 42 题（含 5 道 8/9 选 3）与实验 5 题（统计选课人数两届连考），错题对照沈睿 12-29 L16 讲评。",
                 [act_web("阶段测四·理论 42题", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"), act_web("阶段测四·实验 5题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"), act_zy("沈睿 L16 阶段测四讲评", "https://classroom.zju.edu.cn/livingroom?course_id=86924&sub_id=2016128", "56:29-90:40")], "must"),
            task("d05-os5", "os", "evening", "19:00-21:15", 2.3,
                 "OS Ch11 磁盘(必考) + Ch12 I/O + Ch13-15 文件/变参 inode：笔记 + 精简课件 + 浙大 54 题",
                 "精读 Obsidian Ch11-15 并对照伍赛 Ch10-13 精简 PDF（SCAN/LOOK/C-SCAN/C-LOOK、RAID 0-6/swap、变参混合 inode、MBR vs VBR、最小 FAT 3 字节陷阱 48MB、DMA 三模式；L30 全书总复习明日晚听）；刷通浙大 Ch11-15 全 54 题。",
                 [act_local("Obsidian OS Ch11", "os-obs-11"), act_local("Obsidian OS Ch13", "os-obs-13"), act_local("Obsidian OS Ch14", "os-obs-14"), act_local("伍赛 Ch10 精简 PDF", "os-trim-10"), act_local("伍赛 Ch11 精简 PDF", "os-trim-11"), act_local("伍赛 Ch12 精简 PDF", "os-trim-12"), act_local("伍赛 Ch13 精简 PDF", "os-trim-13"), act_web("OS Ch11 浙大 (11)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=11&bank=zju", "exercise"), act_web("OS Ch12 浙大 (4)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=zju", "exercise"), act_web("OS Ch13 浙大 (12)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=13&bank=zju", "exercise"), act_web("OS Ch14 浙大 (21)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=zju", "exercise"), act_web("OS Ch15 浙大 (6)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=15&bank=zju", "exercise")], "must"),
            task("d09-mg4", "mg", "evening", "21:25-22:55", 1.5,
                 "毛概同步末课范围 + 导论/1/4/6章简答与辨析 13-24",
                 "15m 核对 01-04 末课范围（主观题聚焦导论+1/2/3/4/6 章）；背简答与辨析 13-24（含第 24 题“三个代表”缺项陷阱）。",
                 [act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227"), act_zy("陶俊怡 01-04 末课", "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214", "01-04回放"), act_local("02 主观题高频必背", "mg-essay")], "must"),
            task("d10-cn6-408", "cn", "evening", "选刷", 2.0,
                 "【选刷·408】CN Ch6 应用层 408 常规 78 题",
                 "非重点章 408 拓展池，按 DNS/HTTP/邮件薄弱点选刷。",
                 [act_web("CN Ch6 408 直刷 (78)", "https://dou307.github.io/cn-exercises/#/practice/6?pool=core", "exercise")], "flex", "408 选刷", tier="extra"),
            task("d10-os45-408", "os", "evening", "选刷", 3.0,
                 "【选刷·408】OS Ch4 文件 (110题) & Ch5 I/O (120题) 408 拓展",
                 "非重点章 408 拓展池，按 inode 与磁盘调度薄弱点选刷。",
                 [act_web("OS Ch11 408 (40)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=11&bank=408", "exercise"), act_web("OS Ch12 408 (75)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=408", "exercise"), act_web("OS Ch13 408 (46)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=13&bank=408", "exercise"), act_web("OS Ch14 408 (65)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=408", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },

    # ===================== PHASE 2: 首考双线封顶期 (01-06 ~ 01-09) =====================
    {
        "date": "2027-01-06",
        "weekday": "周三",
        "phase": "考前封顶决战",
        "theme": "CV 2024/2025 闭卷模考 + TOC Ch5 归约 + 毛概母题 + CN/OS 首轮后总复习串讲",
        "alert": "CN 全 7 章与 OS 全 15 章昨日均已学完，今晚安排 1.5h 2x 速听高艺 CN L16 + 伍赛 OS L30/L31 总复习课串讲补漏！",
        "tasks": [
            task("d11-cv-mock1", "cv", "morning", "08:00-11:30", 3.5,
                 "CV 限时闭卷：2024 & 2025 两场完整真题",
                 "各限 90m 手写两场最新真题（08:00-09:30 & 09:30-11:00），11:00-11:30 对 05 详解复盘。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d11-cv-patch", "cv", "afternoon", "12:45-15:15", 2.5,
                 "CV 错题清零 + 14 章概念简答背诵 + TrainingTips 精简版",
                 "清失分推导与画图；结合考前速查清单、Ch10 与 17_TrainingTips 精简版（21页）背高频概念与 BN 滑动平均/ICS 辨析。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("Obsidian CV Ch10", "cv-obs-10"), act_local("PPT 16 Attention 精简版", "cv-trim-16"), act_local("PPT 17 TrainingTips 精简版", "cv-trim-17"), act_local("CV PPT 速查索引", "cv-slides-trim-idx"), act_local("2022 核心背诵17页", "cv-note-2022")], "must"),
            task("d09-toc5", "toc", "afternoon", "15:25-17:35", 2.2,
                 "TOC Ch5 不可判定性与归约（禁一句 Rice · 精简课件）",
                 "读 Ch5 + 顾实 Ch5 精简课件（36页）；学完 Ch1-5 再听郑乾 L15 归约串讲；用 Ch5 归约自测卡手写核对五要素并加刷顾实 Quiz 2（Ch3-5 10题）。",
                 [act_web("Ch5 归约自测卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch5", "toc-obs-5"), act_local("顾实 Ch5 精简课件", "toc-trim-ch5"), act_local("26-27 顾实 Quiz 2 (10题)", "toc-gs-q2"), act_zy("郑乾 L15 归约分类", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639", "09:40-66:00")], "must"),
            task("d11-mg5", "mg", "evening", "18:45-21:45", 3.0,
                 "毛概 9 大论述母题 + 前 3 学期精校卷",
                 "背《02 主观题必背》9 大母题（重点党建+民主集中制四个服从、十五五、2026长征90周年+建军百年；严守三大法宝不混入巩固国防）；刷《03 历年真题》前 3 套并看陈晓伟 12-28 样卷规范。",
                 [act_local("陈晓伟 12-28 全题型样卷 (6页)", "mg-cxw-1228"), act_local("02 主观题高频必背", "mg-essay"), act_local("03 6学期真题精校", "mg-exams")], "must"),
            task("d03-zy", "cn", "evening", "21:50-22:40", 0.8,
                 "首轮后总复习串讲：高艺/韩劲松 CN L16 & 伍赛 OS L30",
                 "CN 全 7 章与 OS 全 15 章首轮已学完！2x 速览高艺 87042 L16（143 页官方复习/SDN/Reno p.137）+ 12-30 韩劲松/董玮/邱劲松三班收官实录与伍赛 OS L30 21 组样题精要，补充考纲死角。",
                 [act_zy("高艺 CN L16", "https://classroom.zju.edu.cn/livingroom?course_id=87042&sub_id=2016350", "42:22-143:53"), act_zy("韩劲松 12-30 L16 总复习", "https://classroom.zju.edu.cn/livingroom?course_id=87579&sub_id=2016689", "112:09-152:18"), act_local("12-30 韩劲松及三班 L16 实录", "cn-1230-recap"), act_local("高艺 143页官方总复习 PDF", "cn-gy-143p"), act_local("12-29 高艺 L16 实录", "cn-1229-gy"), act_zy("伍赛 OS L30", "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2015940", "19:31-98:21"), act_local("12-29 伍赛 L30 精要", "os-1229-l30")], "core", "首轮后串讲"),
            task("d09-os9", "os", "evening", "22:40-23:25", 0.8,
                 "首轮后总复习串讲：伍赛 OS L31 最终删减与大题提示",
                 "OS 全 15 章学完后 2x 速听伍赛 01-04 L31 最后复习课，对照 12-29 L30 精要确认最终考点与 A4 补丁。",
                 [act_zy("伍赛 L31 最后复习课", "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2017754", "01-04回放"), act_local("12-29 伍赛 L30 精要", "os-1229-l30"), act_local("OS PPT 索引与A4蓝图", "os-slides-trim-idx")], "core", "首轮后串讲"),
            task("d11-os-warm2", "os", "evening", "选刷", 0.7,
                 "OS 保温 (2/7) + CN 端口表 15m",
                 "浙大错题 10 + 王道新题 15；过 15m CN 端口与缩写表。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_local("CN 端口速记", "cn-ports")], "flex", "选刷保温", tier="extra"),
        ],
    },
    {
        "date": "2027-01-07",
        "weekday": "周四",
        "phase": "考前封顶决战",
        "theme": "CV 盲默封顶 + CN LKJ 百题精选 + 毛概最新 3 套真题",
        "alert": "明日 14:00 统考 #1 计算机视觉；23:30 休整。",
        "tasks": [
            task("d12-cv-final1", "cv", "morning", "08:00-11:30", 3.5,
                 "CV 白纸盲默：7 推导 + 5 图 + 4 数值算题",
                 "无提示默写：Harris M&R、RANSAC 概率公式、张正友 2NK≥6K+4 (s.t. K>1)、景深/FOV/双目、结构光 bf/(f cot θ - x')、迭代 LK、PCA+BP+CNN+Attention。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d12-cv-final2", "cv", "afternoon", "12:45-14:45", 2.0,
                 "CV 官方 L14/L16 复习 PPT + 12-30 结课纪要 + 17_TrainingTips 逐页查漏",
                 "对照 12-28 划纲与 12-30 L16 结课纪要（BP 两原题 + 推导给起始式 + 考前 FTP 交齐作业），速过 25-26 L14/L16 复习 PPT 与 17_TrainingTips 精简版（21页），查符号笔误。",
                 [act_local("CV L16 结课纪要 (12-30)", "cv-l16-recap"), act_local("CV L16 核心截图 (含BP两原题)", "cv-l16-imgs"), act_local("25-26 L14 复习PPT", "cv-review-2526-l14"), act_local("25-26 L16 答疑PPT", "cv-review-2526-l16"), act_local("17_TrainingTips 精简版", "cv-trim-17"), act_local("CV 平时作业 FTP 规则", "cv-ref")], "must"),
            task("d08-cn-lkj", "cn", "afternoon", "15:00-17:30", 2.5,
                 "CN LKJ 核心英文百题精选攻坚",
                 "刷 cn-exercises LKJ100 高频英文题（卡题对 TH讠NK 162 批注 PDF 记术语），保持 CN 手感。",
                 [act_web("CN LKJ100 直刷", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj100", "exercise"), act_local("LKJ100 批注解析PDF", "cn-lkj100")], "must"),
            task("d12-mg6", "mg", "evening", "18:45-22:45", 4.0,
                 "毛概最新 3 套真题 + 伏佳佳全章盖答案自测",
                 "限时刷《03 历年真题》后 3 套；用伏佳佳自测 PDF 盖答案抽背，标出未熟题留给明日（01-08）下午考完 CV 后晚间集中清零。",
                 [act_local("03 6学期真题精校", "mg-exams"), act_local("伏佳佳全章自测", "mg-fjj-quiz"), act_local("01 选择题必背", "mg-choice")], "must"),
            task("d10-mg-rev", "mg", "evening", "22:50-23:20", 0.5,
                 "毛概考前总复盘：样题结构 + A3 答题纸 + 04 智云精华 + 王晓梅红线",
                 "速览《04 智云精华整合》阅卷要点、伏佳佳 9 道样题结构、陈晓伟 A3 答题纸规范，并加听王晓梅 12-29 最新 5m 阅卷红线（原序号双写 ±1 分、卷面过线约 40 分、论述两道小题分题号作答）。",
                 [act_local("04 智云精华整合", "mg-zhiyun"), act_zy("伏佳佳 9道样题", "https://classroom.zju.edu.cn/livingroom?course_id=82629&sub_id=1941493", "47:48-74:44"), act_zy("王晓梅 12-29 阅卷5m", "https://classroom.zju.edu.cn/livingroom?course_id=86821&sub_id=2016552", "29:21-34:31"), act_local("陈晓伟样卷答题纸", "mg-cxw-sample")], "core"),
            task("d12-py-warm", "py", "evening", "选刷", 1.0,
                 "【选刷】Python 理论弱项 + mbq 29 页易错速查",
                 "已有基础，按需速览易错理论题。",
                 [act_web("Python 本站错题本", "https://dou307.github.io/py-exercises/#/wrong/local", "exercise"), act_local("mbq 29页理论笔记", "py-mbq-29p")], "flex", "选刷保温", tier="extra"),
            task("d10-os-warm1", "os", "evening", "选刷", 0.6,
                 "OS 保温 (1/7)：错题 10 + 王道新题 15",
                 "余力打卡保温，连错 2 次的概念补入 A4。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷保温", tier="extra"),
        ],
    },
    {
        "date": "2027-01-08",
        "weekday": "周五",
        "phase": "考试周决战",
        "theme": "【统考 #1】计算机视觉 14:00-16:00 → 晚间毛概总决战",
        "alert": "14:00-16:00 计算机视觉统考（提前 20m 带证件/黑笔/直尺入场）。",
        "tasks": [
            task("d13-cv-pre", "cv", "morning", "08:00-11:30", 3.5,
                 "CV 考前复盘：速通讲义 + 红笔错题 + 5 图",
                 "只看考前速查清单、7 推导、5 标准图、BN/BP/Attention 踩分句与 7 条避坑；本步结束后 12:00 午饭小憩 30m。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d13-exam-cv", "cv", "afternoon", "14:00-16:00", 2.0,
                 "🔥 统考 #1：计算机视觉（14:00-16:00 · 2.0 学分）",
                 "正式考试 14:00-16:00（公式先写定义再推导，画图标坐标轴/光心/辅助线，计算分步写式）；建议 13:30 到场候考，16:15 前离场。",
                 [], "must", "正式考试", buffer="13:30 到场候考 · 16:15 前离场"),
            task("d13-mg-sprint1", "mg", "evening", "17:15-23:20", 6.1,
                 "毛概总决战：6 套错题 + 24 辨析 + 9 母题 + 4 张导图",
                 "过 24 辨析（禁「片面」，警惕三个代表缺项）；默背 9 母题与长征 90 周年/全面从严治党方向；清 6 套错题；硬红线：试卷与答题卷左上角双填教务原序号（对+1/错-1），简答 6-8 行控时护论述，论述两小题按题号分答。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("01 选择题必背", "mg-choice"), act_local("03 6学期真题精校", "mg-exams"), act_local("鱼小象四大章导图", "mg-yxx-maps")], "must"),
            task("d13-os-warm4", "os", "evening", "选刷", 0.4,
                 "OS 保温 (4/7)：25 题打卡（可选）",
                 "王道新题 15 + 错题 10（疲惫直接跳过）。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷保温", tier="extra"),
        ],
    },
    {
        "date": "2027-01-09",
        "weekday": "周六",
        "phase": "考试周决战",
        "theme": "【统考 #2】毛概 14:00-16:00 → 交 TOC HW2 → CN 4.5 决战启动",
        "alert": "14:00-16:00 毛概统考（试卷与答题卷左上角均写老师+周一6-8节+教务原序号，对+1/错-1）；23:59 TOC HW2 截止。",
        "tasks": [
            task("d14-mg-pre", "mg", "morning", "08:00-12:00", 4.0,
                 "毛概考前极速扫描（框架 + 时间线 + 阅卷避坑）",
                 "4 页目录盲背查漏；过时间线与 10 大坑；听王晓梅 12-29 本学期最新 5m 阅卷避坑（或旧版 8m），入场前再核教务名单原序号与班级时间防写错 -1 分；过万能套话与 4 张导图。",
                 [act_local("4页目录自检版", "mg-tree-4p"), act_local("01 选择题必背", "mg-choice"), act_zy("王晓梅 12-29 最新5m", "https://classroom.zju.edu.cn/livingroom?course_id=86821&sub_id=2016552", "29:21-34:31"), act_zy("王晓梅 8min 阅卷避坑", "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575", "31:35-39:20"), act_local("巳汜万能套话图", "mg-taohua")], "must"),
            task("d14-exam-mg", "mg", "afternoon", "14:00-16:00", 2.0,
                 "🔥 统考 #2：毛概（14:00-16:00 · 3.0 学分）",
                 "正式考试 14:00-16:00（先在试卷与答题卷左上角双填教务原序号，对+1/错-1；辨析禁「片面」；简答 6-8 行控时，两论述按题号分开作答并均衡留足 30m+）；建议 13:30 到场候考，16:15 前离场。",
                 [], "must", "正式考试", buffer="13:30 到场候考 · 16:15 前离场"),
            task("d14-toc-hw2", "toc", "afternoon", "16:45-17:15", 0.5,
                 "DDL 核验：上传计算理论 HW2（23:59 截止）",
                 "核对本地 12 页 PDF 并上传学在浙大，确认「已交」。",
                 [act_local("打开 TOC HW2 PDF", "toc-hw2-pdf")], "ddl", "DDL 核验"),
            task("d14-cn-sprint1", "cn", "evening", "18:30-23:35", 5.1,
                 "CN 4.5 决战启动：25-26 & 24-25 回忆卷 + 本班 HW1-6 & 五大陷阱",
                 "无计算器限时刷两套计院回忆卷 + 在线刷浙大历年期末真题(57)、韩劲松 HW1-6(51) 与智云陷阱+SDN(17)；复盘五大低分率陷阱与 STP/自适应树/海明距离。",
                 [act_web("浙大历年期末直刷 (57)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"), act_web("韩劲松 HW1-6 直刷 (51)", "https://dou307.github.io/cn-exercises/#/zju-practice/hjs-hw", "exercise"), act_web("智云陷阱+SDN 直刷 (17)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-extra", "exercise"), act_local("25-26 计院回忆卷", "cn-exam-2526"), act_local("24-25 计院回忆卷", "cn-exam-2425"), act_local("智云全10师考情与陷阱", "cn-zhiyun")], "must"),
            task("d10-cn-zju", "cn", "evening", "选刷", 2.0,
                 "【选刷】CN 许海涛/陆魁军平行班剩余作业补漏",
                 "选刷 xht-quiz(20) / xht-hw(70) / lkj-hw(24，含 7 连十六进制抓包) 中的薄弱项。",
                 [act_web("许海涛小测直刷 (20)", "https://dou307.github.io/cn-exercises/#/zju-practice/xht-quiz", "exercise"), act_web("许海涛作业直刷 (70)", "https://dou307.github.io/cn-exercises/#/zju-practice/xht-hw", "exercise"), act_web("陆魁军大题直刷 (24)", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj-hw", "exercise")], "flex", "选刷拓展", tier="extra"),
            task("d14-os-warm5", "os", "evening", "选刷", 0.5,
                 "OS 保温 (5/7)：错题 10 + 王道新题 15",
                 "25 题保温打卡（可选）。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷保温", tier="extra"),
        ],
    },

    # ===================== PHASE 3: 硬核三连考总决战 (01-10 ~ 01-12) =====================
    {
        "date": "2027-01-10",
        "weekday": "周日",
        "phase": "考试周决战",
        "theme": "CN (4.5学分) 全日总决战 + 晚间 TOC 预热",
        "alert": "明日 10:30 计算机网络（4.5 学分，70 短选择 + 30 分填空/计算大题，全英闭卷禁计算器）。",
        "tasks": [
            task("d15-cn-mock", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 历年真题 (23-24/21-22/18-19A) + 两套 40 题仿真",
                 "刷三套大题与在线浙大历年期末真题(57)；在 cn-exercises 跑两套 40 题英文仿真（目标 ≥90%）。",
                 [act_web("浙大历年期末直刷 (57)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"), act_local("历年回忆卷导航", "cn-exam-nav"), act_web("CN 40题浙大仿真", "https://dou307.github.io/cn-exercises/#/exam?preset=zju40", "exercise"), act_web("CN 40题408仿真", "https://dou307.github.io/cn-exercises/#/exam?preset=mock40", "exercise")], "must"),
            task("d15-cn-calc", "cn", "afternoon", "13:00-17:30", 4.5,
                 "CN 30分大题纯手算 + 错题清零 + SDN/安全",
                 "针对今年 30 分计算加量（重心在网络层与传输层），无计算器手算：Nyquist/Shannon、子网/分片(1B/4B/8B)、GBN/SR/Reno/Jacobson、RSA/Base64、16进制抓包；默画安全 E_B(D_A(P)) 次序图；清全站错题与收藏。",
                 [act_web("CN 错题直刷清零", "https://dou307.github.io/cn-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("CN 收藏直刷", "https://dou307.github.io/cn-exercises/#/queue?mode=favorites&fresh=1", "exercise"), act_local("12-28 考情实录", "cn-1228-recap"), act_local("核心考点与易混点精编", "cn-core"), act_local("网络安全专题PDF", "cn-sec-pdf")], "must"),
            task("d15-cn-wrap", "cn", "evening", "19:00-21:00", 2.0,
                 "CN 收口：14 页突击 + 中英术语/端口",
                 "过《一二的夏季 14 页突击》与术语/端口速查表，清生词。",
                 [act_local("一二的夏季 14页突击", "cn-sprint-14p"), act_local("CN 中英术语与端口", "cn-terms")], "must"),
            task("d15-toc-warm", "toc", "evening", "21:10-23:10", 2.0,
                 "TOC 预热：封闭性 3/5/4 表 + 勘误榜 + HW2",
                 "在 toc-exercises 交互刷 40 题语言五档速判与 12×4 封闭性盲测；过速查手册勘误榜、顾实 Quiz 1 与 HW2 12 题。",
                 [act_web("语言五档速判 (40)", "https://dou307.github.io/toc-exercises/#/classify/languages", "exercise"), act_web("封闭性 3/5/4 盲测", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("26-27 顾实 Quiz1 (10题)", "toc-gs-q1"), act_local("顾实班 HW1-2 题面", "toc-hw")], "core"),
            task("d15-os-warm6", "os", "evening", "选刷", 0.5,
                 "OS 保温 (6/7)：错题 10 + 王道新题 15",
                 "25 题打卡（可选，24:00 前睡）。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷保温", tier="extra"),
        ],
    },
    {
        "date": "2027-01-11",
        "weekday": "周一",
        "phase": "考试周决战",
        "theme": "【统考 #3】CN 10:30-12:30 → TOC 早八决战 + Python 精刷真题（23:30 熄灯）",
        "alert": "10:30-12:30 计网统考（禁计算器）；23:30 强制熄灯护明日 08:00 TOC + 15:30 紫金港 Python！",
        "tasks": [
            task("d16-cn-pre", "cn", "morning", "08:00-09:50", 1.8,
                 "CN 考前扫雷：五大陷阱 + 端口 + SDN",
                 "速过五大陷阱、IP 三单位、端口号与 SDN；10:00 入场（禁计算器）。",
                 [act_local("CN 智云考情陷阱", "cn-zhiyun"), act_local("CN 端口速记", "cn-ports")], "must"),
            task("d16-exam-cn", "cn", "morning", "10:30-12:30", 2.0,
                 "🔥 统考 #3：计算机网络（10:30-12:30 · 4.5 学分）",
                 "正式考试 10:30-12:30（70 短选择控时 ≤65m，留足 55m 攻 30 分填空/计算大题并验算算术；生词可举手问监考）；建议 10:15 到场落座，12:40 前离场。",
                 [], "must", "正式考试", buffer="10:15 到场候考 · 12:40 前离场"),
            task("d16-toc-sprint1", "toc", "afternoon", "13:30-17:15", 3.8,
                 "TOC 决战上：138 真题清零（含 Q3/Q2）+ 25-26 A 卷官解",
                 "在 toc-exercises 刷通全部 138 题真题库（已含 12-29 郑乾 Q3 考纲内 21 题[跳过 P/NP Q19-20、Q22 拆两问] + 顾实 Q2 10 题）+ 20 题模考；精读 25-26 A 卷官方原卷与 10 页官解。",
                 [act_web("TOC 全部真题 (138)", "https://dou307.github.io/toc-exercises/#/bank/all", "exercise"), act_web("20题限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"), act_local("12-29 三班追更全汇总", "toc-1229-recap"), act_local("26-27 郑乾 Quiz 3 原卷PDF (22题·入站21题)", "toc-zq-q3"), act_local("26-27 顾实 Quiz 2 (10题)", "toc-gs-q2"), act_local("25-26 A 卷官方原卷", "toc-exam-2526a"), act_zy("顾实 L16 25-26官解+Q2", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2016363", "09:00-53:10")], "must"),
            task("d05-py3", "py", "afternoon", "17:20-18:20", 1.0,
                 "Python 必刷：23-24 理论期末卷 & 25-26 平行班真题",
                 "纯刷真题巩固：限时刷 23-24 理论卷(20题)与 25-26 平行班真题，错题自动收藏。",
                 [act_web("23-24 理论期末卷", "https://dou307.github.io/py-exercises/#/source/cc98_2324_final", "exercise"), act_web("25-26 平行班理论", "https://dou307.github.io/py-exercises/#/source/cc98_2526_parallel", "exercise")], "must"),
            task("d16-toc-sprint2", "toc", "evening", "19:00-21:40", 2.7,
                 "TOC 决战下：默写 8 个原书证明 + 归约五要素",
                 "用 18 张遮答案自测卡盲默 8 个原书证明与 8 道高频归约（标掌握状态）；清零错题本与薄弱卡，过勘误榜。",
                 [act_web("证明/归约自测卡 (18)", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_web("薄弱证明卡清零", "https://dou307.github.io/toc-exercises/#/wrong/cards", "exercise"), act_web("客观错题清零", "https://dou307.github.io/toc-exercises/#/wrong/objective", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("全校名师 65 页精华", "toc-65p")], "must"),
            task("d08-py4", "py", "evening", "21:45-23:00", 1.3,
                 "Python 30 分编程真题热身：历年实验真题 + 四类模板",
                 "纯练编程手感：刷历年实验真题核心题并默过四类模板（求和/清洗/字典统计/多键排序）→ 23:30 熄灯。",
                 [act_local("编程高频模板速查", "py-templates"), act_web("历年实验真题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise")], "must", "23:30 熄灯"),
            task("d10-toc6", "toc", "evening", "选刷", 2.0,
                 "【选刷】TOC COMP481 后半 + 65 页名师精华拓展",
                 "余力拓展：翻阅 COMP481 后半题解与 65 页名师合集。",
                 [act_local("COMP481 官方详解", "toc-comp481"), act_local("全校名师 65 页精华", "toc-65p"), act_zy("郑乾 12-29 Quiz 3 (22题原卷)", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194", "30:54-94:40")], "flex", "选刷拓展", tier="extra"),
            task("d16-py-os", "py", "evening", "选刷", 0.8,
                 "【选刷】Py 易错速查 + OS 保温 (7/7)",
                 "睡前按需速扫 Python 易错与 OS 错题。",
                 [act_local("Py 高频易错清单", "py-obs-cheat"), act_web("OS 错题收官直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷保温", tier="extra"),
        ],
    },
    {
        "date": "2027-01-12",
        "weekday": "周二",
        "phase": "考试周决战",
        "theme": "【双考跨校区】08:00 玉泉 TOC → 紫金港 15:30 Python → 晚启动 OS 5.0 决战",
        "alert": "10:00 考完 TOC 立刻从玉泉出发去紫金港；午餐后强制午休 40m！",
        "tasks": [
            task("d17-toc-pre", "toc", "morning", "07:00-07:45", 0.8,
                 "TOC 考前 45m：封闭性 3/5/4 + 归约五要素",
                 "极速过封闭性 3/5/4 盲测与未清零薄弱归约卡；只看红线：禁一句 Rice、首行写类别、交代非法编码、禁写 if M not halt reject。",
                 [act_web("封闭性 3/5/4 盲测", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"), act_web("考前收藏夹", "https://dou307.github.io/toc-exercises/#/wrong/favorites", "exercise"), act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d17-exam-toc", "toc", "morning", "08:00-10:00", 2.0,
                 "🔥 统考 #4：计算理论（08:00-10:00 · 玉泉 · 2.0 学分）",
                 "正式考试 08:00-10:00（允许中文作答配严谨数学符号；归约先写类别结论，证明写清构造与双向推导）；建议 07:45 到场，10:00 交卷后立刻转场紫金港。",
                 [], "must", "正式考试", buffer="07:45 到场候考 · 10:00 立刻转场"),
            task("d17-transfer", "py", "morning", "10:15-12:30", 2.3,
                 "🚌 玉泉 → 紫金港转场 + 午餐 + 40m 午休",
                 "10:15-11:15 玉泉转场至紫金港；11:15-11:50 午餐补水；11:50-12:30 强制午休 40m。",
                 [], "must", "跨校区转场"),
            task("d17-py-pre", "py", "afternoon", "12:40-15:10", 2.5,
                 "Python 考前 2.5h：错题清零 + 限时模拟热身 + 编程模板",
                 "复刷错题本与 4 类惯性坑，跑 1 组限时实验/理论热身并默写四类模板；核对 12-29 官方《考试须知》与《复习指导》，带齐实体身份证/学生证/校园卡，15:10 进机考考场。",
                 [act_web("Python 错题冲刺", "https://dou307.github.io/py-exercises/#/wrong/local", "exercise"), act_web("实验 50 分钟仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise"), act_local("12-29 官方考试须知 PDF", "py-notice-pdf"), act_local("12-29 官方复习指导 PDF", "py-review-guide"), act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程模板速查", "py-templates")], "must"),
            task("d17-exam-py", "py", "afternoon", "15:30-17:30", 2.0,
                 "🔥 统考 #5：Python（15:30-17:30 · 上机考场 · 3.0 学分）",
                 "正式考试 15:30-17:30，全程勿退 OMS（切实验遇延迟勿关 OMS）：理论 15:30-16:40（70m，提前 1m 开放，选择性填空逐题保存，严禁开记事本/浏览器/AI）；无缝切实验 16:40-17:30（50m，已取消必须 AC 一题旧规，按测试点踩点给分，全卷单条合卷线），每题必点「提交本题作答」且勿踢网线。",
                 [], "must", "正式考试", buffer="15:10 东门到场 · 16:40 理论切实验"),
            task("d17-os-launch", "os", "evening", "19:30-23:15", 3.8,
                 "OS 5.0 决战启动：限时 120m 盲考 24-25 完整真题 + 复盘",
                 "19:30-21:30 限时 120m 模考 24-25 卷（同步清 #/zju/zju-2024-final 37 题）；21:30-23:15（1.75h）深度复盘 Sv39 页表与 COW 缺页。",
                 [act_local("24-25 OS 回忆卷PDF", "os-exam-2425"), act_web("OS 24-25 整卷直刷 (37)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?i=0", "exercise"), act_local("OS 补天计划", "os-plan")], "must"),
            task("d10-py5", "py", "afternoon", "选刷", 2.0,
                 "【选刷】Python 额外 120m 全真限时模拟",
                 "已有四次小测基础，如需额外全真计时压测可选做。",
                 [act_web("理论 70 分仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"), act_web("实验 50 分钟仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise")], "flex", "选刷拓展", tier="extra"),
        ],
    },

    # ===================== PHASE 4: OS 5.0学分专属收官决战 (01-13 ~ 01-15) =====================
    {
        "date": "2027-01-13",
        "weekday": "周三",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 五大高频大题手算 + 浙大 285 题全清 + 伍赛 PPT 扫雷与 A4 初稿",
        "alert": None,
        "tasks": [
            task("d18-os-big5", "os", "morning", "08:00-12:00", 4.0,
                 "OS 五大高频大题手算（每类 ≥ 2 题）",
                 "① CPU→I/O→CPU 甘特图；② 信号量 P/V；③ Sv39 页表/进制/EAT/COW/置换初始缺页；④ 银行家+RAG；⑤ 磁盘四算法+变参 inode+RAID 0-6。",
                 [act_local("2016-2026 历年回忆卷汇编", "os-exams-all"), act_local("OS 补天计划与大题清单", "os-plan")], "must"),
            task("d07-os7", "os", "afternoon", "13:00-15:30", 2.5,
                 "OS 浙大 285 题全清 + 精读 23-24 7 图回忆卷",
                 "清零浙大专区剩余全部题目（确保 6 套 285 题 100% 覆盖）；精做 23-24 7 图卷。",
                 [act_web("伍赛作业直刷 (43)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-ws-hw?i=0", "exercise"), act_web("寿黎但小测直刷 (102)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2025-sld-quiz?i=0", "exercise"), act_web("OS 浙大专区总览", "https://dou307.github.io/os-exercises/#/zju", "exercise"), act_local("23-24 OS 7图回忆卷", "os-exam-2324")], "must"),
            task("d09-os10", "os", "afternoon", "15:40-17:40", 2.0,
                 "OS 历年综合专题 (19 题) + 26-27 复习精选 (28 题)",
                 "清完浙大历年综合 19 题（含 25-26 三大题及 20-23 补齐题）与套卷 #6「26-27 复习精选」薄弱强化 28 题（已含 Ch6 四道同步题 + Ch11 树形目录 590 记录访盘原题，无需另翻 PPT）。",
                 [act_web("OS 历年综合直刷 (19)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-past-constructed?i=0", "exercise"), act_web("26-27 精选直刷 (28)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2026-focus-drill?i=0", "exercise")], "must"),
            task("d18-os-ppt", "os", "evening", "19:00-23:15", 4.3,
                 "OS 扫雷伍赛精简复习 PDF + 12-29 L30 A4 补丁 + 搭 3 张双面 A4 初稿",
                 "逐页过 Ch1-5/Ch6-9 精简复习 PDF 与 6 面 A4 缩排蓝图；结合 12-29 L30 增补 Timestamp-Ordering 4 行公式、Reusable Barrier、三段 EAT 与 3 字节 FAT 陷阱入 A4 初稿。",
                 [act_local("伍赛复习精简 Ch1-5", "os-trim-rev-1-5"), act_local("伍赛复习精简 Ch6-9", "os-trim-rev-6-9"), act_local("OS PPT 索引与A4蓝图", "os-slides-trim-idx"), act_local("12-29 伍赛 L30 精要", "os-1229-l30"), act_local("A4 底板 THiNK Word", "os-a4-think"), act_local("NoughtQ 25-26 A4参考", "os-a4-nq")], "must"),
            task("d06-os6", "os", "evening", "选刷", 2.0,
                 "【选刷】OS Ch12/14/15 补充题与深度复盘",
                 "按需复盘变参 inode 与 I/O 408 拓展题。",
                 [act_local("Obsidian OS Ch14", "os-obs-14"), act_web("OS Ch14 408 (65)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=408", "exercise"), act_web("OS Ch12 408 (75)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=408", "exercise")], "flex", "选刷拓展", tier="extra"),
            task("d08-os8", "os", "evening", "选刷", 1.5,
                 "【选刷】OS 王道薄弱章 38 题额外加练",
                 "按需在第二梯队加练王道薄弱题。",
                 [act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },
    {
        "date": "2027-01-14",
        "weekday": "周四",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 3 张双面 A4 终版打印 + 纸面压测 + 第二套模考与错题清零",
        "alert": "下午必打印 3 张双面 A4（6 面 ≥7.5pt）并用纸质版模考；23:00 熄灯。",
        "tasks": [
            task("d19-os-a4", "os", "morning", "08:00-11:30", 3.5,
                 "OS 3 张双面 A4 终稿排版 + 六面清单核验",
                 "核验 P1 Ch1-4 / P2 调度+信号量(删Monitor/CV) / P3 死锁+主存 / P4 虚存+Sv39/进制 / P5 磁盘四算法+RAID+I/O / P6 变参inode+ext2/VFS+错题墙；导出 PDF（≥7.5pt 三栏）。",
                 [act_local("OS A4 六面蓝图", "os-plan"), act_local("A4 底板目录", "os-a4-dir")], "must"),
            task("d19-os-print", "os", "afternoon", "12:30-13:45", 1.3,
                 "🖨️ 双面打印 3 张 A4 + 10 题 3-5 秒检索压测",
                 "荧光笔标 6 大区块；随机抽 10 个公式/定义做 3-5 秒纸面翻找实测。",
                 [], "must", "必打纸质A4"),
            task("d19-os-mock2", "os", "afternoon", "14:00-17:30", 3.5,
                 "OS 手持纸质 A4 限时 120m 第二套综合模考 + 90m 复盘",
                 "14:00-16:00 限时 120m 模考（20-21/21-22/25-26 大题 + 季江民小测 56 题：小题 ≤45m、3 大题 ≤65m、留 10m 复算）；16:00-17:30 核对错因与慢查点。",
                 [act_local("历年回忆卷汇编", "os-exams-all"), act_web("OS 季江民小测直刷 (56)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2021-jjm-quiz?i=0", "exercise")], "must"),
            task("d18-os-mock", "os", "evening", "19:00-23:00", 4.0,
                 "OS 全站错题清零 + 重点章模拟 + 手写补记 A4 留白 → 23:00 熄灯",
                 "清全站错题与收藏；跑 1-2 套重点章未做新题模拟，把易混英文句手写补入纸质 A4 留白角；装齐证件、笔与 3 张 A4；23:00 睡。",
                 [act_web("OS 错题直刷清零", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 收藏直刷", "https://dou307.github.io/os-exercises/#/queue?mode=favorites&fresh=1", "exercise"), act_web("OS 模考组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise")], "must", "23:00 熄灯"),
            task("d19-os-chill", "os", "evening", "选刷", 1.5,
                 "【选刷】OS 23-24/24-25 错题二刷巩固",
                 "余力按需二刷两套回忆卷错题。",
                 [act_web("OS 24-25 错题直刷", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?filter=wrong&i=0", "exercise"), act_local("24-25 OS 回忆卷", "os-exam-2425"), act_local("23-24 OS 回忆卷", "os-exam-2324")], "flex", "选刷拓展", tier="extra"),
        ],
    },
    {
        "date": "2027-01-15",
        "weekday": "周五",
        "phase": "OS 5.0 专属收官",
        "theme": "【统考 #6 · 收官】操作系统 10:30-12:30",
        "alert": "10:30-12:30 OS 统考（必带 3 张双面打印 A4 + 证件）；01-17 23:59 计网 Project 截止。",
        "tasks": [
            task("d20-os-pre", "os", "morning", "08:00-10:00", 2.0,
                 "OS 考前 2h：纸质 3 张 A4 分区索引 + 五大易错",
                 "默过 6 面分区索引与五大计算易错点；10:00 提前入场。",
                 [act_local("OS 补天计划", "os-plan")], "must"),
            task("d20-exam-os", "os", "morning", "10:30-12:30", 2.0,
                 "🔥 统考 #6：操作系统（10:30-12:30 · 5.0 学分）",
                 "正式考试 10:30-12:30（小题先秒、疑难标记后翻 A4；计算题留 10m 复核算术与进制）；建议 10:15 到场候考，12:40 前离场。",
                 [], "must", "正式考试", buffer="10:15 到场候考 · 12:40 前离场"),
            task("d20-after", "cn", "afternoon", "15:00-15:30", 0.5,
                 "考后提醒：01-17 23:59 计网期末 Project",
                 "韩劲松 12-28 官宣无现场展示，改为提交：实验报告 + 录屏 Presentation 视频 + 源码打包上传学在浙大（老师看视频打分）。",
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

    occupied_by_date: dict[str, list[tuple[int, int]]] = {}

    def _to_min(hhmm: str) -> int | None:
        m = re.match(r"^(\d{1,2}):(\d{2})$", str(hhmm or "").strip())
        if not m:
            return None
        return int(m.group(1)) * 60 + int(m.group(2))

    def _fmt_min(total: int) -> str:
        c = max(0, min(24 * 60, total))
        return f"{c // 60:02d}:{c % 60:02d}"

    def mark_occupied(d_str: str, s_str: str, e_str: str) -> None:
        sm, em = _to_min(s_str), _to_min(e_str)
        if sm is None or em is None:
            return
        occupied_by_date.setdefault(d_str, []).append((sm, 1440 if em <= sm else em))

    def overlaps_occupied(d_str: str, sm: int, em: int) -> bool:
        return any(sm < oe and em > os_ for os_, oe in occupied_by_date.get(d_str, []))

    # 1. Six Official Exams (with 60m + 180m awareness via 60m alarm)
    for subj in SUBJECTS:
        if subj["id"] == "ldsdt":
            continue
        start, end = subj["examTime"].split("-")
        loc = ""
        extra = ""
        if include_private:
            loc = subj["campus"]
            if subj["id"] in PRIVATE_EXAMS:
                pe = PRIVATE_EXAMS[subj["id"]]
                seat = str(pe.get("seat", "")).strip()
                seat_label = f"座{seat}" if seat.isdigit() else seat
                loc = f"{pe['location']}（{seat_label}）" if seat_label else pe["location"]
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
        mark_occupied(subj["examDate"], start, end)

    # 2. Mandatory Classes & Cross-Campus Transfer & Arrival & Print Shop
    add_event(
        "cls-mg-1227",
        "2026-12-27",
        "13:25",
        "15:50",
        "【必到调课】毛概平时分结算 + 期末复习课",
        "赵永帅班调课，要求必到；现场记录本学期主观题最终范围与教务名单原序号。",
        location=PRIVATE_CLASS_LOCATIONS.get("cls-mg-1227", "玉泉校区（见钉钉群）") if include_private else "",
        alarm_min=30,
    )
    mark_occupied("2026-12-27", "13:25", "15:50")
    add_event(
        "cls-ldsdt-lab4-1231",
        "2026-12-31",
        "09:00",
        "12:00",
        "【必到验收】大模型 LDSDT Lab 4 现场验收（上午全占）",
        "12-31 学生节停课但上午需现场完成 LDSDT Lab 4 验收演示，上午已清空其他学习安排。",
        location=(PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-lab4-1231") or PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-0104") or PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-1231", "玉泉校区")) if include_private else "",
        alarm_min=30,
    )
    mark_occupied("2026-12-31", "09:00", "12:00")
    add_event(
        "cls-ldsdt-0104",
        "2027-01-04",
        "10:00",
        "12:25",
        "【必到展示】大模型 LDSDT 期末现场展示与验收（补 12-31 周四课）",
        "12-31 学生节停课，01-04 补周四课（智云 88673 L8）；现场进行期末 PPT 展示与项目验收，务必带齐演示与报告材料。",
        location=(PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-0104") or PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-1231", "玉泉校区")) if include_private else "",
        alarm_min=30,
    )
    mark_occupied("2027-01-04", "10:00", "12:25")
    add_event(
        "transfer-0112",
        "2027-01-12",
        "10:15",
        "12:30",
        "【跨校区转移】玉泉 → 紫金港 + 午餐与 40min 强制午休",
        "10:00 考完计算理论立刻出发前往紫金港，严防迟到；11:50-12:30 闭眼回血迎战 15:30 Python 机考。",
        location="玉泉 → 紫金港" if include_private else "",
        alarm_min=15,
    )
    mark_occupied("2027-01-12", "10:15", "12:30")
    add_event(
        "arrive-py-0112",
        "2027-01-12",
        "15:10",
        "15:25",
        "【入场提醒】Python 机考提前 20m 到达考场入口（15:30 开考）",
        "必带实体身份证/学生证/校园卡（电子卡无效），开考 20 分钟后禁入；理论 15:30-16:40 无缝切实验 16:40-17:30，全程勿退 OMS。",
        location=PRIVATE_EXAMS.get("py", {}).get("location", "") if include_private else "",
        alarm_min=15,
    )
    mark_occupied("2027-01-12", "15:10", "15:25")
    add_event(
        "print-os-a4",
        "2027-01-14",
        "12:30",
        "13:45",
        "【必做】打印 OS 最终 3 张双面 A4 纸 + 纸面检索压测",
        "双面打印 6 面 A4（字号≥7.5pt），荧光笔划 6 区后用纸质版跑第二套模考。",
        location="打印店" if include_private else "",
        alarm_min=15,
    )
    mark_occupied("2027-01-14", "12:30", "13:45")

    # 3. Hard DDL Warnings (advance check reminders)
    ddl_events = [
        ("ddl-py-hw10", "2026-12-27", "22:15", "22:45", "【DDL提前复查】Python PTA 练习 10 (23:00 截止)", "编程 2 题已 AC，最后确认 9 道客观题无遗漏。"),
        ("ddl-cn-lab6", "2026-12-27", "22:45", "23:15", "【DDL提前复查】计网 Lab 6 提交确认 (23:59 截止)", "登录学在浙大确认 Lab 6 已上传。"),
        ("ddl-py-notice", "2026-12-31", "21:30", "21:45", "【已交复核】Python 学在《考试须知》作业 (23:59 截止)", "12-30 学在核验已显示「已交」；考前留存确认截图即可。"),
        ("ddl-bs-perf", "2026-12-31", "22:00", "22:30", "【已交复核】B/S 性能实验提交确认 (23:59 截止)", "12-30 学在核验性能对比与期末大程均显示「已交」；复核附件无误即可。"),
        ("ddl-ldsdt-cn", "2027-01-03", "21:30", "22:15", "【硬DDL提前复查】大模型期末技术报告 & A/B 会话记录6 & 计网 hw6 (23:59 截止)", "确认 C 同学期末报告 PDF 与计网 hw6 在学在显示「已交」，核对 A/B 队友会话记录 6 与明日 01-04 验收演示材料。"),
        ("ddl-toc-hw2", "2027-01-09", "16:45", "17:15", "【DDL提前复查】计算理论 HW2 上传确认 (23:59 截止)", "考完毛概后检查本地 12 页 PDF 并上传学在浙大。"),
        ("ddl-cn-proj", "2027-01-17", "20:00", "21:00", "【DDL提前复查】计网期末 Project 提交确认 (23:59 截止)", "确认报告（1000字+）、视频 demo 与源码包全部上传学在浙大。"),
    ]
    for uid, d, s, e, title, desc in ddl_events:
        add_event(uid, d, s, e, title, desc, alarm_min=15)
        mark_occupied(d, s, e)

    # 4. Daily 3-Block Rhythm Kickoffs (Morning / Afternoon / Evening — non-overlapping!)
    slot_meta = {
        "morning": ("08:00", "08:15", "上午攻坚开干"),
        "afternoon": ("13:00", "13:15", "下午主线开干"),
        "evening": ("19:00", "19:15", "晚间刷题保温开干"),
    }
    for day in DAYS:
        d = day["date"]
        for slot_key, (st, en, label) in slot_meta.items():
            slot_tasks = [t for t in day["tasks"] if t["slot"] == slot_key and t.get("tag") != "正式考试" and t.get("tier", "core") != "extra"]
            if not slot_tasks:
                continue
            start_str, end_str = st, en
            for t in slot_tasks:
                m_span = re.match(r"^(\d{1,2}:\d{2})-(\d{1,2}:\d{2})$", str(t.get("time") or "").strip())
                if m_span:
                    sm0 = _to_min(m_span.group(1))
                    if sm0 is not None:
                        start_str = _fmt_min(sm0)
                        end_str = _fmt_min(sm0 + 15)
                    break
            sm_chk, em_chk = _to_min(start_str), _to_min(end_str)
            if sm_chk is not None and em_chk is not None and overlaps_occupied(d, sm_chk, em_chk):
                continue
            total_h = sum(t["hours"] for t in slot_tasks)
            add_event(
                f"rhythm-{d}-{slot_key}",
                d,
                start_str,
                end_str,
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

    # Normalize all subject video playback timestamps to unambiguous '回放 HH:MM:SS-HH:MM:SS'
    for subj in SUBJECTS:
        for video in subj.get("videos", []):
            video["ts"] = fmt_video_ts(video.get("ts", ""))

    # Compute summary stats
    subject_hours: dict[str, float] = {s["id"]: 0.0 for s in SUBJECTS}
    core_subject_hours: dict[str, float] = {s["id"]: 0.0 for s in SUBJECTS}
    extra_subject_hours: dict[str, float] = {s["id"]: 0.0 for s in SUBJECTS}
    total_tasks = 0
    core_tasks = 0
    extra_tasks = 0
    for day in DAYS:
        for t in day["tasks"]:
            total_tasks += 1
            is_extra = t.get("tier") == "extra"
            if is_extra:
                extra_tasks += 1
            else:
                core_tasks += 1
            if t["subject"] in subject_hours:
                subject_hours[t["subject"]] = round(subject_hours[t["subject"]] + t["hours"], 2)
                if is_extra:
                    extra_subject_hours[t["subject"]] = round(extra_subject_hours[t["subject"]] + t["hours"], 2)
                else:
                    core_subject_hours[t["subject"]] = round(core_subject_hours[t["subject"]] + t["hours"], 2)

    schedule_payload = {
        "schemaVersion": 1,
        "generatedAt": datetime.now(TZ_BJ).strftime("%Y-%m-%d %H:%M"),
        "dateRange": {"start": DAYS[0]["date"], "end": DAYS[-1]["date"], "days": len(DAYS)},
        "strategy": {
            "mode": "12-29 14:00 零基础正课重启 · 12-13h/天 · 按章精学（笔记+精简PPT+双梯队刷题）",
            "rhythm": "按章扎实推进（Obsidian 笔记 + 精简版 PPT + 第一梯队刷题）；各科考前速查清单与概括性全书总复习统一后置到首轮学完后的考前冲刺阶段再集中复盘",
            "ldsdtNote": "12-31 上午 09:00-12:00 LDSDT Lab 4 现场验收（上午全占）；报告 5.0h（01-01 1.5h + 01-02 3.5h，01-03 23:59 截止）+ 01-03 下午 2.0h 期末展示 PPT；01-04 10:00-12:25 补周四课期末现场展示。",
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
            "coreTasks": core_tasks,
            "extraTasks": extra_tasks,
            "subjectHours": subject_hours,
            "coreSubjectHours": core_subject_hours,
            "extraSubjectHours": extra_subject_hours,
            "totalHours": round(sum(subject_hours.values()), 2),
            "coreHours": round(sum(core_subject_hours.values()), 2),
            "extraHours": round(sum(extra_subject_hours.values()), 2),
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
