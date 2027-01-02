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
    order: int | None = None,
    default_completed: bool = False,
) -> dict:
    extra = PUBLIC_TASK_STEPS.get(tid, {})
    item = {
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
    if order is not None:
        item["order"] = order
    if default_completed:
        item["defaultCompleted"] = True
    return item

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
            act_local("CV 功利精简版 PPT 目录 (17份378页·-75%)", "cv-slides-trim-dir"),
            act_local("CV PPT 必看与跳读速查索引", "cv-slides-trim-idx"),
            act_local("因果速通讲义", "cv-causal"),
            act_local("04a Harris 精简版 PPT", "cv-trim-04a"),
            act_local("13_CNN感受野卷积手算 精简版 PPT", "cv-trim-13"),
            act_local("14_全局卷积Softmax与BP 精简版 PPT", "cv-trim-14"),
            act_local("16_Self-Attention 精简版 PPT", "cv-trim-16"),
            act_local("17_TrainingTips 精简版 PPT (21页)", "cv-trim-17"),
            act_local("CV 本届 L16 结课纪要与作业/BP/推导要求 (12-30)", "cv-l16-recap"),
            act_local("CV 88322 L16 12张核心截图 (含BP两原题)", "cv-l16-imgs"),
            act_local("CV 平时作业 FTP 规则与实用参考", "cv-ref"),
            act_local("CV 原版完整课件目录 (19份留档)", "cv-slides-dir"),
            act_local("历年期末回忆卷汇编 (2017-2025)", "cv-exams"),
            act_local("历年真题逐题满分详解 (91题)", "cv-solutions"),
            act_local("24-25 秋冬回忆卷原件 PDF (含图示)", "cv-paper-2425"),
            act_local("25 春夏回忆卷原件 PDF (含图示)", "cv-paper-25ss"),
            act_local("22-23 秋冬回忆卷原件 PDF (含图与求导表)", "cv-paper-2223"),
            act_local("25-26 L14 集中复习 PPT", "cv-review-2526-l14"),
            act_local("25-26 L16 注意力答疑 PPT", "cv-review-2526-l16"),
            act_local("2022 核心背诵笔记 (17页)", "cv-note-2022"),
            act_local("期末核心备考指南", "cv-guide"),
            act_local("CV 考前速查与高频易错清单", "cv-obs-cheat"),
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
            "本学期卷面参考线约 40 分，冲满绩 85+；简答建议写 6-8 行同时控时护两道论述均衡写满（单题隐形上限约 14）；论述两道小题必须按题号分开作答防漏答",
            "考场硬红线：试卷与答题卷左上角均必填「任课老师 + 周一6-8节 + 教务名单原序号（非签到号）」，写对 +1 分、写错 -1 分",
            "12-30 五师互证（赵永帅/陈晓伟/王晓梅/傅夏仙/王立伟）+ 海宁 12-30 早考主观卷实战验证：客观题全书（教材原话，毛邓重点、三代与科发各约 1-2 题），主观题聚焦导论/1/2/3/4/6 章 + 党建（七届二中全会两个务必 + 延安窑洞对与新时代自我革命 / 民主集中制四个服从）/十五五/长征90周年+建军百年；三大法宝禁混入“活的灵魂”或建国后“巩固国防”；第 5/7/8 章免大题",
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
            {"tier": "五师互证14m", "title": "王立伟 87647 L15（12-30 晚班：官方题型分值、六章范围与答题要点）", "ts": "16:01-29:40", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87647&sub_id=2016715"},
            {"tier": "追更", "title": "陶俊怡 87919 L13（01-04 本学期末次复习课）", "ts": "01-04 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214"},
        ],
        "weapons": [
            act_web("校内刷题器 (肖1000毛概前300题)", "https://study.zjueva.net", "exercise"),
            act_local("陈晓伟 12-28 官方范围/全题型样卷 (6页)", "mg-cxw-1228"),
            act_local("赵永帅 12-27 期末范围与题型分值 (1页)", "mg-zys-1227"),
            act_local("高永 12-26 第七章三个代表客观题 (3页)", "mg-gy-ch7"),
            act_local("01 选择题必背 (一~五部分·会议/著作/易混/口诀)", "mg-choice"),
            act_local("02 主观题必背 (分章简答+26辨析+9大论述母题)", "mg-essay"),
            act_local("03 历年真题精校全集 (〇海宁卷+一~六套+七复现统计)", "mg-exams"),
            act_local("04 智云复习课精华整合 (一~六部分·阅卷红线)", "mg-zhiyun"),
            act_local("Fffffx 2026毛概全书大纲 (含导论完整脉络)", "mg-fffffx"),
            act_local("鱼小象 2023版教材完整提纲 (2.6w字检索)", "mg-yxx-outline"),
            act_local("曲终96分 lly复习课4张核心对照表", "mg-lly-maps"),
            act_local("全书高清思维导图 (单页矢量版)", "mg-mindmap-1p"),
            act_local("4页目录框架背诵自检版", "mg-tree-4p"),
            act_local("鱼小象四大重点章手绘导图 (2/3/4/6章)", "mg-yxx-maps"),
            act_local("伏佳佳全章问题整理与自测 PDF", "mg-fjj-quiz"),
            act_local("陈晓伟复习课划重点原句 PDF", "mg-cxw-orig"),
            act_local("陶俊怡复习课重点梳理 PDF", "mg-tjy-orig"),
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
            "12-30 三班课程要点（韩劲松 87579 / 董玮 87398 / 邱劲松 87746，全院 CN 已结课）：三次预警全英文专业术语；HTTP 持久连接一律按单 TCP 作答、PPP 默认不确认直接丢弃、802.11b 速率最低、Socket 区分 TCP 多连接/UDP 单 socket（不考写代码）；五大陷阱（Nyquist/Shannon 取小、Reno 两阶段/超时、Jacobson α×旧SRTT、未满窗不+1、IP 1B/4B/8B + 先签名后加密）",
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
            act_web("CN 练习站总览 (995题·一梯队785必刷+二梯队210拓展)", "https://dou307.github.io/cn-exercises/", "exercise"),
            act_web("【一梯队·浙大339】Ch1(34)", "https://dou307.github.io/cn-exercises/#/practice/1?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch2(44)", "https://dou307.github.io/cn-exercises/#/practice/2?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch3(85)", "https://dou307.github.io/cn-exercises/#/practice/3?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch4(72)", "https://dou307.github.io/cn-exercises/#/practice/4?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch5(51)", "https://dou307.github.io/cn-exercises/#/practice/5?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch6(38)", "https://dou307.github.io/cn-exercises/#/practice/6?pool=zju", "exercise"),
            act_web("【一梯队·浙大】Ch7(15)", "https://dou307.github.io/cn-exercises/#/practice/7?pool=zju", "exercise"),
            act_web("【一梯队·重点408·446题】Ch3(163)", "https://dou307.github.io/cn-exercises/#/practice/3?pool=core", "exercise"),
            act_web("【一梯队·重点408】Ch4(177)", "https://dou307.github.io/cn-exercises/#/practice/4?pool=core", "exercise"),
            act_web("【一梯队·重点408】Ch5(106)", "https://dou307.github.io/cn-exercises/#/practice/5?pool=core", "exercise"),
            act_web("【一梯队·题源】LKJ 核心英文百题 (100)", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj100", "exercise"),
            act_web("【一梯队·题源】韩劲松本班作业 (51)", "https://dou307.github.io/cn-exercises/#/zju-practice/hjs-hw", "exercise"),
            act_web("【一梯队·题源】浙大历年期末真题 (57)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"),
            act_web("【一梯队·题源】智云陷阱与 SDN (17)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-extra", "exercise"),
            act_web("【一梯队·模考】40题浙大英文仿真", "https://dou307.github.io/cn-exercises/#/exam?preset=zju40", "exercise"),
            act_web("【二梯队·拓展210】Ch1(58)/Ch2(50)/Ch6(78)/Ch7补充(24)→Ch6", "https://dou307.github.io/cn-exercises/#/practice/6?pool=core", "exercise"),
            act_web("【二梯队·平行班】许海涛小测(20)/作业(70)/陆魁军(24)→小测", "https://dou307.github.io/cn-exercises/#/zju-practice/xht-quiz", "exercise"),
            act_local("Obsidian Ch1-7 笔记 (Ch1)", "cn-obs-1"),
            act_local("韩劲松 Ch1-Ch8 功利精简版 PPT 目录 (919页·-50%)", "cn-slides-trim-dir"),
            act_local("CN 功利性备考 PPT 必看与跳过导航", "cn-slides-trim-idx"),
            act_local("韩劲松 Ch8 网络安全精简版 PPT (80页)", "cn-trim-8"),
            act_local("许海涛 L16 STP/4-6章补漏PPT", "cn-xht-l16"),
            act_local("小角龙计院复习笔记 (一二的夏季461批注61页PDF)", "cn-xjl-annotated"),
            act_local("韩劲松班 hw6 原题 PDF", "cn-hw6-pdf"),
            act_local("25-26 计院回忆卷精析", "cn-exam-2526"),
            act_local("24-25 计院回忆卷", "cn-exam-2425"),
            act_local("LKJ100 162处批注PDF", "cn-lkj100"),
            act_local("核心考点与易混点精编", "cn-core"),
            act_local("助教术语表 (104缩写+145全英术语)", "cn-ta-terms"),
            act_local("高频中英术语与端口速查", "cn-terms"),
            act_local("12-28 四班考情实录 (70选+30大题)", "cn-1228-recap"),
            act_local("智云全10师考情与不考红线", "cn-zhiyun"),
            act_local("12-29 命题人高艺 L16 总复习与 SDN 实录", "cn-1229-gy"),
            act_local("12-30 韩劲松及周三三班 L16 课程实录", "cn-1230-recap"),
            act_local("高艺命题人官方总复习 PPT (143页 PDF)", "cn-gy-143p"),
            act_local("一二的夏季考前14页突击", "cn-sprint-14p"),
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
            "【12-29 课程说明】顾实与郑乾双师官宣：英文试卷正式允许使用中文作答（建议中文推理配严谨数学符号）；今年 6 道大题（去年 7 道），大概率不出多选题；杨莹春再确认不考 P/NP complexity",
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
            act_web("TOC 练习站总览 (一梯队196必刷+二梯队全库/模考)", "https://dou307.github.io/toc-exercises/#/home", "exercise"),
            act_web("【一梯队·核心114】Ch1(6)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch1", "exercise"),
            act_web("【一梯队·核心】Ch2(36)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch2", "exercise"),
            act_web("【一梯队·核心】Ch3(33)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch3", "exercise"),
            act_web("【一梯队·核心】Ch4(14)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch4", "exercise"),
            act_web("【一梯队·核心】Ch5(25)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch5", "exercise"),
            act_web("【一梯队·分类40】语言五档速判 (40)", "https://dou307.github.io/toc-exercises/#/classify/languages", "exercise"),
            act_web("【一梯队·自测卡18】原书定理证明 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=theorem", "exercise"),
            act_web("【一梯队·自测卡】UTM/NTM 机制 (2)", "https://dou307.github.io/toc-exercises/#/cards?kind=mechanism", "exercise"),
            act_web("【一梯队·自测卡】Ch5 归约 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=reduction", "exercise"),
            act_web("【二梯队·拓展】全库含17-20早年卷 (138)", "https://dou307.github.io/toc-exercises/#/bank/all", "exercise"),
            act_web("【二梯队·冲刺】封闭性 3/5/4 矩阵 (12×4)", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"),
            act_web("【二梯队·模考】20题 30m 分层限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"),
            act_web("TOC 错题与薄弱卡", "https://dou307.github.io/toc-exercises/#/wrong", "exercise"),
            act_local("Obsidian TOC 笔记 (Ch1)", "toc-obs-1"),
            act_local("顾实 Ch1-Ch5 功利精简课件目录 (267页·-28%)", "toc-slides-trim-dir"),
            act_local("顾实 Ch1-5 精简版课件 (Ch1 31p)", "toc-trim-ch1"),
            act_local("顾实 Ch2 精简版课件 (62页)", "toc-trim-ch2"),
            act_local("顾实 Ch3 精简版课件 (70页)", "toc-trim-ch3"),
            act_local("顾实 Ch4 精简版课件 (68页)", "toc-trim-ch4"),
            act_local("顾实 Ch5 精简版课件 (36页)", "toc-trim-ch5"),
            act_local("25秋冬朋辈辅学讲义·图灵机 (Ch4)", "toc-peer-tm"),
            act_local("25秋冬朋辈辅学讲义·可判定性与归约 (Ch5)", "toc-peer-red"),
            act_local("专题·归约与Rice定理专项整理 (隐几暮江清)", "toc-rice-guide"),
            act_local("英文原版教材 (可检索)", "toc-textbook"),
            act_local("正则语言判断与证明题集", "toc-regular"),
            act_local("26-27 郑乾 Quiz1-2 40题", "toc-zq-40"),
            act_local("26-27 顾实班 Quiz 1 (10题含答案)", "toc-gs-q1"),
            act_local("26-27 顾实 Quiz 2 (Ch3-5 10题含证明)", "toc-gs-q2"),
            act_local("26-27 郑乾 Quiz 3 原卷PDF (22题·入站21题)", "toc-zq-q3"),
            act_local("25-26 TOC 期末 A 卷官方原卷", "toc-exam-2526a"),
            act_local("24-25 期末回忆卷及答案 (nofound404)", "toc-exam-2425"),
            act_local("23-24 期末回忆卷及答案 (nofound404)", "toc-exam-2324"),
            act_local("17-27 考点分类英文详解 (60页)", "toc-classified-60p"),
            act_local("21-26 历年回忆卷与勘误", "toc-exams"),
            act_local("23-24 朋辈真题精讲 PDF", "toc-peer-2324"),
            act_local("COMP481 归约官方详解", "toc-comp481"),
            act_local("12-29 结课三班追更全汇总 (Q3+Q2+25-26官解)", "toc-1229-recap"),
            act_local("顾实课件必看页与定理证明速查索引", "toc-slides-trim-idx"),
            act_local("全校名师复习精华 65页 PDF", "toc-65p"),
            act_local("智云全校精华与回放指南", "toc-zhiyun"),
            act_local("期末考点与题型速查手册", "toc-handbook"),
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
            "12-29/12-30 沈睿与沈钦仙课程说明：已取消早年「实验必须完整 AC 一题」硬限制（改按测试点踩点给分，全卷仅设一条约 50-55 分合卷及格线）；排序算法/全排列/DP/if __name__=='__main__' 均不考，OOP 仅阅读级（8.1-8.2）；理论除 2.7/6.7.2/7.3/7.4/8.3-8.5，实验除 2.7/6.7.2；01-04 08:00 补周四机房自由答疑（无新课）",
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
            act_web("Python 练习站总览 (500题·一梯队错题/真题/模考 + 二梯队按章)", "https://dou307.github.io/py-exercises/", "exercise"),
            act_web("【一梯队·错题】本人 PTA 历史错题 (18)", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"),
            act_web("【一梯队·真题】沈睿阶段测四·理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"),
            act_web("【一梯队·真题】沈睿阶段测四·实验 (5)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"),
            act_web("【一梯队·真题】23-24 理论期末卷 (20)", "https://dou307.github.io/py-exercises/#/source/cc98_2324_final", "exercise"),
            act_web("【一梯队·真题】25-26 平行班理论 (17)", "https://dou307.github.io/py-exercises/#/source/cc98_2526_parallel", "exercise"),
            act_web("【一梯队·真题】2019 模拟(22)", "https://dou307.github.io/py-exercises/#/source/cc98_2019_mock", "exercise"),
            act_web("【一梯队·真题】24-25 H班精选(8)", "https://dou307.github.io/py-exercises/#/source/cc98_2425_h_selected", "exercise"),
            act_web("【一梯队·真题】历年实验真题 (9)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise"),
            act_web("【一梯队·真题】实验改编题 (3)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_adapted", "exercise"),
            act_web("【一梯队·模考】70分钟理论全真仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"),
            act_web("【一梯队·模考】50分钟3题实验全真仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise"),
            act_web("【二梯队·按章500】Ch4串/表/元组(119)", "https://dou307.github.io/py-exercises/#/chapter/4", "exercise"),
            act_web("【二梯队·按章】Ch5字典集合(78)", "https://dou307.github.io/py-exercises/#/chapter/5", "exercise"),
            act_web("【二梯队·按章】Ch6函数递归(54)", "https://dou307.github.io/py-exercises/#/chapter/6", "exercise"),
            act_web("【二梯队·按章】Ch7文件异常(17)", "https://dou307.github.io/py-exercises/#/chapter/7", "exercise"),
            act_web("【二梯队·按章】Ch8面向对象(14)", "https://dou307.github.io/py-exercises/#/chapter/8", "exercise"),
            act_web("【二梯队·教材】浙大版教材题库 (95)", "https://dou307.github.io/py-exercises/#/source/book", "exercise"),
            act_local("Obsidian Python 9章笔记总目录 (Ch1-8)", "py-obs-index"),
            act_local("Python 精简冲刺版课件目录 (164页·-66%)", "py-slides-trim-dir"),
            act_local("Python 课件必看与跳过速查索引", "py-slides-trim-idx"),
            act_local("26-27 官方《考试须知》完整 PDF (12-29)", "py-notice-pdf"),
            act_local("26-27 官方 Python 复习指导 PDF (12-29)", "py-review-guide"),
            act_local("沈睿 L16 课堂删节表实拍 (12-29)", "py-sr-l16-scope"),
            act_local("沈睿历年阶段测四全汇总", "py-s4"),
            act_local("19-26 历年实验与编程真题回忆汇编", "py-exp-past-md"),
            act_local("19-26 历年理论真题与题库精华", "py-theory-past-md"),
            act_local("mbq 29页理论笔记 PDF", "py-mbq-29p"),
            act_local("考情考纲全解", "py-guide"),
            act_local("智云多师字幕考情索引", "py-zhiyun-idx"),
            act_local("期末30分编程高频模板速查", "py-templates"),
            act_local("考前速查与高频易错清单", "py-obs-cheat"),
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
            "【12-29 伍赛 L30 课程重点】复习课专讲 Timestamp-Ordering（R-TS/W-TS 读写时间戳回滚判定）例题，A4 面 3 须增补 4 行回滚公式防突袭（Monitor/CV 仍不考）",
            "L30 点名必考与 A4 补丁：CPU 甘特图+WT/TAT/RT、多线程 join+exec、N 线程 Reusable Barrier、三段复合 EAT (401.2μs) 与干净/脏页反推、冷启动缺页、MBR vs VBR、128GB/8KB 最小 FAT 3 字节陷阱 (48MB)",
            "优先做浙大高频题和伍赛随堂题，按错因选做王道同类题。",
            "01-14 12:30 双面打印 3 张 A4（≥7.5pt 三栏）并做 3-5 秒纸面检索压测",
        ],
        "exerciseUrl": "https://dou307.github.io/os-exercises/",
        "videos": [
            {"tier": "12-29本班P0", "title": "伍赛 86634 L30（12-29 期末复习课：Ch13 I/O + 21 组高仿真样题含 Timestamp-Ordering）", "ts": "03:21-18:54 / 19:31-69:01 / 69:03-98:21", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2015940"},
            {"tier": "12-29印证P1", "title": "季江民 87105 L31（全英文禁问词义 + 同步信号量填空印证）", "ts": "31:53-32:42 / 61:56-63:41", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87105&sub_id=2037970"},
            {"tier": "追更", "title": "伍赛 86634 L31（01-04 14:15 补周四课 · 最后总复习课）", "ts": "01-04 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2017754"},
        ],
        "weapons": [
            act_web("OS 练习站总览 (1048全英题·一梯队731必刷+二梯队317拓展)", "https://dou307.github.io/os-exercises/", "exercise"),
            act_web("【一梯队·浙大288】浙大6套卷专区总览", "https://dou307.github.io/os-exercises/#/zju", "exercise"),
            act_web("【一梯队·浙大】24-25 期末整卷 (38)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?i=0", "exercise"),
            act_web("【一梯队·浙大】26-27 复习精选 (28)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2026-focus-drill?i=0", "exercise"),
            act_web("【一梯队·浙大】伍赛作业 (43)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-ws-hw?i=0", "exercise"),
            act_web("【一梯队·浙大】寿黎但小测 (103)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2025-sld-quiz?i=0", "exercise"),
            act_web("【一梯队·浙大】季江民小测 (57)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2021-jjm-quiz?i=0", "exercise"),
            act_web("【一梯队·浙大】历年综合 (19)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-past-constructed?i=0", "exercise"),
            act_web("【一梯队·重点408·443题】Ch5调度(57)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=5&bank=408", "exercise"),
            act_web("【一梯队·重点408】Ch6同步(58)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=6&bank=408", "exercise"),
            act_web("【一梯队·重点408】Ch9主存(99)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=9&bank=408", "exercise"),
            act_web("【一梯队·重点408】Ch10虚存(67)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=10&bank=408", "exercise"),
            act_web("【二梯队·拓展317】Ch1/2/11-14 408→Ch12 I/O(75)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=408", "exercise"),
            act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"),
            act_web("模考与随机组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise"),
            act_local("Obsidian OS 16章笔记 (Ch1)", "os-obs-1"),
            act_local("Obsidian OS Ch2.1 内核构建专题", "os-obs-2-1"),
            act_local("OS 功利精简版 PDF 目录 (15份574页·-61%)", "os-slides-trim-dir"),
            act_local("24-25 OS 回忆卷带答案 PDF", "os-exam-2425"),
            act_local("23-24 OS 回忆卷 7图 PDF", "os-exam-2324"),
            act_local("2016-2026 历年回忆卷汇编", "os-exams-all"),
            act_local("伍赛复习精简 PDF (Ch1-5)", "os-trim-rev-1-5"),
            act_local("伍赛复习精简 PDF (Ch6-9)", "os-trim-rev-6-9"),
            act_local("12-29 伍赛 L30 复习课逐题精要与 A4 补丁", "os-1229-l30"),
            act_local("OS PPT 必看索引与 6 面 A4 缩排蓝图", "os-slides-trim-idx"),
            act_local("OS 补天计划与A4六面蓝图", "os-plan"),
            act_local("25-26 DrabaChen OS Cheatsheet PDF", "os-a4-draba"),
            act_local("23-24 天谶 LaTeX Cheatsheet (8页阅读版)", "os-a4-latex"),
            act_local("3张A4底板目录 (THiNK/NoughtQ/DrabaChen)", "os-a4-dir"),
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
            "12-31 09:00-12:00 参加 LDSDT Lab 4 现场验收",
            "01-01 已完成期末报告 PDF 学在提交；01-03 23:59 前核对 A/B 队友提交《会话记录 6》，下午预留 2.0h 专门制作期末展示 PPT",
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
    {"id": "ms-ldsdt-lab4-1231", "date": "2026-12-31", "time": "09:00-12:00", "subject": "ldsdt", "type": "class", "title": "LDSDT Lab 4 现场验收", "detail": "携带电脑和演示脚本，现场运行测试用例并确认验收结果。"},
    {"id": "ms-bs-1231", "date": "2026-12-31", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "B/S 性能实验截止（学在已交）", "detail": "12-30 学在核验性能对比与期末大程均显示「已交」；考前复核留证即可"},
    {"id": "ms-py-notice-1231", "date": "2026-12-31", "time": "23:59", "subject": "py", "type": "ddl", "title": "Python 学在《考试须知》截止（学在已交）", "detail": "12-30 学在核验已显示「已交」；留存确认截图即可"},
    {"id": "ms-nlp-check", "date": "2027-01-02", "time": "20:00", "subject": "ldsdt", "type": "ddl", "title": "NLP 课程大作业（36分）交付渠道与回执核验", "detail": "学在 NLP 为 0 作业，本地含报告/PPT录屏/代码要求，务必与队友确认最终提交渠道与回执"},
    {"id": "ms-ldsdt-ddl", "date": "2027-01-03", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "LDSDT 期末报告 PDF & 会话记录 6 截止", "detail": "期末报告 PDF 已于 01-01 提交学在；22:20 同步核对 A/B 队友提交《会话记录 6》与明日展示 PPT/演示包"},
    {"id": "ms-cn-hw6", "date": "2027-01-03", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网 hw6 截止", "detail": "22:20 核验 hw6（含 Q6 8.704 kbps）已上传"},
    {"id": "ms-ldsdt-1231", "date": "2027-01-04", "time": "10:00-12:25", "subject": "ldsdt", "type": "class", "title": "LDSDT 期末现场展示与验收（补 12-31 周四课）", "detail": "09:40 到场调试，带齐 PPT、报告和演示环境。"},
    {"id": "ms-rev-0104", "date": "2027-01-04", "time": "16:00", "subject": "os", "type": "update", "title": "补周四课全科追更（OS 四班 / 毛概七班 / Python 答疑）", "detail": "Python 08:00 答疑 / LDSDT 10:00 期末现场展示 / OS 四班 14:15 末课 / 毛概 7 班末课"},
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
    {
        "date": "2026-12-27",
        "weekday": "周日",
        "phase": "起步归档",
        "theme": "CN Ch1、毛概调课与作业核验",
        "alert": "",
        "tasks": [
            task("d01-cn1", "cn", "morning", "08:00-10:30", 2.5,
                 "CN Ch1 概述与前 60 题",
                 "精读智云考情汇总和 Ch1 笔记，完成前 60 题并整理易混术语。",
                 [act_local("智云考情汇总", "cn-zhiyun"), act_local("Obsidian CN Ch1", "cn-obs-1"), act_local("本班 Ch1 PPT", "cn-ppt-1"), act_web("CN Ch1 浙大直刷", "https://dou307.github.io/cn-exercises/#/practice/1?pool=zju", "exercise")], "must", default_completed=True),
            task("d01-mg-cls", "mg", "afternoon", "13:15-16:00", 2.8,
                 "【必到】毛概赵永帅班调课（含签到与留档）",
                 "确认主观题范围、教务名单原序号和平时分结算。",
                 [act_zy("本班智云留档", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "12-27 调课回放"), act_local("毛概智云考情", "mg-zhiyun")], "must", "刚需到课", default_completed=True),
            task("d01-ddl", "cn", "evening", "22:45-23:15", 0.5,
                 "DDL 核验：Python 练习 10 & 计网 Lab 6",
                 "核验 Python PTA 练习 10 和计网 Lab 6 的提交回执。",
                 [act_web("Python 练习10", "https://dou307.github.io/py-exercises/#/source/s16", "exercise")], "ddl", "DDL 核验", default_completed=True),
        ],
    },
    {
        "date": "2026-12-28",
        "weekday": "周一",
        "phase": "事务归档",
        "theme": "事务处理",
        "alert": "",
        "tasks": [],
    },
    {
        "date": "2026-12-29",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "CV 图像处理与边缘检测、毛概范围核对",
        "alert": "核对 CV 课件索引和毛概主观题范围。",
        "tasks": [
            task("d01-cv1", "cv", "evening", "18:15-20:45", 2.5,
                 "CV 主线一 · 图像处理与边缘检测",
                 "读 Ch1–3 笔记，对照 PPT 02、03 与讲义画出卷积、Canny 和 Hough 图解。",
                 [act_local("Obsidian CV 总目录", "cv-obs-index"), act_local("Obsidian CV Ch1", "cv-obs-1"), act_local("Obsidian CV Ch2", "cv-obs-2"), act_local("Obsidian CV Ch3", "cv-obs-3"), act_local("PPT 02 精简版", "cv-trim-02"), act_local("PPT 03 精简版", "cv-trim-03"), act_local("速通讲义", "cv-causal")], "must"),
            task("d02-sync", "cv", "evening", "23:05-23:50", 0.8,
                 "CV PPT 跳读索引与毛概范围核对",
                 "用 20 分钟核对 CV PPT 索引，再用 25 分钟对照毛概样卷和范围单。",
                 [act_local("CV PPT 跳读索引", "cv-slides-trim-idx"), act_local("陈晓伟 12-28 全题型样卷 (6页)", "mg-cxw-1228"), act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227")], "core", "范围定锚"),
            task("d01-cn1-extra", "cn", "evening", "选刷", 1.0,
                 "【选刷·408】CN Ch1 概述剩余 32 题补漏",
                 "从剩余 32 题中选做时延、吞吐量和分层题。",
                 [act_web("CN Ch1 408 直刷", "https://dou307.github.io/cn-exercises/#/practice/1?pool=core", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },
    {
        "date": "2026-12-30",
        "weekday": "周三",
        "phase": "黄金夯实期",
        "theme": "OS 进程与线程",
        "alert": "手推 fork 计数，区分内核级与用户级线程。",
        "tasks": [
            task("d02-os2", "os", "evening", "18:50-21:50", 3.0,
                 "OS 重点章 Ch3 进程 + Ch4 线程：笔记 + 精简课件 + 浙大 43 题 + 408 核心",
                 "精读 Obsidian OS Ch3-4（进程五态、fork 树与多线程 join+exec 翻伍赛 Ch3-4 精简 PDF）；完成浙大 Ch3–4 高频题（29+14）并完成 408 进程/线程核心题。",
                 [act_local("Obsidian OS Ch3", "os-obs-3"), act_local("Obsidian OS Ch4", "os-obs-4"), act_local("伍赛 Ch3 精简 PDF", "os-trim-3"), act_local("伍赛 Ch4 精简 PDF", "os-trim-4"), act_web("OS Ch3 浙大 (29)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=3&bank=zju", "exercise"), act_web("OS Ch3 408 (64)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=3&bank=408", "exercise"), act_web("OS Ch4 浙大 (14)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=4&bank=zju", "exercise"), act_web("OS Ch4 408 (24)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=4&bank=408", "exercise")], "must"),
        ],
    },
    {
        "date": "2026-12-31",
        "weekday": "周四",
        "phase": "黄金夯实期",
        "theme": "LDSDT Lab 4 验收与报告图表、课程提交核验",
        "alert": "08:45 到场调试，晚间核验 B/S、Python 与其他课程的提交回执。",
        "tasks": [
            task("d05-ldsdt-lab4", "ldsdt", "morning", "09:00-12:00", 3.0,
                 "【必到】LDSDT Lab 4 现场验收",
                 "现场演示运行结果，回答验收问题并保存记录。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "现场验收", buffer="08:45 提前到场调试"),
            task("d06-ldsdt1", "ldsdt", "afternoon", "16:45-18:10", 1.4,
                 "LDSDT 报告骨架与核心图表",
                 "按报告要求整理方法、实验设置和结果，标明各图的数据来源。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "core", "期末报告", default_completed=True),
            task("d05-bs-ddl", "ldsdt", "evening", "22:25-22:55", 0.5,
                 "B/S 性能实验与 Python《考试须知》回执复核",
                 "复查学在浙大提交状态与附件，留存截图。",
                 [act_local("打开 BS perf-lab 目录", "bs-perf-dir"), act_local("12-29 Python 考试须知 PDF", "py-notice-pdf")], "ddl", "已交复核"),
            task("d05-course-audit", "ldsdt", "evening", "22:55-23:30", 0.6,
                 "非统考交付与补课核验：LDSDT 展示分工 + NLP 大作业 + CV FTP 回执",
                 "确认 LDSDT 分工、NLP 提交渠道、CV 回执与 01-05 补课出勤。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir"), act_local("CV 平时作业与 FTP 规则", "cv-ref")], "core", "防漏核验"),
        ],
    },
    {
        "date": "2027-01-01",
        "weekday": "周五",
        "phase": "黄金夯实期",
        "theme": "CN 物理层、TOC Ch1、Python 诊断、LDSDT 报告交稿与 CV 特征（已归档）",
        "alert": "本日前 5 项核心任务已实绩完成并归档；毛概与 TOC Ch2 已顺移至 01-02 起按两阶段推进。",
        "tasks": [
            task("d01-cn2", "cn", "morning", "07:15-10:15", 3.0,
                 "CN Ch2 物理层：笔记 + 精简 PPT + 浙大 44 题",
                 "读 Ch2 笔记，查精简 PPT 波形图，完成一梯队浙大 Ch2 44 题并复核单位。",
                 [act_local("Obsidian CN Ch2", "cn-obs-2"), act_local("韩劲松 Ch2 精简 PPT", "cn-trim-2"), act_local("CN PPT 必看导航", "cn-slides-trim-idx"), act_web("【一梯队·浙大】CN Ch2 (44)", "https://dou307.github.io/cn-exercises/#/practice/2?pool=zju", "exercise")], "must", default_completed=True),
            task("d05-toc0", "toc", "morning", "10:20-11:40", 1.3,
                 "TOC Ch1 · 集合、关系与可数性",
                 "配合精简课件练习集合运算和康托尔对角线证明，完成一梯队 Ch1 6 题。",
                 [act_local("Obsidian TOC Ch1", "toc-obs-1"), act_local("顾实 Ch1 精简课件 (31页)", "toc-trim-ch1"), act_web("【一梯队·核心】TOC Ch1 (6)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch1", "exercise"), act_local("26-27 郑乾 Quiz1-2", "toc-zq-40")], "core", default_completed=True),
            task("d02-py1", "py", "morning", "11:45-12:25", 0.7,
                 "Python 错题诊断 · PTA 与阶段测四",
                 "按官方删节表筛选一梯队本人 PTA 历史错题 (18) 与阶段测四新错题。",
                 [act_web("【一梯队·错题】PTA 历史错题 (18)", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_local("12-29 沈睿删节表实拍", "py-sr-l16-scope"), act_local("12-29 官方复习指导 PDF", "py-review-guide"), act_local("Python 精简课件索引 (164页)", "py-slides-trim-idx"), act_local("Obsidian Python 总目录", "py-obs-index"), act_web("【一梯队·真题】阶段测四理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise")], "core", default_completed=True),
            task("d07-ldsdt2", "ldsdt", "afternoon", "14:00-17:20", 3.3,
                 "LDSDT 报告定稿与 PDF 学在提交（已交归档）",
                 "核对正文、图表与引用，导出 PDF 并完成学在浙大提交。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "core", "期末报告·已交", default_completed=True),
            task("d02-cv2", "cv", "evening", "19:10-23:10", 4.0,
                 "CV 主线一：Harris + SIFT + RANSAC + 金字塔（笔记+精简 PPT）",
                 "读 Obsidian CV Ch4-5、讲义 4-6 站与 04a/04b/10 精简版 PPT；默写 Harris M 推导与 RANSAC 概率公式；刷主线一真题对 05 详解。",
                 [act_local("Obsidian CV Ch4 Harris/SIFT", "cv-obs-4"), act_local("Obsidian CV Ch5 拼接/RANSAC", "cv-obs-5"), act_local("PPT 04a Harris 精简版", "cv-trim-04a"), act_local("PPT 04b SIFT 精简版", "cv-trim-04b"), act_local("PPT 10 拼接 精简版", "cv-trim-10"), act_zy("L04 Harris单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=1997451", "67:25-96:00"), act_local("真题满分详解", "cv-solutions")], "must", default_completed=True),
            task("d03-cn2-408", "cn", "evening", "选刷", 1.5,
                 "【二梯队·拓展408】CN Ch2 物理层 408 常规 50 题",
                 "二梯队非重点章 408 拓展池，按 Nyquist/Shannon/CDMA 薄弱点抽刷。",
                 [act_web("【二梯队·408】CN Ch2 (50)", "https://dou307.github.io/cn-exercises/#/practice/2?pool=core", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },
    {
        "date": "2027-01-02",
        "weekday": "周六",
        "phase": "多科均衡打底",
        "theme": "OS 基础、毛概选择时间线、CN 链路层笔记、TOC 自动机上、CV 成像几何",
        "goal": "从 10:35 OS Ch1-2 切入，一阶段五科同步推进并完成毛概选择一~四节打底。",
        "focus": "双模式与系统调用、会议著作时间轴、STP/滑动窗口、子集构造、张正友标定与结构光",
        "alert": "10:35 从 OS Ch1-2 启动，22:00 核对 NLP 提交渠道与回执。午休 12:35–13:20，晚餐 18:30–19:15。",
        "tasks": [
            task("d01-os1", "os", "morning", "10:35-12:35", 2.0,
                 "OS Ch1–2(+2.1) 精简笔记 + 精简课件 + 浙大 31 题",
                 "精读 Ch1/Ch2/Ch2.1 笔记与伍赛精简 PDF，完成一梯队浙大 Ch1(14)+Ch2(13)+Ch2.1(4) 共 31 题。",
                 [act_local("Obsidian OS Ch1", "os-obs-1"), act_local("Obsidian OS Ch2", "os-obs-2"), act_local("Obsidian OS Ch2.1 内核构建", "os-obs-2-1"), act_local("伍赛 Ch1 精简 PDF", "os-trim-1"), act_local("伍赛 Ch2 精简 PDF", "os-trim-2"), act_web("【一梯队·浙大】OS Ch1 (14)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=1&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch2 (13)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch2.1 (4)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2.1&bank=zju", "exercise")], "must"),
            task("d01-mg1", "mg", "afternoon", "13:20-14:50", 1.5,
                 "毛概选择（一）· 1 页范围 + 1921–1949 会议/毛著作 + 第 1–2 章易混",
                 "听赵永帅 8m 指导，对照 Fffffx 全书大纲扫导论，再精背《01 选择题必背》新增必读、一§1、二§1–3 与四§1–2。",
                 [act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227"), act_zy("赵永帅本班8m指导", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "74:09-82:17"), act_local("01 选择题必背", "mg-choice"), act_local("Fffffx 全书大纲 (含导论)", "mg-fffffx"), act_local("lly 4张核心对照表 (图01著作)", "mg-lly-maps")], "core"),
            task("d02-cn3", "cn", "afternoon", "14:55-16:55", 2.0,
                 "CN Ch3 链路层（上）· 笔记、精简 PPT 与 STP/自适应树",
                 "精读 Ch3 笔记并翻韩劲松 Ch3/Ch4 精简 PPT，手算 CRC/海明、双向捎带效率与 STP 三步选举。",
                 [act_local("Obsidian CN Ch3", "cn-obs-3"), act_local("韩劲松 Ch3 精简 PPT", "cn-trim-3"), act_local("韩劲松 Ch4 精简 PPT", "cn-trim-4"), act_local("许海涛 L16 STP补漏", "cn-xht-l16")], "must"),
            task("d05-toc2", "toc", "afternoon", "17:00-18:30", 1.5,
                 "TOC Ch2 自动机（上）· DFA/NFA、ε 闭包与子集构造",
                 "精读 Ch2 笔记与顾实精简课件前半，手推 NFA→DFA 子集构造、补全死状态并做 Ch2 前 18 道核心真题。",
                 [act_local("Obsidian TOC Ch2", "toc-obs-2"), act_local("顾实 Ch2 精简课件 (62页)", "toc-trim-ch2"), act_web("【一梯队·核心】TOC Ch2 (36)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch2", "exercise"), act_local("26-27 顾实 Quiz1 (10题)", "toc-gs-q1")], "must"),
            task("d03-cv3", "cv", "evening", "19:15-21:55", 2.7,
                 "CV 主线二 · 成像几何、张正友标定与双目/结构光/ICP",
                 "精读 Ch7–8 笔记与 06/07 精简 PPT，闭卷画 4 张标准图、写 s.t. K>1 约束并刷主线二真题对 05 详解。",
                 [act_local("Obsidian CV Ch7 成像/标定", "cv-obs-7"), act_local("Obsidian CV Ch8 双目/结构光", "cv-obs-8"), act_local("PPT 06 标定 精简版", "cv-trim-06"), act_local("PPT 07 双目/结构光 精简版", "cv-trim-07"), act_local("速通讲义", "cv-causal"), act_zy("A4 张正友单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1810822", "75:00-96:00"), act_zy("A6 结构光单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1813959", "15:00-45:00"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d07-nlp-check", "ldsdt", "evening", "22:00-22:15", 0.3,
                 "核验 NLP 36 分大作业提交渠道与组内回执",
                 "核对报告、PPT 录屏和代码的提交入口与负责人并留证。",
                 [], "ddl", "DDL 核验"),
            task("d04-mg2", "mg", "evening", "22:20-23:20", 1.0,
                 "毛概选择（二）· 1952–2012 会议、第 3–4 章易混与笔误勘误",
                 "精背《01 选择题必背》一§2–5（含三大历史决议）、二§4 建国后著作、四§3–4（三改与十大关系）及三·笔误勘误。",
                 [act_local("01 选择题必背", "mg-choice"), act_local("lly 4张核心对照表 (图02十大关系)", "mg-lly-maps"), act_local("毛概复习总览", "mg-overview")], "core"),
            task("d03-os1-408", "os", "evening", "选刷", 2.0,
                 "【二梯队·拓展408】OS Ch1–2 概述与结构 408 常规 91 题",
                 "二梯队非重点章 408 拓展池（Ch1 56 + Ch2 35），按错题薄弱点抽刷。",
                 [act_web("【二梯队·408】OS Ch1 (56)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=1&bank=408", "exercise"), act_web("【二梯队·408】OS Ch2 (35)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=2&bank=408", "exercise")], "flex", "408 选刷", tier="extra"),
        ],
    },
    {
        "date": "2027-01-03",
        "weekday": "周日",
        "phase": "多科均衡打底",
        "theme": "毛概早晚双切片、OS 调度与死锁、CN Ch3 全刷、TOC Ch2 下、CV 光流识别、LDSDT PPT",
        "goal": "拆分消化 OS 调度/死锁与 CN Ch3 浙大+408，完成 TOC Ch2、肖 1000 前半及展示演练。",
        "focus": "甘特图与银行家、Ch3 链路窗口与退避、非正则泵引理、迭代 LK 与 PCA、展示演练与 hw6",
        "alert": "22:20 终检 LDSDT 报告/会话记录 6、CN hw6 与明日展示 PPT。午休 12:55–13:40，晚餐 18:25–19:10。",
        "tasks": [
            task("d04-mg2b", "mg", "morning", "06:50-07:50", 1.0,
                 "毛概选择（三）· 第 5–8 章易混、口诀与高永第 7 章 + 肖 1000（1–150 题）",
                 "精背《01 选择题必背》四§5–7、五·秒杀口诀与 10 大踩坑点，读高永第 7 章精选，刷肖 1000 毛概 1–150 题。",
                 [act_local("01 选择题必背", "mg-choice"), act_local("高永第七章客观题精选", "mg-gy-ch7"), act_local("lly 4张核心对照表 (图03-04)", "mg-lly-maps"), act_local("陈晓伟划重点原句 PDF", "mg-cxw-orig"), act_web("校内思政刷题器 (肖1000)", "https://study.zjueva.net", "exercise")], "core"),
            task("d03-os3", "os", "morning", "07:55-09:45", 1.8,
                 "OS Ch5 CPU 调度 + Ch8 死锁 · 笔记、精简课件与浙大 48 题",
                 "精读 Ch5/Ch8 笔记与伍赛精简 PDF，手画带 I/O 甘特图与银行家安全序列，完成一梯队浙大 Ch5(35)+Ch8(13)。",
                 [act_local("Obsidian OS Ch5", "os-obs-5"), act_local("Obsidian OS Ch8", "os-obs-8"), act_local("伍赛 Ch5 精简 PDF", "os-trim-5"), act_local("伍赛 Ch7 死锁精简 PDF", "os-trim-7"), act_web("【一梯队·浙大】OS Ch5 (35)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=5&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch8 (13)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=8&bank=zju", "exercise")], "must"),
            task("d02-cn3b", "cn", "morning", "09:50-11:20", 1.5,
                 "CN Ch3 链路层（中）· 一梯队浙大 85 题精刷与错题复盘",
                 "分三批限时清零一梯队浙大 Ch3 全部 85 题，落笔验算 CRC、GBN/SR 窗口、CSMA/CD 与 STP。",
                 [act_web("【一梯队·浙大】CN Ch3 (85)", "https://dou307.github.io/cn-exercises/#/practice/3?pool=zju", "exercise"), act_local("Obsidian CN Ch3", "cn-obs-3"), act_local("许海涛 L16 STP补漏", "cn-xht-l16")], "must"),
            task("d05-toc2b", "toc", "morning", "11:25-12:55", 1.5,
                 "TOC Ch2 自动机（下）· 正则表达式、非正则泵引理与 Ch2 真题",
                 "吃透 DFA 最小化、正则等价与泵引理反证，刷清一梯队 Ch2 剩余核心真题 (36题总池) 与正则分类。",
                 [act_web("【一梯队·核心】TOC Ch2 (36)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch2", "exercise"), act_web("【一梯队·分类】正则语言速判", "https://dou307.github.io/toc-exercises/#/classify/languages?category=Regular", "exercise"), act_local("Obsidian TOC Ch2", "toc-obs-2"), act_local("正则语言专题题集", "toc-regular"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_zy("金小刚 L08 期中诊断", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1399964", "52:00-70:51")], "must"),
            task("d04-cv4", "cv", "afternoon", "13:40-16:05", 2.4,
                 "CV 主线三 · 迭代 LK、分割与 PCA/BoW",
                 "从亮度恒定推到迭代 LK 三步闭环，梳理分割适用条件，推导 PCA 最大方差与 Eigenface/BoW 对比。",
                 [act_local("Obsidian CV Ch9 光流/分割", "cv-obs-9"), act_local("Obsidian CV Ch6 PCA/识别", "cv-obs-6"), act_local("PPT 05 PCA 精简版", "cv-trim-05"), act_local("PPT 08 光流 精简版", "cv-trim-08"), act_local("PPT 09 分割 精简版", "cv-trim-09"), act_local("PPT 11 BoW 精简版", "cv-trim-11"), act_zy("A7 本届光流单章正课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2005406", "79:34-98:23"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d05-cn3-408", "cn", "afternoon", "16:10-18:25", 2.3,
                 "CN Ch3 链路层（下）· 一梯队重点章 408（163 题）攻坚与复盘",
                 "集中攻坚一梯队 CN Ch3 408 核心池 (163 题)，错题自动收藏即时复盘。",
                 [act_web("【一梯队·重点408】CN Ch3 (163)", "https://dou307.github.io/cn-exercises/#/practice/3?pool=core", "exercise"), act_local("Obsidian CN Ch3", "cn-obs-3")], "must"),
            task("d08-ldsdt-ppt", "ldsdt", "evening", "19:10-21:10", 2.0,
                 "LDSDT 期末展示 PPT 与讲稿演练",
                 "从已交报告提炼核心问题、方法图与结果表，计时试讲并备份演示包。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "展示 PPT"),
            task("d07-mg3", "mg", "evening", "21:15-22:15", 1.0,
                 "主观核心启动 · 第 2、3 章高频简答默写",
                 "配合鱼小象手绘导图 01/02，精背《02 主观题高频必背》第一部分第二章 (6 题) 与第三章 (4 题)。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("鱼小象手绘关键词导图", "mg-yxx-maps")], "core"),
            task("d08-ddl", "ldsdt", "evening", "22:20-22:50", 0.5,
                 "DDL 终检 · LDSDT 报告/会话记录 6、CN hw6 与明日展示 PPT",
                 "23:59 前核验 LDSDT 已交报告、A/B 会话记录 6 与 CN hw6 (含 Q6 8.704 kbps)，复检明日展示包。",
                 [act_local("LDSDT 目录", "ldsdt-dir"), act_local("韩劲松班 hw6 原题 PDF", "cn-hw6-pdf"), act_local("韩劲松班作业目录", "cn-hjs-hw")], "ddl", "DDL 核验"),
            task("d08-py-ch-extra", "py", "evening", "选刷", 2.0,
                 "【二梯队·按章500】Python 第 1–8 章薄弱点选刷",
                 "按诊断清单直达薄弱章节（Ch4 串表 119 / Ch5 字典集合 78 / Ch6 函数 54）针对补练。",
                 [act_web("【二梯队】Ch4 串/表/元组 (119)", "https://dou307.github.io/py-exercises/#/chapter/4", "exercise"), act_web("【二梯队】Ch5 字典集合 (78)", "https://dou307.github.io/py-exercises/#/chapter/5", "exercise"), act_web("【二梯队】Ch6 函数递归 (54)", "https://dou307.github.io/py-exercises/#/chapter/6", "exercise"), act_local("Obsidian Python 总目录", "py-obs-index")], "flex", "选刷", tier="extra", order=1),
        ],
    },
    {
        "date": "2027-01-04",
        "weekday": "周一",
        "phase": "多科均衡打底",
        "theme": "毛概辨析与简答、OS 同步、LDSDT 展示、CV 深度学习、CN 网络层上、TOC Ch3",
        "goal": "完成 LDSDT 现场验收，拿下 OS Ch6-7 同步、CV 主线四、CN Ch4 与 TOC Ch3。",
        "focus": "信号量与可复用屏障、BP 两原题与卷积感受野、CIDR/分片、Lemma 3.4.1 与强版泵引理",
        "alert": "09:40 到场调试，10:00-12:25 必到 LDSDT 期末展示；16:00 留意补周四末课追更。午休 12:25–13:15，晚餐 18:25–19:15。",
        "tasks": [
            task("d07-mg3b", "mg", "morning", "06:50-07:45", 0.9,
                 "肖 1000（151–300 题）收官 + 历年辨析 1–12 精刷",
                 "收官肖 1000 毛概客观题，精背《02 主观题高频必背》第二部分（一）历年真实辨析第 1–12 题。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("01 选择题必背", "mg-choice"), act_web("校内思政刷题器 (肖1000)", "https://study.zjueva.net", "exercise")], "core"),
            task("d03-os3b", "os", "morning", "07:50-09:40", 1.8,
                 "OS Ch6–7 同步工具与经典同步 · 笔记、精简课件与浙大 44 题",
                 "精读 Ch6–7 笔记与伍赛 Ch6 精简 PDF，手写生产者消费者/读者写者/可复用屏障，清零一梯队浙大 Ch6(25)+Ch7(19)。",
                 [act_local("Obsidian OS Ch6", "os-obs-6"), act_local("Obsidian OS Ch7", "os-obs-7"), act_local("伍赛 Ch6 同步精简 PDF", "os-trim-6"), act_web("【一梯队·浙大】OS Ch6 (25)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=6&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch7 (19)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=7&bank=zju", "exercise")], "must"),
            task("d05-ldsdt-cls", "ldsdt", "morning", "10:00-12:25", 2.4,
                 "【必到】LDSDT 期末现场展示与验收（补 12-31 周四课）",
                 "带齐报告、PPT 和演示环境，按现场安排答辩验收。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "期末展示", buffer="09:40 提前到场 · 调试 PPT/演示"),
            task("d06-cv5", "cv", "afternoon", "13:15-15:40", 2.4,
                 "CV 主线四 · BP 两原题、CNN 感受野、BN 与 Self-Attention",
                 "对照 L16 截图与 12/13/14/16/17 精简 PPT，手算两道 BP 原题、CNN 感受野/参数量与 QKV 维度。",
                 [act_local("Obsidian CV Ch10 深度/Attention", "cv-obs-10"), act_local("CV L16 结课纪要 (12-30)", "cv-l16-recap"), act_local("CV L16 核心截图 (含BP两原题)", "cv-l16-imgs"), act_local("PPT 12 BP/CNN 精简版", "cv-trim-12"), act_local("PPT 13 感受野与池化 精简版", "cv-trim-13"), act_local("PPT 14 Softmax与BP 精简版", "cv-trim-14"), act_local("PPT 15 检测 精简版", "cv-trim-15"), act_local("PPT 16 Attention 精简版", "cv-trim-16"), act_local("PPT 17 TrainingTips 精简版", "cv-trim-17"), act_zy("S0b 本届 L16 BP补讲+结课", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2017014", "26:39-58:09"), act_zy("S6 BP计算图两原题", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1807568", "36:00-57:00"), act_zy("S0 L15 Self-Attention段", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "77:40-98:11")], "must"),
            task("d03-cn4", "cn", "afternoon", "15:45-18:25", 2.7,
                 "CN Ch4 网络层（上）· CIDR、分片、路由与浙大 72 题",
                 "精读 Ch4 笔记与韩劲松 Ch5 精简 PPT，手算 CIDR 聚合与 IPv4 分片，清零一梯队浙大 Ch4 72 题。",
                 [act_local("Obsidian CN Ch4", "cn-obs-4"), act_local("韩劲松 Ch5 精简 PPT (195页)", "cn-trim-5"), act_web("【一梯队·浙大】CN Ch4 (72)", "https://dou307.github.io/cn-exercises/#/practice/4?pool=zju", "exercise")], "must"),
            task("d07-toc3", "toc", "evening", "19:15-21:45", 2.5,
                 "TOC Ch3 · CFL、PDA、Lemma 3.4.1 与强版泵引理",
                 "精读 Ch3 笔记与顾实精简课件，手写 Lemma 3.4.1 与强版泵引理，直刷一梯队 Ch3 核心 33 题。",
                 [act_web("【一梯队·核心】TOC Ch3 (33)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch3", "exercise"), act_web("【一梯队·自测卡】原书定理证明 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=theorem", "exercise"), act_local("Obsidian TOC Ch3", "toc-obs-3"), act_local("顾实 Ch3 精简课件 (70页)", "toc-trim-ch3"), act_zy("顾实 L11 强版泵引理", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100", "03:40-14:48"), act_local("26-27 郑乾 40题", "toc-zq-40")], "must"),
            task("d09-mg4", "mg", "evening", "21:50-22:50", 1.0,
                 "主观简答收口（上）· 导论 + 第 1、4 章高频简答",
                 "精背《02 主观题高频必背》第一部分导论 (3 题)、第一章 (4 题) 与第四章 (3 题)，核对《04 智云精华》三·范围演变矩阵。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("鱼小象手绘关键词导图", "mg-yxx-maps"), act_local("04 智云复习课精华整合", "mg-zhiyun"), act_local("陶俊怡重点梳理 PDF", "mg-tjy-orig")], "must"),
            task("d09-py-lab-qa", "py", "morning", "选刷", 1.6,
                 "Python 机房答疑（08:00–09:35，选去）",
                 "有编程疑难时用本场答疑替换早间 OS 同步（后者顺移晚间），09:40 准时赴展示现场。",
                 [act_web("【一梯队·真题】Python 历年实验真题 (9)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise")], "flex", "补课答疑", tier="extra", order=1),
        ],
    },
    {
        "date": "2027-01-05",
        "weekday": "周二",
        "phase": "多科均衡打底",
        "theme": "六科同日齐推：补课核实、毛概终版与第 6 章、CV 真题、OS/CN 重点 408、TOC 图灵机、Python 阶段测四",
        "goal": "六门统考全覆盖无断层，补齐 OS/CN 核心 408 与 Python 阶段测四，完成毛概全部简答与 26 辨析。",
        "focus": "王晓梅阅卷红线、OS 调度同步 408、CIDR/IPv4 单位、UTM 与递归、沈睿阶段测四、第 6 章邓论",
        "alert": "07:00 核实补周五课出勤；今日六科均衡推进，明日起转入考期波次冲刺。午休 11:50–12:45，晚餐 18:00–18:55。",
        "tasks": [
            task("d10-makeup-check", "ldsdt", "morning", "07:00-07:15", 0.3,
                 "核实补周五课出勤 · B/S、飞盘与 LDSDT 实验",
                 "查课程群与提交记录，确认今日三门课是否均免到场。",
                 [], "ddl", "补课确认"),
            task("d10-mg-rev", "mg", "morning", "07:20-08:20", 1.0,
                 "五师终版范围核对 + 王晓梅阅卷红线 + 海宁主观卷速览",
                 "核对《04 智云精华》一/二/四/五部分与 01-04 末课增量，速览《03 历年真题》〇·海宁校区主观卷。",
                 [act_local("04 智云复习课精华整合", "mg-zhiyun"), act_local("陈晓伟 6 页官方范围与样卷", "mg-cxw-1228"), act_local("陈晓伟 82042 答题纸批注", "mg-cxw-sample"), act_local("03 历年真题回忆卷", "mg-exams"), act_local("赵永帅本班范围与分值", "mg-zys-1227"), act_zy("王立伟 87647 L15 五师互证", "https://classroom.zju.edu.cn/livingroom?course_id=87647&sub_id=2016715", "16:01-29:40"), act_zy("陶俊怡 87919 L13 末课", "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214", "01-04 回放"), act_zy("王晓梅 86821 L14 12-29 阅卷 5m", "https://classroom.zju.edu.cn/livingroom?course_id=86821&sub_id=2016552", "29:21-34:31"), act_zy("王晓梅 86754 L14 12-29 控时提醒", "https://classroom.zju.edu.cn/livingroom?course_id=86754&sub_id=2016523", "140:40-141:22")], "core"),
            task("d06-cv-qa", "cv", "morning", "08:25-09:55", 1.5,
                 "CV 全书推导答疑与 2017、2019 真题",
                 "按 S2 潘纲答疑重点重写推导，用 2017/2019 真题检验主线一二三掌握度。",
                 [act_zy("S2 潘纲推导答疑", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "79:00-106:00"), act_zy("S1 潘纲L14全书复习", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1815199", "07:00-64:00"), act_zy("S0 本届L15划纲串讲", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "07:31-76:54"), act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "core"),
            task("d07-os-proc408", "os", "morning", "10:00-11:50", 1.8,
                 "OS 进程、同步与死锁 · 一梯队重点章 408 高频题",
                 "从一梯队重点章 Ch5(57)/Ch6(58)/Ch7(28)/Ch8(46) 中限时精刷 60–75 题，复盘调度、信号量与安全序列。",
                 [act_web("【一梯队·重点408】OS Ch5 (57)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=5&bank=408", "exercise"), act_web("【一梯队·重点408】OS Ch6 (58)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=6&bank=408", "exercise"), act_web("【一梯队·重点408】OS Ch7 (28)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=7&bank=408", "exercise"), act_web("【一梯队·重点408】OS Ch8 (46)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=8&bank=408", "exercise")], "must"),
            task("d07-cn4-408", "cn", "afternoon", "12:45-15:25", 2.7,
                 "CN Ch4 网络层（下）· 一梯队重点章 408（177 题）高频计算",
                 "从一梯队 Ch4 408 (177 题) 限时精刷 80–100 题，重点核对 CIDR 聚合与 IPv4 1B/4B/8B 单位。",
                 [act_web("【一梯队·重点408】CN Ch4 (177)", "https://dou307.github.io/cn-exercises/#/practice/4?pool=core", "exercise"), act_local("Obsidian CN Ch4", "cn-obs-4")], "must"),
            task("d08-toc4", "toc", "afternoon", "15:30-18:00", 2.5,
                 "TOC Ch4 · 图灵机、UTM 与原始/μ-递归",
                 "结合顾实精简课件与朋辈图灵机讲义练机器构造与两项证明，直刷一梯队 Ch4 14 题与 UTM/NTM 自测卡。",
                 [act_web("【一梯队·核心】TOC Ch4 (14)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch4", "exercise"), act_web("【一梯队·自测卡】UTM/NTM 机制 (2)", "https://dou307.github.io/toc-exercises/#/cards?kind=mechanism", "exercise"), act_local("Obsidian TOC Ch4", "toc-obs-4"), act_local("顾实 Ch4 精简课件 (68页)", "toc-trim-ch4"), act_local("25秋冬朋辈讲义·图灵机", "toc-peer-tm"), act_zy("金小刚 L15 UTM+停机", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879", "41:18-89:00")], "must"),
            task("d09-cv6", "cv", "evening", "18:55-20:35", 1.7,
                 "CV 2020–2023 高频真题闭卷手写",
                 "结合 22-23 原卷 PDF (含图与求导表) 与 02 汇编闭卷手写四年代表题，红笔对 05 详解。",
                 [act_local("22-23 回忆卷原件 PDF (含图示)", "cv-paper-2223"), act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d03-py2", "py", "evening", "20:40-22:10", 1.5,
                 "Python 沈睿阶段测四 · 一梯队 42 道理论与 5 道实验",
                 "打破 Python 空档：限时做完沈睿阶段测四 42 理论 + 5 实验，核对讲评并复现错题。",
                 [act_web("【一梯队·真题】阶段测四理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"), act_web("【一梯队·真题】阶段测四实验 (5)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"), act_local("沈睿阶段测四全汇总", "py-s4"), act_zy("沈睿 L16 阶段测四讲评", "https://classroom.zju.edu.cn/livingroom?course_id=86924&sub_id=2016128", "56:29-90:40")], "must"),
            task("d09-mg4b", "mg", "evening", "22:15-23:15", 1.0,
                 "主观简答收口（下）· 第 5–6 章邓论 + 辨析 13–26 清零",
                 "精背《02 主观题高频必背》第一部分第五/六章 (7 题) 与七/八章快扫，清零第二部分辨析 13–14、实测 10 题与海宁 2 题。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("鱼小象手绘关键词导图", "mg-yxx-maps")], "must"),
        ],
    },
    {
        "date": "2027-01-06",
        "weekday": "周三",
        "phase": "波次冲刺 · CV决战启动",
        "theme": "毛概 9 大论述母题与 1–2 套真题、CV 两套模考补漏、OS 主存虚存、CN 传输层、Python 理论卷",
        "goal": "进入二阶段波次冲刺：完成 CV 24/25 两卷模考清零，同步推进 OS Ch9-10、CN Ch5 与 Python 理论真题。",
        "focus": "CV 两卷原图与 17_TrainingTips、多级页表/置换、TCP Reno 两阶段、9 大论述母题",
        "alert": "两套 CV 原卷各限时 90 分钟，午后按错因复测。午休 11:25–12:20，晚餐 17:15–18:05。",
        "tasks": [
            task("d11-mg5", "mg", "morning", "06:55-07:50", 0.9,
                 "9 大论述母题精背（①–⑤）+ 海宁卷材料提纲实战",
                 "精背《02 主观题高频必背》第三部分§1–2 母题 ①–⑤，用《03 历年真题》〇·海宁两道材料题限时 15m 写提纲。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("伏佳佳 9 道样题标答", "mg-fjj-sample"), act_local("03 历年真题回忆卷", "mg-exams")], "must"),
            task("d11-cv-mock1", "cv", "morning", "07:55-11:25", 3.5,
                 "CV 2024–2025 两套原卷限时闭卷与批改",
                 "用 24-25 秋冬与 25 春夏含图示原卷 PDF 各限时 90 分钟闭卷作答，对 05 详解红笔归因。",
                 [act_local("24-25 秋冬回忆卷原件 PDF", "cv-paper-2425"), act_local("25 春夏回忆卷原件 PDF", "cv-paper-25ss"), act_local("历年回忆卷题干汇编", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d11-cv-patch", "cv", "afternoon", "12:20-14:50", 2.5,
                 "CV 错题清零、高频简答与 17_TrainingTips",
                 "遮批注重做上午错题，查精简课件与 17_TrainingTips 补齐简答踩分点。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("Obsidian CV Ch10", "cv-obs-10"), act_local("PPT 16 Attention 精简版", "cv-trim-16"), act_local("PPT 17 TrainingTips 精简版", "cv-trim-17"), act_local("CV PPT 速查索引", "cv-slides-trim-idx"), act_local("2022 核心背诵17页", "cv-note-2022")], "must"),
            task("d04-os4", "os", "afternoon", "14:55-17:15", 2.3,
                 "OS Ch9–10 · 主存、虚存与一梯队浙大 67 题",
                 "精读 Ch9–10 笔记与伍赛 Ch8–9 精简 PDF，练地址翻译与置换，清零一梯队浙大 Ch9(31)+Ch10(36) 共 67 题。",
                 [act_local("Obsidian OS Ch9", "os-obs-9"), act_local("Obsidian OS Ch10", "os-obs-10"), act_local("伍赛 Ch8 主存精简 PDF", "os-trim-8"), act_local("伍赛 Ch9 虚存精简 PDF", "os-trim-9"), act_web("【一梯队·浙大】OS Ch9 (31)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=9&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch10 (36)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=10&bank=zju", "exercise")], "must"),
            task("d04-cn5", "cn", "evening", "18:05-20:45", 2.7,
                 "CN Ch5 传输层（上）· 笔记、精简 PPT 与浙大 51 题",
                 "精读 Ch5 笔记与韩劲松 Ch6 精简 PPT，画 TCP 状态机与 Reno 两阶段，清零一梯队浙大 Ch5 51 题。",
                 [act_local("Obsidian CN Ch5", "cn-obs-5"), act_local("韩劲松 Ch6 精简 PPT (179页)", "cn-trim-6"), act_web("【一梯队·浙大】CN Ch5 (51)", "https://dou307.github.io/cn-exercises/#/practice/5?pool=zju", "exercise")], "must"),
            task("d05-py3", "py", "evening", "20:50-21:50", 1.0,
                 "Python 理论真题 · 一梯队 23-24 期末 (20) 与 25-26 平行班 (17)",
                 "刷清两套一梯队理论真题并对照 19-26 理论汇编核查输出判断、容器与函数易混点。",
                 [act_web("【一梯队·真题】23-24 期末理论 (20)", "https://dou307.github.io/py-exercises/#/source/cc98_2324_final", "exercise"), act_web("【一梯队·真题】25-26 平行班理论 (17)", "https://dou307.github.io/py-exercises/#/source/cc98_2526_parallel", "exercise"), act_web("【一梯队·真题】24-25 H班精选 (8)", "https://dou307.github.io/py-exercises/#/source/cc98_2425_h_selected", "exercise"), act_local("19-26 理论真题与题库精华", "py-theory-past-md")], "must"),
            task("d11-mg5b", "mg", "evening", "21:55-23:00", 1.1,
                 "9 大论述母题收官（⑥–⑨）+ 真题精校 1–2 套（25-26 春夏/秋冬）",
                 "精背《02 主观题高频必背》第三部分母题 ⑥–⑨ 与§3–4 急救法/三大雷区，完成《03 历年真题》一、二套。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("03 历年真题回忆卷", "mg-exams"), act_local("巳汜大题万能套话导图", "mg-taohua")], "must"),
            task("d10-os-warm1", "os", "evening", "选刷", 0.6,
                 "OS 保温 (1/6) + CN 端口表 15m",
                 "复测 OS 错题，遮住端口表默写协议与端口。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_local("CN 端口速记", "cn-ports")], "flex", "选刷", tier="extra", order=1),
        ],
    },
    {
        "date": "2027-01-07",
        "weekday": "周四",
        "phase": "波次冲刺 · CV考前封顶",
        "theme": "毛概真题 3–6 套收官、CV 白纸盲默与 FTP 终检、CN Ch5 408 与 Ch6 应用层、TOC Ch5 归约",
        "goal": "收官 CV 考前盲默与 FTP 回执，刷清 CN Ch5 408/Ch6 与 TOC Ch5，六套毛概真题全部校完。",
        "focus": "CV 7 推导+5 图+BP 原题、Reno/RTT 408、DNS/HTTP/Base64、归约方向与 Rice、6 学期钉子户",
        "alert": "17:35 核验 CV 作业 FTP 回执；明考 CV，22:20 准点收工早休。午休 11:00–11:50，晚餐 17:50–18:45。",
        "tasks": [
            task("d11-mg5c", "mg", "morning", "06:25-07:35", 1.2,
                 "真题精校 3–4 套（24-25 春夏/秋冬）+ 错题回标",
                 "完成《03 历年真题回忆卷》三、四套，把错题回标至《01 选择题必背》一/二/四部分。",
                 [act_local("03 历年真题回忆卷", "mg-exams"), act_local("01 选择题必背", "mg-choice")], "must"),
            task("d12-cv-final1", "cv", "morning", "07:40-11:00", 3.3,
                 "CV 白纸盲默 · 7 项推导、5 张图与 4 类数值题",
                 "闭卷写出条件、公式和图注，按速查清单自评并补漏再默。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d12-cv-final2", "cv", "afternoon", "11:50-13:40", 1.8,
                 "CV 官方复习 PPT 与 L16 纪要查漏",
                 "按上午失分点查 25-26 L14/L16 复习课件，遮答案复算 L16 两道 BP 原题。",
                 [act_local("CV L16 结课纪要 (12-30)", "cv-l16-recap"), act_local("CV L16 核心截图 (含BP两原题)", "cv-l16-imgs"), act_local("25-26 L14 复习PPT", "cv-review-2526-l14"), act_local("25-26 L16 答疑PPT", "cv-review-2526-l16"), act_local("17_TrainingTips 精简版", "cv-trim-17")], "must"),
            task("d09-cn5-408", "cn", "afternoon", "13:45-15:45", 2.0,
                 "CN Ch5 传输层（下）· 一梯队重点章 408（106 题）与 Reno/RTT",
                 "从一梯队 Ch5 408 (106 题) 精刷 60–70 题，手画 Reno 两阶段窗口与 Jacobson RTT 更新。",
                 [act_web("【一梯队·重点408】CN Ch5 (106)", "https://dou307.github.io/cn-exercises/#/practice/5?pool=core", "exercise"), act_local("Obsidian CN Ch5", "cn-obs-5")], "must"),
            task("d06-cn67", "cn", "afternoon", "15:50-17:25", 1.6,
                 "CN Ch6 应用层 · DNS/HTTP/邮件、Base64 与浙大 38 题",
                 "精读 Ch6 笔记与韩劲松 Ch7 精简 PPT，手算 HTTP RTT 与 Base64，清零一梯队浙大 Ch6 38 题。",
                 [act_local("Obsidian CN Ch6", "cn-obs-6"), act_local("韩劲松 Ch7 精简 PPT (130页)", "cn-trim-7"), act_web("【一梯队·浙大】CN Ch6 (38)", "https://dou307.github.io/cn-exercises/#/practice/6?pool=zju", "exercise"), act_local("CN 端口速记", "cn-ports")], "must"),
            task("d12-cv-ftp-check", "cv", "afternoon", "17:35-17:50", 0.3,
                 "CV 平时作业校内 FTP 提交回执终检",
                 "逐份比对作业文件、上传目录和提交记录。",
                 [act_local("CV 平时作业 FTP 规则", "cv-ref")], "ddl", "DDL 核验"),
            task("d09-toc5", "toc", "evening", "18:45-21:00", 2.3,
                 "TOC Ch5 · 不可判定性、归约与顾实 Quiz 2",
                 "精读 Ch5 笔记与朋辈/隐几暮江清归约讲义，刷清一梯队 Ch5 25 题、8 张归约卡与顾实 Quiz 2。",
                 [act_web("【一梯队·核心】TOC Ch5 (25)", "https://dou307.github.io/toc-exercises/#/bank/core?chapter=Ch5", "exercise"), act_web("【一梯队·自测卡】Ch5 归约 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=reduction", "exercise"), act_local("Obsidian TOC Ch5", "toc-obs-5"), act_local("顾实 Ch5 精简课件 (36页)", "toc-trim-ch5"), act_local("25秋冬朋辈讲义·归约", "toc-peer-red"), act_local("归约与Rice专项整理", "toc-rice-guide"), act_local("26-27 顾实 Quiz 2 (10题)", "toc-gs-q2"), act_zy("郑乾 L15 归约分类", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639", "09:40-66:00")], "must"),
            task("d12-mg6", "mg", "evening", "21:10-22:20", 1.2,
                 "真题精校 5–6 套（23-24 春夏/秋冬）+ 6 学期钉子户复盘",
                 "完成《03 历年真题回忆卷》五、六套，精读七·近 6 学期高频复现统计与 4 条压轴洞察。",
                 [act_local("03 历年真题回忆卷", "mg-exams"), act_local("01 选择题必背", "mg-choice")], "must"),
            task("d11-os-warm2", "os", "evening", "选刷", 0.5,
                 "OS 保温 (2/6)：错题 10 + 王道新题 15",
                 "用同一知识点的旧题和新题交叉自测。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "选刷", tier="extra", order=1),
            task("d12-py-warm", "py", "evening", "选刷", 0.7,
                 "Python 理论弱项与 mbq 29 页速查",
                 "按错题索引查找理论薄弱点并补刷 2019 模拟卷易错题。",
                 [act_web("Python 本站错题本", "https://dou307.github.io/py-exercises/#/wrong/local", "exercise"), act_web("【一梯队·真题】2019 模拟 (22)", "https://dou307.github.io/py-exercises/#/source/cc98_2019_mock", "exercise"), act_local("mbq 29页理论笔记", "py-mbq-29p")], "flex", "选刷", tier="extra", order=2),
            task("d10-toc6", "toc", "evening", "选刷", 2.0,
                 "TOC COMP481 与名师精华选读",
                 "选读与构造、归约和证明相关的题解，补充课内薄弱点。",
                 [act_local("COMP481 官方详解", "toc-comp481"), act_local("全校名师 65 页精华", "toc-65p"), act_zy("郑乾 12-29 Quiz 3 (22题原卷)", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194", "30:54-94:40")], "flex", "选刷", tier="extra", order=3),
            task("d08-os8", "os", "evening", "选刷", 1.5,
                 "【二梯队·薄弱选刷】OS 王道薄弱章选刷",
                 "按错题记录选择章节，练习薄弱题型。",
                 [act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "408 选刷", tier="extra", order=4),
            task("d10-cn6-408", "cn", "evening", "选刷", 2.0,
                 "【二梯队·拓展408】CN Ch6 应用层 408（78 题）选刷",
                 "二梯队非重点章 408 拓展池，从 DNS、HTTP 和邮件协议中选薄弱项。",
                 [act_web("【二梯队·408】CN Ch6 (78)", "https://dou307.github.io/cn-exercises/#/practice/6?pool=core", "exercise")], "flex", "408 选刷", tier="extra", order=5),
        ],
    },
    {
        "date": "2027-01-08",
        "weekday": "周五",
        "phase": "考试周决战",
        "theme": "🔥 CV 统考 + 毛概考前全面冲刺（抽背/客观清零/论述默写）+ CN Ch7 网络安全与 SDN",
        "goal": "打赢 CV 统考；考后直切毛概决战清零客观错题与 9 大论述母题，并补齐 CN Ch7 安全收口。",
        "focus": "CV 五图与推导、毛概六章抽背/26 辨析/海宁党建论述、先签后加密与 SDN OpenFlow",
        "alert": "11:50 收好证件，13:30 到场候考 CV；16:15 切入毛概决战，22:50 准点收工。午休 11:50–13:15，晚餐 18:50–19:35。",
        "tasks": [
            task("d13-mg-sprint0", "mg", "morning", "07:30-08:10", 0.7,
                 "CV 考日轻量晨背 · 26 辨析速判 + 教务原序号确认",
                 "40 分钟稳住毛概手感并锁定教务原序号，不消耗下午 CV 考试脑力。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("陈晓伟 6 页官方范围与样卷", "mg-cxw-1228"), act_local("赵永帅本班范围与分值", "mg-zys-1227"), act_local("陈晓伟 82042 答题纸批注", "mg-cxw-sample")], "core"),
            task("d13-cv-pre", "cv", "morning", "08:20-11:50", 3.5,
                 "CV 考前复盘 · 速查清单、红笔错题与 5 张图",
                 "按清单复述公式条件，复查易错图和推导。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d13-exam-cv", "cv", "afternoon", "14:00-16:00", 2.0,
                 "🔥 统考 #1：计算机视觉（14:00-16:00 · 2.0 学分）",
                 "玉泉闭卷，推导写明假设，图示标清变量。",
                 [], "must", "正式考试", buffer="13:30 到场候考 · 16:15 前离场"),
            task("d12-mg6b", "mg", "afternoon", "16:15-17:25", 1.2,
                 "伏佳佳全章遮答案抽背（主观六章标红重点）+ 万能套话",
                 "CV 考完切入毛概决战：高强度主动回忆揪出最后盲区，打通升华收尾语料。",
                 [act_local("伏佳佳全章问题自测", "mg-fjj-quiz"), act_local("02 主观题高频必背", "mg-essay"), act_local("Fffffx 全书大纲", "mg-fffffx"), act_local("巳汜大题万能套话导图", "mg-taohua")], "must"),
            task("d13-mg-sprint1", "mg", "afternoon", "17:30-18:50", 1.3,
                 "毛概考前冲刺（上）· 6 套客观错题回炉 + 易混时间线清零",
                 "集中歼灭客观题 30 分失分盲区，复核《01 选择题必背》新增必读、二·著作表、一§5 与五§3 踩坑点。",
                 [act_local("03 历年真题回忆卷", "mg-exams"), act_local("01 选择题必背", "mg-choice"), act_local("陈晓伟 6 页官方范围与样卷", "mg-cxw-1228"), act_local("lly 4张核心对照表", "mg-lly-maps"), act_local("高永第七章客观题精选", "mg-gy-ch7")], "must"),
            task("d06-cn67b", "cn", "evening", "19:35-21:10", 1.6,
                 "CN Ch7 网络安全与 SDN · 先签后加密、RSA、OpenFlow 与浙大 15 题",
                 "精读 Ch7 笔记与韩劲松 Ch8 精简 PPT，手算 RSA 与画 E_B(D_A(P)) 流程，清零一梯队浙大 Ch7(15) + 智云 SDN(17)。",
                 [act_local("Obsidian CN Ch7", "cn-obs-7"), act_local("韩劲松 Ch8 精简 PPT (80页)", "cn-trim-8"), act_local("网络安全专题PDF", "cn-sec-pdf"), act_web("【一梯队·浙大】CN Ch7 (15)", "https://dou307.github.io/cn-exercises/#/practice/7?pool=zju", "exercise"), act_web("【一梯队·题源】智云陷阱与SDN (17)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-extra", "exercise"), act_web("【二梯队·补充】CN Ch7 补充 (24)", "https://dou307.github.io/cn-exercises/#/practice/7?pool=core", "exercise")], "must"),
            task("d13-mg-sprint1b", "mg", "evening", "21:20-22:50", 1.5,
                 "毛概考前冲刺（下）· 9 大论述母题默写 + 海宁党建实战 + 打星简答",
                 "闭环主观题 70 分核心得分项，打磨 4 套最热论述骨架与全部打星卡壳题。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("03 历年真题回忆卷", "mg-exams"), act_local("巳汜大题万能套话导图", "mg-taohua"), act_local("鱼小象手绘关键词导图", "mg-yxx-maps")], "must"),
            task("d13-os-warm4", "os", "evening", "选刷", 0.4,
                 "OS 保温 (3/6)：25 题打卡（可选）",
                 "有余力时用短选择题复测易错概念。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "选刷", tier="extra", order=1),
        ],
    },
    {
        "date": "2027-01-09",
        "weekday": "周六",
        "phase": "考试周决战",
        "theme": "🔥 毛概统考 + TOC HW2 上传 + CN 冲刺 Day 1（三班末课核对 + LKJ100 + 回忆卷手算）",
        "goal": "打赢毛概统考，考后上传 HW2 留证，晚间切入 CN 4.5 专属冲刺拿下 LKJ100 与两年回忆卷。",
        "focus": "双填原序号与辨析首句、高艺/韩劲松末课要点、LKJ 全英百题、25-26/24-25 计算大题",
        "alert": "11:55 收工，13:30 到场候考毛概；16:40 上传 HW2 并保存回执。午休 11:55–13:20，晚餐 18:00–18:45。",
        "tasks": [
            task("d14-mg-pre", "mg", "morning", "08:30-10:20", 1.8,
                 "毛概考前全景检索 · 4 页目录树与单页导图默背 + 时间线与错题终检",
                 "考前上午拉通全书二级标题结构，将高频客观原句与近 6 学期钉子户刷进短时记忆。",
                 [act_local("4 页目录自检版", "mg-tree-4p"), act_local("全书高清单页矢量导图", "mg-mindmap-1p"), act_local("鱼小象手绘关键词导图", "mg-yxx-maps"), act_local("01 选择题必背", "mg-choice"), act_local("03 历年真题回忆卷", "mg-exams")], "must"),
            task("d14-mg-pre2", "mg", "morning", "10:30-11:55", 1.4,
                 "毛概考前临门封口 · 辨析与母题首句 + 阅卷红线与原序号终检",
                 "考前最后 85 分钟只盯最稳提分点与防翻车底线，平稳赴考（14:00 玉泉）。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("巳汜大题万能套话导图", "mg-taohua"), act_local("04 智云复习课精华整合", "mg-zhiyun"), act_local("陈晓伟 6 页官方范围与样卷", "mg-cxw-1228"), act_local("赵永帅本班范围与分值", "mg-zys-1227"), act_zy("王晓梅 86821 L14 12-29 阅卷 5m", "https://classroom.zju.edu.cn/livingroom?course_id=86821&sub_id=2016552", "29:21-34:31"), act_zy("王晓梅 74781 L13 阅卷避坑 8m", "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575", "31:35-39:20")], "must"),
            task("d14-exam-mg", "mg", "afternoon", "14:00-16:00", 2.0,
                 "🔥 统考 #2：毛概（14:00-16:00 · 3.0 学分）",
                 "玉泉考试，试卷与答题卷左上角双填教务原序号。",
                 [], "must", "正式考试", buffer="13:30 到场候考 · 16:15 前离场"),
            task("d14-toc-hw2", "toc", "afternoon", "16:40-17:10", 0.5,
                 "DDL 核验 · 上传计算理论 HW2（23:59 截止）",
                 "检查 12 页 PDF，在学在浙大上传并留证。",
                 [act_local("打开 TOC HW2 PDF", "toc-hw2-pdf")], "ddl", "DDL 核验"),
            task("d03-zy", "cn", "afternoon", "17:15-18:00", 0.8,
                 "CN 高艺 L16、三班实录与 OS L30 样题核对",
                 "查 12-29 高艺与 12-30 三班收官实录，核对 OS L30 21 组样题薄弱点。",
                 [act_zy("高艺 CN L16", "https://classroom.zju.edu.cn/livingroom?course_id=87042&sub_id=2016350", "42:22-143:53"), act_zy("韩劲松 12-30 L16 总复习", "https://classroom.zju.edu.cn/livingroom?course_id=87579&sub_id=2016689", "112:09-152:18"), act_local("12-30 韩劲松及三班 L16 实录", "cn-1230-recap"), act_local("高艺 143页官方总复习 PDF", "cn-gy-143p"), act_local("12-29 高艺 L16 实录", "cn-1229-gy"), act_zy("伍赛 OS L30", "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2015940", "19:31-98:21"), act_local("12-29 伍赛 L30 精要", "os-1229-l30")], "core", "末课核对"),
            task("d08-cn-lkj", "cn", "evening", "18:45-20:30", 1.8,
                 "CN LKJ 核心英文百题精刷（一梯队 100 题）",
                 "限时读题直刷 LKJ100，卡题查 PDF 162 处批注并补录助教术语表。",
                 [act_web("【一梯队·题源】CN LKJ100 (100)", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj100", "exercise"), act_local("LKJ100 批注解析PDF", "cn-lkj100"), act_local("助教术语表 (104缩写+145术语)", "cn-ta-terms")], "must"),
            task("d14-cn-sprint1", "cn", "evening", "20:35-23:15", 2.7,
                 "CN 4.5 · 25-26 与 24-25 回忆卷手算与历年真题",
                 "手算两年计院回忆卷大题，直刷一梯队浙大历年期末 (57) 与本班 HW (51) 错题。",
                 [act_web("【一梯队·题源】浙大历年期末 (57)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"), act_web("【一梯队·题源】韩劲松 HW1-6 (51)", "https://dou307.github.io/cn-exercises/#/zju-practice/hjs-hw", "exercise"), act_local("25-26 计院回忆卷", "cn-exam-2526"), act_local("24-25 计院回忆卷", "cn-exam-2425"), act_local("智云全10师考情与陷阱", "cn-zhiyun")], "must"),
            task("d14-os-warm5", "os", "evening", "选刷", 0.5,
                 "OS 保温 (4/6)：错题 10 + 王道新题 15",
                 "复测调度、同步或内存题中的薄弱点。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "选刷", tier="extra", order=1),
            task("d10-cn-zju", "cn", "evening", "选刷", 2.0,
                 "【二梯队·平行班】CN 许海涛、陆魁军题源选刷",
                 "二梯队平行班补充：选做小测 (20)、作业 (70) 与陆魁军抓包大题 (24)。",
                 [act_web("【二梯队】许海涛小测 (20)", "https://dou307.github.io/cn-exercises/#/zju-practice/xht-quiz", "exercise"), act_web("【二梯队】许海涛作业 (70)", "https://dou307.github.io/cn-exercises/#/zju-practice/xht-hw", "exercise"), act_web("【二梯队】陆魁军大题 (24)", "https://dou307.github.io/cn-exercises/#/zju-practice/lkj-hw", "exercise")], "flex", "选刷", tier="extra", order=2),
        ],
    },
    {
        "date": "2027-01-10",
        "weekday": "周日",
        "phase": "考试周决战",
        "theme": "CN 考前决战（仿真/五类手算/14页突击）+ OS 内存 408 保温 + TOC 证明前四项与预热",
        "goal": "完成计网英文仿真、五类手算与错题清零，提前消化 OS 内存 408 并热身 TOC 前四证明与分类。",
        "focus": "页表与 EAT 408、CN 五类手算与全英术语、TOC 前四原书证明与语言五档分类",
        "alert": "明考 CN 4.5，22:40 准点收工备好证件。午休 12:15–13:05，晚餐 17:35–18:30。",
        "tasks": [
            task("d09-os-mem408", "os", "morning", "07:00-08:40", 1.7,
                 "OS 内存与虚存 · 一梯队重点章 408 高频题（提前保温）",
                 "从一梯队 Ch9(99)+Ch10(67) 精刷 70–80 题，重点练页表、TLB、EAT 与页面置换，为 01-12 晚减负。",
                 [act_web("【一梯队·重点408】OS Ch9 (99)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=9&bank=408", "exercise"), act_web("【一梯队·重点408】OS Ch10 (67)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=10&bank=408", "exercise")], "must"),
            task("d15-cn-mock", "cn", "morning", "08:45-12:15", 3.5,
                 "CN 历年精选、本班 HW 错题与 40 题英文仿真",
                 "手算 23-24/21-22 大题，重做 HW 错题，再限时跑一套 40 题浙大英文仿真。",
                 [act_web("【一梯队·题源】浙大历年期末 (57)", "https://dou307.github.io/cn-exercises/#/zju-practice/zju-past", "exercise"), act_local("历年回忆卷导航", "cn-exam-nav"), act_web("【一梯队·模考】CN 40题浙大仿真", "https://dou307.github.io/cn-exercises/#/exam?preset=zju40", "exercise"), act_web("【二梯队·模考】CN 40题408仿真", "https://dou307.github.io/cn-exercises/#/exam?preset=mock40", "exercise"), act_web("【一梯队·题源】韩劲松 HW1-6 (51)", "https://dou307.github.io/cn-exercises/#/zju-practice/hjs-hw", "exercise")], "must"),
            task("d15-cn-calc", "cn", "afternoon", "13:05-16:35", 3.5,
                 "CN 30 分计算大题 · 五类手算与全站错题清零",
                 "每类手算代表题，清零全站错题与收藏，补查 SDN 与先签后加密次序。",
                 [act_web("CN 错题直刷清零", "https://dou307.github.io/cn-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("CN 收藏直刷", "https://dou307.github.io/cn-exercises/#/queue?mode=favorites&fresh=1", "exercise"), act_local("12-28 考情实录", "cn-1228-recap"), act_local("核心考点与易混点精编", "cn-core"), act_local("网络安全专题PDF", "cn-sec-pdf")], "must"),
            task("d12-toc-proof1", "toc", "afternoon", "16:45-17:35", 0.8,
                 "TOC 原书证明默写 · 前四项",
                 "对照原书定理证明卡 (8 张) 默写 Lemma 3.4.1、强版泵引理、多带↔单带与无限制文法↔R.E.。",
                 [act_web("【一梯队·自测卡】原书定理证明 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=theorem", "exercise"), act_local("Obsidian TOC Ch3", "toc-obs-3"), act_local("Obsidian TOC Ch4", "toc-obs-4")], "core"),
            task("d15-cn-wrap", "cn", "evening", "18:30-20:30", 2.0,
                 "CN 14 页突击、小角龙 461 批注查漏与中英术语/端口速记",
                 "对照 14 页突击与小角龙批注查漏，遮答案默写助教 104 缩写/145 术语与端口表。",
                 [act_local("一二的夏季 14页突击", "cn-sprint-14p"), act_local("小角龙461批注增强版61页PDF", "cn-xjl-annotated"), act_local("助教术语表 (104缩写+145术语)", "cn-ta-terms"), act_local("CN 中英术语与端口", "cn-terms")], "must"),
            task("d15-toc-warm", "toc", "evening", "20:40-22:40", 2.0,
                 "TOC 封闭性 3/5/4、语言分类 40 题与 25-26 A 卷前半",
                 "盲填 3/5/4 封闭性矩阵，限时刷语言五档分类 40 题并试做 25-26 A 卷前半。",
                 [act_web("【一梯队·分类】语言五档速判 (40)", "https://dou307.github.io/toc-exercises/#/classify/languages", "exercise"), act_web("【二梯队·冲刺】封闭性 3/5/4 盲测", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("26-27 顾实 Quiz1 (10题)", "toc-gs-q1"), act_local("顾实班 HW1-2 题面", "toc-hw"), act_local("25-26 A 卷官方原卷", "toc-exam-2526a")], "core"),
            task("d15-os-warm6", "os", "evening", "选刷", 0.5,
                 "OS 保温 (5/6)：错题 10 + 王道新题 15",
                 "用短题回顾最近的失分点。",
                 [act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 薄弱点直刷", "https://dou307.github.io/os-exercises/#/queue?mode=weak&fresh=1", "exercise")], "flex", "选刷", tier="extra", order=1),
        ],
    },
    {
        "date": "2027-01-11",
        "weekday": "周一",
        "phase": "考试周决战",
        "theme": "🔥 CN 统考 + TOC 终极决战（Q3/Q2/25-26官解/后四证明/错题清零）+ Python 编程模板",
        "goal": "打赢 CN 4.5 统考，下午至晚间完整闭环 TOC 证明/归约/模考并热手 Python 编程模板。",
        "focus": "CN 五大陷阱与术语、郑乾 Q3/顾实 Q2/25-26 官解、Ch5 归约与原书证明、Python 编程模板",
        "alert": "07:50 从容开早扫雷，10:15 到场考 CN；22:35 结束、23:00 熄灯，明早 08:00 考 TOC。午休 12:40–13:30，晚餐 17:45–18:45。",
        "tasks": [
            task("d16-cn-pre", "cn", "morning", "07:50-09:40", 1.8,
                 "CN 考前扫雷 · 五大陷阱、助教术语表、端口与 SDN",
                 "按清单核对五大陷阱公式、英文术语缩写、端口号与先签后加密次序，10:15 到场候考。",
                 [act_local("CN 智云考情陷阱", "cn-zhiyun"), act_local("助教术语表 (104缩写+145术语)", "cn-ta-terms"), act_local("CN 端口速记", "cn-ports")], "must"),
            task("d16-exam-cn", "cn", "morning", "10:30-12:30", 2.0,
                 "🔥 统考 #3：计算机网络（10:30-12:30 · 4.5 学分）",
                 "玉泉全英闭卷，禁用计算器。",
                 [], "must", "正式考试", buffer="10:15 到场候考 · 12:40 前离场"),
            task("d16-toc-sprint1", "toc", "afternoon", "13:30-16:45", 3.3,
                 "TOC 真题冲刺 · Quiz 3、Quiz 2、25-26 A 卷官解与 20 题模考",
                 "直刷郑乾 Q3(21) 与顾实 Q2(10)，对照 25-26 官解与 24-25/23-24 原卷复盘，再跑一套 20 题 30m 限时模考。",
                 [act_web("【一梯队·题源】郑乾 Q3 (21)", "https://dou307.github.io/toc-exercises/#/bank/core?sourceGroup=26-27%20%E9%83%91%E4%B9%BE%20Q3", "exercise"), act_web("【一梯队·题源】顾实 Q2 (10)", "https://dou307.github.io/toc-exercises/#/bank/core?sourceGroup=26-27%20%E9%A1%BE%E5%AE%9E%20Q2", "exercise"), act_web("【二梯队·模考】20题 30m 限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"), act_web("【二梯队·全库】TOC 全部真题 (138)", "https://dou307.github.io/toc-exercises/#/bank/all", "exercise"), act_local("12-29 三班追更全汇总", "toc-1229-recap"), act_local("26-27 郑乾 Quiz 3 原卷PDF", "toc-zq-q3"), act_local("25-26 A 卷官方原卷", "toc-exam-2526a"), act_local("24-25 回忆卷及答案 PDF", "toc-exam-2425"), act_local("23-24 回忆卷及答案 PDF", "toc-exam-2324"), act_zy("顾实 L16 25-26官解+Q2", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2016363", "09:00-53:10")], "must"),
            task("d14-toc-proof2", "toc", "afternoon", "16:55-17:45", 0.8,
                 "TOC 后四项证明与 Ch5 两道归约",
                 "默写 Thm 5.7.2/5.7.4、停机对角线、NTM BFS 与 Rice 通用证法，再手写两道 Ch5 高频归约。",
                 [act_web("【一梯队·自测卡】原书定理证明 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=theorem", "exercise"), act_web("【一梯队·自测卡】Ch5 归约 (8)", "https://dou307.github.io/toc-exercises/#/cards?kind=reduction", "exercise"), act_local("归约与Rice专项整理", "toc-rice-guide"), act_local("Obsidian TOC Ch5", "toc-obs-5")], "must"),
            task("d16-toc-sprint2", "toc", "evening", "18:45-21:05", 2.3,
                 "TOC 证明首句、归约模板与薄弱卡/客观错题清零",
                 "抽查两轮定理首句与归约五要素，清零薄弱证明卡与全部客观错题。",
                 [act_web("【一梯队·自测卡】全部18张卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_web("薄弱证明卡清零", "https://dou307.github.io/toc-exercises/#/wrong/cards", "exercise"), act_web("客观错题清零", "https://dou307.github.io/toc-exercises/#/wrong/objective", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("全校名师 65 页精华", "toc-65p")], "must"),
            task("d08-py4", "py", "evening", "21:15-22:35", 1.3,
                 "Python 编程真题与四类模板默写",
                 "默写四类高频模板，限时刷一梯队历年实验真题 (9)+改编题 (3) 并对照 19-26 实验汇编查边界，23:00 熄灯。",
                 [act_local("编程高频模板速查", "py-templates"), act_local("19-26 历年实验与编程回忆汇编", "py-exp-past-md"), act_web("【一梯队·真题】历年实验真题 (9)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise"), act_web("【一梯队·真题】实验改编题 (3)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_adapted", "exercise")], "must", "23:00 熄灯"),
            task("d16-py-os", "py", "evening", "选刷", 0.6,
                 "【选刷】Py 易错速查 + OS 保温 (6/6)",
                 "仅用白天空档，疲惫直接睡，23:00 熄灯。",
                 [act_local("Py 高频易错清单", "py-obs-cheat"), act_web("OS 错题直刷", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise")], "flex", "选刷", tier="extra", order=1),
            task("d10-py5", "py", "evening", "选刷", 2.0,
                 "【一梯队·模考】Python 120 分钟全真限时模拟",
                 "按正式机考时长连续完成理论 70m 与实验 50m。",
                 [act_web("【一梯队·模考】理论 70m 仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"), act_web("【一梯队·模考】实验 50m 仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise")], "flex", "选刷", tier="extra", order=2),
        ],
    },
    {
        "date": "2027-01-12",
        "weekday": "周二",
        "phase": "考试周决战",
        "theme": "🔥 玉泉 TOC + 紫金港 Python 双考 + OS 尾章（Ch11-12 磁盘/I/O + Ch13-15 文件系统 + L31 末课）",
        "goal": "顺利拿下双考及跨校区转场，晚间分三块轻快收官 OS Ch11-15 与 L31 末课，无缝开启 OS 2.5 天专属期。",
        "focus": "封闭性 3/5/4、OMS 上机提交、SCAN/LOOK 与 RAID、inode/FAT/VFS、L31 A4 补丁",
        "alert": "07:45 到场 TOC，转场午休 11:40–12:30；14:40 停学、15:10 东门入场 Python。晚餐返程 17:35–18:45，22:35 结束。",
        "tasks": [
            task("d17-toc-pre", "toc", "morning", "07:00-07:45", 0.8,
                 "TOC 考前 45 分钟 · 封闭性与归约五要素",
                 "默填 3/5/4 表，复述归约五要素与合法中文作答规则。",
                 [act_web("【二梯队·冲刺】封闭性 3/5/4 盲测", "https://dou307.github.io/toc-exercises/#/classify/closure", "exercise"), act_web("考前收藏夹", "https://dou307.github.io/toc-exercises/#/wrong/favorites", "exercise"), act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d17-exam-toc", "toc", "morning", "08:00-10:00", 2.0,
                 "🔥 统考 #4：计算理论（08:00-10:00 · 玉泉 · 2.0 学分）",
                 "英文题可用中文作答，证明写清量词、构造与结论。",
                 [], "must", "正式考试", buffer="07:45 到场候考 · 10:00 立刻转场"),
            task("d17-transfer", "py", "morning", "10:15-12:30", 2.3,
                 "🚌 玉泉 → 紫金港转场、午餐与 50 分钟强制午休",
                 "到紫金港后吃午饭、补水，设好午休闹钟。",
                 [], "must", "跨校区转场"),
            task("d17-py-pre", "py", "afternoon", "13:20-14:40", 1.3,
                 "Python 考前 80 分钟 · 错题、模板与上机须知",
                 "做一道短编程题热手，14:40 停学休息，15:10 东门入场。",
                 [act_web("Python 本站错题本", "https://dou307.github.io/py-exercises/#/wrong/local", "exercise"), act_web("【一梯队·错题】PTA 历史错题 (18)", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_local("12-29 官方考试须知 PDF", "py-notice-pdf"), act_local("12-29 官方复习指导 PDF", "py-review-guide"), act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程模板速查", "py-templates")], "must"),
            task("d17-exam-py", "py", "afternoon", "15:30-17:30", 2.0,
                 "🔥 统考 #5：Python（15:30-17:30 · 上机考场 · 3.0 学分）",
                 "紫金港机考，全程保持 OMS 开启，16:40 从理论切换到实验。",
                 [], "must", "正式考试", buffer="15:10 东门到场 · 16:40 理论切实验"),
            task("d05-os5", "os", "evening", "18:45-20:05", 1.3,
                 "OS Ch11–12 · 磁盘调度、RAID 与 I/O（含浙大 15 题）",
                 "精读 Ch11–12 笔记与伍赛 Ch12–13 精简 PDF，画 SCAN/LOOK 磁头路径，清零一梯队浙大 Ch11(11)+Ch12(4)。",
                 [act_local("Obsidian OS Ch11", "os-obs-11"), act_local("Obsidian OS Ch12", "os-obs-12"), act_local("伍赛 Ch12 磁盘精简 PDF", "os-trim-12"), act_local("伍赛 Ch13 I/O精简 PDF", "os-trim-13"), act_web("【一梯队·浙大】OS Ch11 (11)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=11&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch12 (4)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=zju", "exercise")], "must"),
            task("d05-os5b", "os", "evening", "20:15-21:35", 1.3,
                 "OS Ch13–15 · 文件系统、inode/FAT 与 VFS（含浙大 40 题）",
                 "精读 Ch13–15 笔记与伍赛 Ch10–11 精简 PDF，手算三级间接块与 FAT 最小表项，清零一梯队浙大 Ch13(12)+Ch14(22)+Ch15(6)。",
                 [act_local("Obsidian OS Ch13", "os-obs-13"), act_local("Obsidian OS Ch14", "os-obs-14"), act_local("Obsidian OS Ch15", "os-obs-15"), act_local("伍赛 Ch10 文件接口精简 PDF", "os-trim-10"), act_local("伍赛 Ch11 文件实现精简 PDF", "os-trim-11"), act_web("【一梯队·浙大】OS Ch13 (12)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=13&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch14 (22)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=zju", "exercise"), act_web("【一梯队·浙大】OS Ch15 (6)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=15&bank=zju", "exercise")], "must"),
            task("d09-os9", "os", "evening", "21:45-22:35", 0.8,
                 "OS 伍赛 01-04 L31 复习课与 A4 补充清单",
                 "按 L30 薄弱点定位 L31 末课回放，记录全部新增例题与 A4 六面增补点。",
                 [act_zy("伍赛 L31 最后复习课", "https://classroom.zju.edu.cn/livingroom?course_id=86634&sub_id=2017754", "01-04回放"), act_local("12-29 伍赛 L30 精要", "os-1229-l30"), act_local("OS PPT 索引与A4蓝图", "os-slides-trim-idx")], "core", "末课核对"),
        ],
    },
    {
        "date": "2027-01-13",
        "weekday": "周三",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 整卷模考、五类大题手算、浙大 6 套卷与三张双面 A4 初稿",
        "goal": "限时盲考 24-25 整卷，手算五类大题，扫清浙大剩余题库并排出三张双面 A4 初稿。",
        "focus": "调度、同步、虚存/EAT、死锁、文件系统、L30 时间戳排序与 A4 六面初稿",
        "alert": "首套卷闭卷 120 分钟，晚间保存 A4 六面可编辑初稿。午休 11:15–12:15，晚餐 18:05–18:50，23:15 结束。",
        "tasks": [
            task("d17-os-launch", "os", "morning", "07:45-11:15", 3.5,
                 "OS 5.0 · 24-25 完整真题限时盲考与复盘（38 题）",
                 "按正式时长 120m 独立完成 24-25 整卷，批改整理高频失分点并列出 A4 待补公式。",
                 [act_local("24-25 OS 回忆卷PDF", "os-exam-2425"), act_web("【一梯队·浙大】24-25 整卷 (38)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?i=0", "exercise"), act_local("OS 补天计划", "os-plan")], "must"),
            task("d18-os-big5", "os", "afternoon", "12:15-15:45", 3.5,
                 "OS 五类高频大题手算 · 每类两题",
                 "调度、同步、内存、死锁、磁盘与文件各选两题闭卷手算。",
                 [act_local("2016-2026 历年回忆卷汇编", "os-exams-all"), act_local("OS 补天计划与大题清单", "os-plan")], "must"),
            task("d07-os7", "os", "afternoon", "15:55-18:05", 2.2,
                 "OS 浙大未做题、错题与 23-24 七图回忆卷",
                 "筛刷一梯队伍赛作业 (43) 与寿黎但小测 (103) 未做/错题，精读 23-24 七图回忆卷。",
                 [act_web("【一梯队·浙大】伍赛作业 (43)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-ws-hw?i=0", "exercise"), act_web("【一梯队·浙大】寿黎但小测 (103)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2025-sld-quiz?i=0", "exercise"), act_web("【一梯队·浙大】浙大6套卷总览", "https://dou307.github.io/os-exercises/#/zju", "exercise"), act_local("23-24 OS 7图回忆卷", "os-exam-2324")], "must"),
            task("d09-os10", "os", "evening", "18:50-20:50", 2.0,
                 "OS 历年综合 19 题与 26-27 复习精选 28 题",
                 "限时作答两组一梯队压轴专题题，按失分原因回标至 A4 清单。",
                 [act_web("【一梯队·浙大】历年综合 (19)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-past-constructed?i=0", "exercise"), act_web("【一梯队·浙大】26-27 精选 (28)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2026-focus-drill?i=0", "exercise")], "must"),
            task("d18-os-ppt", "os", "evening", "20:55-23:15", 2.3,
                 "OS 伍赛精简复习 PDF、L30 补充与 A4 六面初稿",
                 "对照复习课与 THiNK/NoughtQ/DrabaChen/LaTeX 参考底板，排出三张双面 A4 初稿。",
                 [act_local("伍赛复习精简 Ch1-5", "os-trim-rev-1-5"), act_local("伍赛复习精简 Ch6-9", "os-trim-rev-6-9"), act_local("OS PPT 索引与A4蓝图", "os-slides-trim-idx"), act_local("12-29 伍赛 L30 精要", "os-1229-l30"), act_local("A4 底板 THiNK Word", "os-a4-think"), act_local("NoughtQ 25-26 A4参考", "os-a4-nq"), act_local("DrabaChen 25-26 Cheatsheet", "os-a4-draba"), act_local("天谶 LaTeX 8页阅读版", "os-a4-latex")], "must"),
        ],
    },
    {
        "date": "2027-01-14",
        "weekday": "周四",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 三张双面 A4 定稿、打印与限时模考",
        "goal": "逐面定稿并打印三张双面 A4，用纸质材料完成季江民 57 题与综合模考和订正。",
        "focus": "公式索引、单位、限时查表与错题复测",
        "alert": "12:30 打印，22:45 结束，23:00 熄灯。午休 11:30–12:30，晚餐 17:30–19:00。",
        "tasks": [
            task("d19-os-a4", "os", "morning", "08:00-11:30", 3.5,
                 "OS 三张双面 A4 定稿与 PDF 导出",
                 "按六面索引对照 DrabaChen/LaTeX 查漏，统一字号 ≥7.5pt 三栏排版并导出 PDF。",
                 [act_local("OS A4 六面蓝图", "os-plan"), act_local("DrabaChen 25-26 Cheatsheet", "os-a4-draba"), act_local("天谶 LaTeX 8页阅读版", "os-a4-latex"), act_local("A4 底板目录", "os-a4-dir")], "must"),
            task("d19-os-print", "os", "afternoon", "12:30-13:45", 1.3,
                 "OS 双面打印与纸面检索测试",
                 "打印三张双面 A4，用荧光笔标出六个分区并做 3–5 秒检索压测。",
                 [], "must", "必打纸质A4"),
            task("d19-os-mock2", "os", "afternoon", "14:00-17:30", 3.5,
                 "OS 纸质 A4 限时模考与批改（季江民 57 题 + 综合大题）",
                 "用一梯队季江民小测 (57) 选题与历年大题组卷，只查纸质打印稿。",
                 [act_local("历年回忆卷汇编", "os-exams-all"), act_web("【一梯队·浙大】季江民小测 (57)", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2021-jjm-quiz?i=0", "exercise")], "must"),
            task("d18-os-mock", "os", "evening", "19:00-22:45", 3.8,
                 "OS 错题复测、重点章模拟与考前整理",
                 "用错题和收藏组一套短卷，补齐纸质 A4 的易混点并装包。",
                 [act_web("OS 错题直刷清零", "https://dou307.github.io/os-exercises/#/queue?mode=wrong&fresh=1", "exercise"), act_web("OS 收藏直刷", "https://dou307.github.io/os-exercises/#/queue?mode=favorites&fresh=1", "exercise"), act_web("OS 模考组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise")], "must", "23:00 熄灯"),
            task("d19-os-chill", "os", "evening", "选刷", 1.0,
                 "OS 回忆卷错题选刷",
                 "有空时复看 23-24 和 24-25 两卷错题。",
                 [act_web("OS 24-25 错题直刷", "https://dou307.github.io/os-exercises/#/zju-practice/zju-2024-final?filter=wrong&i=0", "exercise"), act_local("24-25 OS 回忆卷", "os-exam-2425"), act_local("23-24 OS 回忆卷", "os-exam-2324")], "flex", "选刷", tier="extra", order=1),
            task("d10-os45-408", "os", "evening", "选刷", 3.0,
                 "【二梯队·拓展408】OS 磁盘与文件系统 408（226 题）选刷",
                 "二梯队非重点章 408 拓展池，按需要加练磁盘调度、I/O 和 inode 计算。",
                 [act_web("【二梯队·408】OS Ch11 (40)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=11&bank=408", "exercise"), act_web("【二梯队·408】OS Ch12 (75)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=408", "exercise"), act_web("【二梯队·408】OS Ch13 (46)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=13&bank=408", "exercise"), act_web("【二梯队·408】OS Ch14 (65)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=408", "exercise")], "flex", "408 选刷", tier="extra", order=2),
            task("d06-os6", "os", "evening", "选刷", 2.0,
                 "【二梯队·拓展408】OS Ch12、14、15 补充题",
                 "按薄弱点选做 I/O、文件实现与 VFS 题。",
                 [act_local("Obsidian OS Ch14", "os-obs-14"), act_web("【二梯队·408】OS Ch14 (65)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=14&bank=408", "exercise"), act_web("【二梯队·408】OS Ch12 (75)", "https://dou307.github.io/os-exercises/#/queue?mode=chapter&ch=12&bank=408", "exercise"), act_local("Obsidian OS Ch15", "os-obs-15")], "flex", "选刷", tier="extra", order=3),
        ],
    },
    {
        "date": "2027-01-15",
        "weekday": "周五",
        "phase": "OS 5.0 专属收官",
        "theme": "操作系统统考与 CN Project 交付清单",
        "goal": "完成 OS 统考，核实 CN Project 最终交付材料和负责人。",
        "focus": "A4 定位、易错条件、证件与项目清单",
        "alert": "10:15 到场，带齐三张双面 A4。CN Project 于 01-17 23:59 截止。午休 12:40–13:40，晚餐 18:00–19:00。",
        "tasks": [
            task("d20-os-pre", "os", "morning", "08:00-10:00", 2.0,
                 "OS 考前复盘 · A4 定位与高频错题",
                 "抽查六面索引，回顾五类手算题的易错条件。",
                 [act_local("OS 补天计划", "os-plan")], "must"),
            task("d20-exam-os", "os", "morning", "10:30-12:30", 2.0,
                 "🔥 统考 #6：操作系统（10:30-12:30 · 玉泉 · 5.0 学分）",
                 "全英考试，按需查阅三张双面 A4。",
                 [], "must", "正式考试", buffer="10:15 到场候考 · 12:40 前离场"),
            task("d20-after", "cn", "afternoon", "15:00-15:45", 0.8,
                 "CN Project 盘点与提交节点确认",
                 "整理报告、演示和源码的交付清单，确认 01-17 23:59 截止时间。",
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
        if cur_bytes + b > 75:
            out.append(cur)
            cur = " " + ch
            cur_bytes = 1 + b
        else:
            cur += ch
            cur_bytes += b
    if cur:
        out.append(cur)
    return "\r\n".join(out)


def fmt_dt_utc(date_str: str, hhmm: str) -> str:
    local = datetime.fromisoformat(f"{date_str}T{hhmm}").replace(tzinfo=TZ_BJ)
    return local.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def build_ics(include_private: bool, generated_at: datetime | None = None) -> str:
    dtstamp = (generated_at or datetime.now(TZ_BJ)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//FinalSprint//ZJU 2026-2027 Finals Planner//ZH",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:2026-2027秋冬期末冲刺日历",
        "X-WR-TIMEZONE:Asia/Shanghai",
    ]

    def add_event(uid: str, date_str: str, start: str, end: str, summary: str, desc: str, location: str = "", alarm_min: int | None = 30):
        lines.append("BEGIN:VEVENT")
        lines.append(f"UID:{uid}@final-sprint")
        lines.append(f"DTSTAMP:{dtstamp}")
        lines.append(f"DTSTART:{fmt_dt_utc(date_str, start)}")
        lines.append(f"DTEND:{fmt_dt_utc(date_str, end)}")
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
        "【必到验收】大模型 LDSDT Lab 4 现场验收",
        "携带电脑与演示脚本，完成现场演示并保存验收记录。",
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
        "09:40 到场调试，带齐 PPT、报告和演示环境。",
        location=(PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-0104") or PRIVATE_CLASS_LOCATIONS.get("cls-ldsdt-1231", "玉泉校区")) if include_private else "",
        alarm_min=30,
    )
    mark_occupied("2027-01-04", "10:00", "12:25")
    add_event(
        "transfer-0112",
        "2027-01-12",
        "10:15",
        "12:30",
        "【跨校区转移】玉泉 → 紫金港 + 午餐与 50min 强制午休",
        "10:00 考完计算理论前往紫金港，午餐后 11:40-12:30 午休。",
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
        ("ddl-ldsdt-cn", "2027-01-03", "22:20", "22:50", "【硬DDL提前复查】大模型期末技术报告 & A/B 会话记录6 & 计网 hw6 (23:59 截止)", "确认期末报告 PDF（01-01 已交）与计网 hw6 在学在显示「已交」，核对 A/B 队友会话记录 6 与明日 01-04 验收演示材料。"),
        ("ddl-toc-hw2", "2027-01-09", "16:40", "17:10", "【DDL提前复查】计算理论 HW2 上传确认 (23:59 截止)", "考完毛概后检查本地 12 页 PDF 并上传学在浙大。"),
        ("ddl-cn-proj", "2027-01-17", "20:00", "21:00", "【DDL提前复查】计网期末 Project 提交确认 (23:59 截止)", "确认报告（1000字+）、视频 demo 与源码包全部上传学在浙大。"),
    ]
    for uid, d, s, e, title, desc in ddl_events:
        add_event(uid, d, s, e, title, desc, alarm_min=15)
        mark_occupied(d, s, e)

    # 4. Daily 3-Block Rhythm Kickoffs (Morning / Afternoon / Evening — non-overlapping!)
    slot_meta = {
        "morning": ("08:00", "08:15", "上午"),
        "afternoon": ("13:00", "13:15", "下午"),
        "evening": ("19:00", "19:15", "晚间"),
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
                "\n".join(f"- [{t['time']}] {t['title']}" for t in slot_tasks),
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

    generated_at = datetime.now(TZ_BJ).replace(second=0, microsecond=0)
    schedule_payload = {
        "schemaVersion": 1,
        "generatedAt": generated_at.strftime("%Y-%m-%d %H:%M"),
        "dateRange": {"start": DAYS[0]["date"], "end": DAYS[-1]["date"], "days": len(DAYS)},
        "strategy": {
            "mode": "两阶段推进：01-02~01-05 六科全面均衡打底（拆分大块、杜绝断层）；01-06~01-15 按考期顺序波次冲刺（CV→毛概→CN→TOC+Py→OS）。",
            "rhythm": "先读笔记与精简课件，再直刷第一梯队核心题库与错题复测；第二梯队拓展池按余力选刷。1 月常规晚间最迟 23:20 结束，考前夜最迟 22:50 结束。",
            "ldsdtNote": "12-31 验收 Lab 4 并搭报告骨架，01-01 已完成期末报告 PDF 学在提交，01-03 演练展示 PPT 并核验会话记录 6，01-04 10:00 现场展示。",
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
        private_ics = build_ics(include_private=True, generated_at=generated_at)
        (LOCAL_DIR / "ZJU-2026秋冬期末冲刺日历_含考场座位.ics").write_bytes(private_ics.encode("utf-8"))

    public_ics = build_ics(include_private=False, generated_at=generated_at)
    (DATA_DIR / "finals-2026-public.ics").write_bytes(public_ics.encode("utf-8"))

    print(
        f"OK: Generated schedule ({len(DAYS)} days, {total_tasks} tasks, {schedule_payload['stats']['totalHours']}h), "
        f"{len(LOCAL_RESOURCES)} verified local resources, and public/private .ics calendars."
    )
    print("Subject hours:", subject_hours)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
