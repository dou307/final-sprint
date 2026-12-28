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
    extra = PUBLIC_TASK_STEPS.get(tid, {})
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
            "BN 初衷：改变 Loss Landscape；BP 只算梯度不更新参数",
            "补齐缺页：04a Harris 57 页 + BP 计算图 + Self-Attention/GNN 关系",
            "12-28 L15 划纲定锤：恢复迭代 Lucas-Kanade 三步闭环；Graph Cuts 降非重点；目标检测锁死自然语言 4 点（R-CNN/Fast/Faster、IoU、YOLO 优缺点，不背符号）；桶形/枕形畸变答全透镜形状+光圈相对位置；12-30 L16 续追 Self-Attention 收尾",
        ],
        "exerciseUrl": None,
        "videos": [
            {"tier": "S0", "title": "88322 L15 本届 12-28 官方逐章划重点 + Self-Attention 续讲", "ts": "07:31-76:54 / 77:40-98:11", "url": "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749"},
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
            act_local("CV 考前速查与高频易错清单", "cv-obs-cheat"),
            act_local("零基础因果速通讲义", "cv-causal"),
            act_local("历年真题逐题满分详解 (91题)", "cv-solutions"),
            act_local("期末核心备考指南", "cv-guide"),
            act_local("历年期末回忆卷 (2017-2025)", "cv-exams"),
            act_local("04a Harris 补缺课件", "cv-harris-04a"),
            act_local("16_Self-Attention 课件 (43页)", "cv-self-attn-16"),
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
        "format": "2023版全闭卷（20单选+10多选+3简答+2辨析+2论述；平60%+末40%）",
        "redlines": [
            "辨析首句判对/错，禁写「片面」（0分），对错均展开 4-6 行（警惕三个代表缺项陷阱）",
            "卷面过线约 40 分，冲满绩 85+；简答勿只写15字须稍展开，控时护两道论述均衡写满（单题隐形上限约 14）",
            "A3 左上角必填：任课老师 + 周一6-8节 + 教务名单原序号（非签到号）",
            "12-28 三师互证（赵永帅/陈晓伟/傅夏仙）：客观题全书，主观题聚焦导论/1/2/3/4/6 章 + 党建（民主集中制四个服从）/十五五/长征90周年+建军百年；三大法宝禁混入建国后“巩固国防”；第 5/7/8 章免大题",
            "禁凑习思想、禁喊口号、禁抄题干、禁留白（借用经典原著/课堂讨论得分），信审慎第一直觉勿乱改",
        ],
        "exerciseUrl": "https://study.zjueva.net",
        "videos": [
            {"tier": "本班必听8m", "title": "赵永帅 86025 L12（12-27 本班期末范围、原句与答题策略）", "ts": "74:09-82:17", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807"},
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
            "12-28 陆系群/卜凯双师看过真卷初稿交叉官宣：调整为 70 短英文选择 + 30 填空/计算大题（计算加量、重心在网络层与传输层）；不考实验代码/CLI，首部图卷面提供",
            "新增：SDN（控制/数据分离、OpenFlow，Ch4 题库已补 10 题）；回考：STP 三步选举 & 自适应树",
            "安全必考与不考：必会对称/非对称分类、Public-Key Signature E_B(D_A(P)) 先签后加密次序图、RSA 4 步、CA/TLS；不考 5.6-5.8、Reno +3 MSS、BBR、QUIC/RTP、DES/AES 轮次与 SHA-1 手算步骤",
            "五大陷阱：Nyquist/Shannon 取小(先转dB)、Reno 超时、Jacobson α×旧SRTT、未满窗不+1、IP 1B/4B/8B + 先签名后加密",
            "48h 关键追更：12-29 10:00 高艺 87042 L16（出题主讲总复习）+ 12-30 10:00 韩劲松 87579 L16（本班官宣全课总复习）",
        ],
        "exerciseUrl": "https://dou307.github.io/cn-exercises/",
        "videos": [
            {"tier": "12-28官宣", "title": "陆系群 86282 L15（看过真卷初稿：70选+30大题 + 安全必考 E_B(D_A(P))）", "ts": "03:33-04:15 / 78:16-78:40 / 145:31-149:50", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86282&sub_id=2015130"},
            {"tier": "12-28官宣", "title": "卜凯 86110 L15（真卷体感：短题干单选 + 计算加量 + 考试时间页）", "ts": "148:08-148:25 / 152:20-159:35", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86110&sub_id=2015547"},
            {"tier": "12-28本班", "title": "韩劲松 86013 L15（Project 改录屏 Presentation + 预告周三 87579 L16 总复习）", "ts": "03:06-05:23 / 143:10-148:19", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86013&sub_id=2015298"},
            {"tier": "追更P0", "title": "高艺 87042 L16（12-29 10:00 SDN + 命题人期末总复习）", "ts": "12-29 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87042"},
            {"tier": "追更P0", "title": "韩劲松 87579 L16（12-30 10:00 本班官宣全课程总复习）", "ts": "12-30 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=87579"},
        ],
        "weapons": [
            act_web("CN 练习站 (995全英题·已滤超纲)", "https://dou307.github.io/cn-exercises/", "exercise"),
            act_web("LKJ 核心英文百题 (直达)", "https://dou307.github.io/cn-exercises/#/zju/lkj100", "exercise"),
            act_web("韩劲松 26-27 本班作业 (51题)", "https://dou307.github.io/cn-exercises/#/zju/hjs-hw", "exercise"),
            act_web("浙大历年期末真题库 (57题)", "https://dou307.github.io/cn-exercises/#/zju/zju-past", "exercise"),
            act_web("智云实拍陷阱题 (7题)", "https://dou307.github.io/cn-exercises/#/zju/zju-extra", "exercise"),
            act_web("40题浙大英文仿真模考", "https://dou307.github.io/cn-exercises/#/exam", "exercise"),
            act_local("12-28 四班考情实录 (70选+30大题)", "cn-1228-recap"),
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
            act_local("CN 笔记精简清单与恢复说明", "cn-obs-trim-log"),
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
        "format": "三班统考全英闭卷（末70%+平30%；Ch4+Ch5≥50%；不考P/NP大题）",
        "redlines": [
            "必考 1 道原书定理证明：Lemma 3.4.1 / Thm 5.7.2 / Thm 5.7.4 / 强版 CFL 泵 |vxy|≤n",
            "Ch5 归约禁一句 Rice：首行写类别结论(3-5分)，方向勿反，写非法编码，禁写 if M not halt reject",
            "封闭性计数（并/交/补/连/星）：CFL 3 项、Recursive 5 项、R.E. 4 项",
            "避坑：教材 a^nb^nc^n 全改 d Bug、NFA 取补先确化完整 DFA、无限集勿写可数下标",
            "60p 分类题集跳过超纲页 p.49 与 p.58-59 部分判断（留 p.50）；避开 p.46 漏印上划线、p.37 UTM带1/2互换及 24-25 民间卷 3 处硬错",
            "12-29 追看郑乾 87205 L16（20题模考+讲评）",
        ],
        "exerciseUrl": "https://dou307.github.io/toc-exercises/",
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
            act_web("TOC 练习站 (107真题+速判+18卡)", "https://dou307.github.io/toc-exercises/", "exercise"),
            act_web("TOC 真题客观题库 (107全英题)", "https://dou307.github.io/toc-exercises/#/bank", "exercise"),
            act_web("语言五档速判 & 封闭性盲测", "https://dou307.github.io/toc-exercises/#/classify", "exercise"),
            act_web("原书证明 & Ch5 归约自测卡 (18)", "https://dou307.github.io/toc-exercises/#/cards", "exercise"),
            act_web("20题 30m 分层限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"),
            act_web("TOC 错题与薄弱卡", "https://dou307.github.io/toc-exercises/#/wrong", "exercise"),
            act_local("期末考点与题型速查手册", "toc-handbook"),
            act_local("智云全校精华与回放指南", "toc-zhiyun"),
            act_local("全校名师复习精华 65页 PDF", "toc-65p"),
            act_local("COMP481 归约官方详解", "toc-comp481"),
            act_local("26-27 郑乾 Quiz1-2 40题", "toc-zq-40"),
            act_local("26-27 顾实班 Quiz 1 (10题含答案)", "toc-gs-q1"),
            act_local("17-27 考点分类英文详解 (60页)", "toc-classified-60p"),
            act_local("21-26 历年回忆卷与勘误", "toc-exams"),
            act_local("23-24 朋辈真题精讲 PDF", "toc-peer-2324"),
            act_local("正则语言判断与证明题集", "toc-regular"),
            act_local("顾实 Ch4 补全课件", "toc-gs-ch4"),
            act_local("顾实 Ch5 补全课件", "toc-gs-ch5"),
            act_local("英文原版教材 (可检索)", "toc-textbook"),
            act_local("Obsidian TOC 笔记 (Ch1)", "toc-obs-1"),
            act_local("TOC 笔记精简清单与恢复说明", "toc-obs-trim-log"),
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
        "format": "PTA 机考 120m（PTA 官方敲定：理论 70m 15:29-16:40 + 实验 50m 16:39-17:30；平50%+末50%）",
        "redlines": [
            "01-12 10:00 玉泉 TOC 结束立刻转场紫金港；必带实体身份证/学生证/校园卡（电子卡无效），考前 20m 到紫金港计算中心东门（开考 20m 禁入）",
            "官方 OMS 硬红线：全程勿退 OMS，理论 (15:29-16:40) 结束直接切实验 (16:39-17:30)；理论段严禁开浏览器/Python/AI/通讯（自动截屏取消成绩），实验段 3 题每题必点「提交本题作答」",
            "4 类惯性坑：禁 i++、str 不可变、sort()/update()→None、print 默认空格、ch.isdigit()、混合键排序与进制转换特判 0",
            "12-28 官方《考试须知》实锤删节表：理论 70m/70分（1-8章除 2.7/6.7.2/7.3/7.4/8.3/8.4/8.5）；实验 50m/30分（1-6章除 2.7/6.7.2，基础求和/中等综合/较难综合）；12-29 追沈睿 L16 阶段测四讲评",
            "PTA 调试：复制样例看空格、print(dir())/help()、exit(0)/exit(1)、函数题只交 def",
        ],
        "exerciseUrl": "https://dou307.github.io/py-exercises/",
        "videos": [
            {"tier": "12-28官宣", "title": "李峰 85923 L15（官方4页《考试须知》+删节表+综合复习）", "ts": "16:58-22:31 / 78:27-82:55", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85923&sub_id=2015494"},
            {"tier": "12-28官宣", "title": "郑阳明 85920 L15（考试须知与 OMS 考场全流程）", "ts": "40:16-45:35", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85920&sub_id=2015491"},
            {"tier": "12-28补充", "title": "孟炳泉 85922 L15（实验复习与进制转换特判 0）", "ts": "75:18-75:36 / 98:13-98:18", "url": "https://classroom.zju.edu.cn/livingroom?course_id=85922&sub_id=2015493"},
            {"tier": "追更P0", "title": "沈睿 86924 L16（12-29 期末总复习 + 阶段测四讲评）", "ts": "12-29 开课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86924"},
        ],
        "weapons": [
            act_web("Python 练习站 (500题·366理论+134编程)", "https://dou307.github.io/py-exercises/", "exercise"),
            act_web("沈睿历年阶段测四·理论 (42)", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"),
            act_web("沈睿历年阶段测四·实验 (5)", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"),
            act_web("70分理论全真仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"),
            act_web("50分钟3题实验全真仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise"),
            act_web("本人历史错题专攻", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"),
            act_local("考前速查与高频易错清单", "py-obs-cheat"),
            act_local("期末30分编程高频模板速查", "py-templates"),
            act_local("考情考纲全解", "py-guide"),
            act_local("26-27 官方考试须知·理论删节页", "py-notice-p1"),
            act_local("26-27 官方考试须知·实验范围页", "py-notice-p2"),
            act_local("智云多师字幕考情索引", "py-zhiyun-idx"),
            act_local("沈睿历年阶段测四全汇总", "py-s4"),
            act_local("mbq 29页理论笔记 PDF", "py-mbq-29p"),
            act_local("Python 笔记精简清单与恢复说明", "py-obs-trim-log"),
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
        "format": "全英半开卷（3 张双面 A4；末50%+实30%+机10%+平10%）",
        "redlines": [
            "Lab 0-6 与上机考已完成；考前享 01-12 晚~01-15 早 2.5 天专属期",
            "不考 Monitor/CV；A4 必抄 Bounded Buffer、Readers-Writers 信号量与死锁 4 要素",
            "12-24 强化：页面置换初始缺页、变参两级/混合 inode、磁盘四算法必考≥1题、RAID/swap",
            "刷题闭环：浙大 282 题（6 套含 26-27 复习精选 23 题）全清 + 王道去重新题 ≥430 道",
            "01-14 下午双面打印 3 张 A4（≥7.5pt 三栏）并做 3-5 秒纸面检索压测",
        ],
        "exerciseUrl": "https://dou307.github.io/os-exercises/",
        "videos": [
            {"tier": "追更", "title": "伍赛 86634 L30（12-29 期末复习课）", "ts": "12-29 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634"},
            {"tier": "追更", "title": "伍赛 86634 L31（01-04 最后总复习课）", "ts": "01-04 课后", "url": "https://classroom.zju.edu.cn/livingroom?course_id=86634"},
        ],
        "weapons": [
            act_web("OS 练习站 (1037全英题)", "https://dou307.github.io/os-exercises/", "exercise"),
            act_web("浙大真题与作业专区 (282题/6套)", "https://dou307.github.io/os-exercises/#/zju", "exercise"),
            act_web("26-27 复习课件与薄弱精选 (23题)", "https://dou307.github.io/os-exercises/#/zju/zju-2026-focus-drill", "exercise"),
            act_web("模考与随机组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise"),
            act_local("OS 补天计划与A4六面蓝图", "os-plan"),
            act_local("24-25 OS 回忆卷带答案 PDF", "os-exam-2425"),
            act_local("23-24 OS 回忆卷 7图 PDF", "os-exam-2324"),
            act_local("2016-2026 历年回忆卷汇编", "os-exams-all"),
            act_local("3张A4底板目录 (THiNK/NoughtQ)", "os-a4-dir"),
            act_local("伍赛复习 PPT (Ch1-5)", "os-review-1-5"),
            act_local("伍赛复习 PPT (Ch6-9)", "os-review-6-9"),
            act_local("Obsidian OS 笔记 (Ch1)", "os-obs-1"),
            act_local("OS 笔记精简清单与恢复说明", "os-obs-trim-log"),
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
        "format": "无统考；C 同学提交期末报告 PDF（预留 6h 占位，12-31 课后按进度调整）",
        "redlines": [
            "12-31 10:00-12:25 必到点名，确认 A/B 队友进度",
            "01-03 23:59 截止，目标 01-02 晚定稿交学在浙大",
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
    {"id": "ms-mg-1227", "date": "2026-12-27", "time": "13:25", "subject": "mg", "type": "class", "title": "毛概调课（必到）", "detail": "玉泉教四（教室见钉钉群），记主观题范围与教务原序号"},
    {"id": "ms-py-hw10", "date": "2026-12-27", "time": "23:00", "subject": "py", "type": "ddl", "title": "Python PTA 练习 10 截止", "detail": "已出分：11/11 AC，50/50 满分（wrong: 0）"},
    {"id": "ms-cn-lab6", "date": "2026-12-27", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网 Lab 6 截止", "detail": "确认学在浙大已上传"},
    {"id": "ms-cv-1228", "date": "2026-12-28", "time": "17:50", "subject": "cv", "type": "update", "title": "CV L15 划考纲", "detail": "核对检测/分割/Self-Attention 边界"},
    {"id": "ms-multi-1229", "date": "2026-12-29", "time": "18:00", "subject": "toc", "type": "update", "title": "四科末课追更", "detail": "高艺 CN L16 / 郑乾 TOC 20题 / 沈睿 Py L16 / 伍赛 OS L30"},
    {"id": "ms-ldsdt-1231", "date": "2026-12-31", "time": "10:00", "subject": "ldsdt", "type": "class", "title": "LDSDT 点名课（必到）", "detail": "10:00-12:25，对齐 A/B 进度后调 6h 占位"},
    {"id": "ms-bs-1231", "date": "2026-12-31", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "B/S 性能实验截止", "detail": "检查本地 perf-lab 归档包并上传学在浙大"},
    {"id": "ms-ldsdt-ddl", "date": "2027-01-03", "time": "23:59", "subject": "ldsdt", "type": "ddl", "title": "LDSDT 期末报告 PDF 截止", "detail": "C 同学上传学在浙大（目标 01-02 晚定稿）"},
    {"id": "ms-cn-hw6", "date": "2027-01-03", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网 hw6 截止", "detail": "核验 hw6（含 Q6 8.704 kbps）已上传"},
    {"id": "ms-rev-0104", "date": "2027-01-04", "time": "16:00", "subject": "os", "type": "update", "title": "OS L31 & 毛概末课", "detail": "元旦补周四课；更新 OS A4 V1 与毛概范围"},
    {"id": "ms-exam-cv", "date": "2027-01-08", "time": "14:00", "subject": "cv", "type": "exam", "title": "统考 #1：计算机视觉", "detail": "14:00-16:00 玉泉 · 闭卷全主观"},
    {"id": "ms-exam-mg", "date": "2027-01-09", "time": "14:00", "subject": "mg", "type": "exam", "title": "统考 #2：毛概", "detail": "14:00-16:00 玉泉 · 带原序号，辨析禁「片面」"},
    {"id": "ms-toc-hw2", "date": "2027-01-09", "time": "23:59", "subject": "toc", "type": "ddl", "title": "计算理论 HW2 截止", "detail": "本地 12 页 PDF，考完毛概上传学在浙大"},
    {"id": "ms-exam-cn", "date": "2027-01-11", "time": "10:30", "subject": "cn", "type": "exam", "title": "统考 #3：计算机网络", "detail": "10:30-12:30 玉泉 · 全英闭卷无计算器"},
    {"id": "ms-exam-toc", "date": "2027-01-12", "time": "08:00", "subject": "toc", "type": "exam", "title": "统考 #4：计算理论", "detail": "08:00-10:00 玉泉 · 考完立刻去紫金港"},
    {"id": "ms-exam-py", "date": "2027-01-12", "time": "15:30", "subject": "py", "type": "exam", "title": "统考 #5：Python", "detail": "15:30-17:30 紫金港 · PTA 确认理论 70m (15:29-16:40) + 实验 50m (16:39-17:30)"},
    {"id": "ms-exam-os", "date": "2027-01-15", "time": "10:30", "subject": "os", "type": "exam", "title": "统考 #6：操作系统", "detail": "10:30-12:30 玉泉 · 带 3 张双面 A4"},
    {"id": "ms-cn-proj", "date": "2027-01-17", "time": "23:59", "subject": "cn", "type": "ddl", "title": "计网期末 Project 截止", "detail": "1000字+报告、demo 视频与源码包"},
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
        "theme": "CN Ch1-2 + 毛概必到调课 + CV 破冰 + OS Ch1-2",
        "alert": "13:25 毛概调课必到（玉泉教四，教室见钉钉群）；晚核验 Python 练习 10 (23:00) & 计网 Lab 6 (23:59)。",
        "tasks": [
            task("d01-cn1", "cn", "morning", "08:00-09:00", 1.0,
                 "CN 考情红线 + Ch1 概述",
                 "读智云考情汇总与 Obsidian Ch1；刷 cn-exercises Ch1。",
                 [act_local("智云考情汇总", "cn-zhiyun"), act_local("Obsidian CN Ch1", "cn-obs-1"), act_web("CN Ch1 刷题", "https://dou307.github.io/cn-exercises/#/ch/1", "exercise")], "must"),
            task("d01-cn2", "cn", "morning", "09:10-12:00", 2.8,
                 "CN Ch2 物理层 + 刷清 Ch2",
                 "精读 Obsidian Ch2（Nyquist/Shannon 取小、dB 换算、编码调制、PCM/T1/E1）；刷通 Ch2。",
                 [act_local("Obsidian CN Ch2", "cn-obs-2"), act_web("CN Ch2 刷题", "https://dou307.github.io/cn-exercises/#/ch/2", "exercise")], "core"),
            task("d01-mg-cls", "mg", "afternoon", "13:15-16:00", 2.5,
                 "【必到】毛概赵永帅班调课",
                 "记主观题精确范围、本人教务名单原序号、确认平时分结算。",
                 [act_zy("本班智云留档", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "13:25"), act_local("毛概智云考情", "mg-zhiyun")], "must", "刚需到课"),
            task("d01-cv1", "cv", "afternoon", "16:20-18:10", 1.8,
                 "CV 破冰：S1 复习课 + 主线一 1-3 站",
                 "1.5x 看 75059 L14 S1；结合 Obsidian CV Ch1-3 图文笔记与速通讲义掌握连通域/卷积/Canny/Hough。",
                 [act_zy("S1 潘纲L14复习", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1815199", "07:00-64:00"), act_local("Obsidian CV 总目录", "cv-obs-index"), act_local("Obsidian CV Ch1", "cv-obs-1"), act_local("Obsidian CV Ch2", "cv-obs-2"), act_local("Obsidian CV Ch3", "cv-obs-3"), act_local("零基础速通讲义", "cv-causal")], "must"),
            task("d01-os1", "os", "evening", "19:00-21:00", 2.0,
                 "OS Ch1-2(+2.1) 笔记 + 36 题",
                 "速览 Obsidian Ch1-2；刷浙大 Ch1-2(+2.1) 16 题 + 王道 Ch1-2 20 题（含 Ch1 多空 1）。",
                 [act_local("Obsidian OS Ch1", "os-obs-1"), act_local("Obsidian OS Ch2", "os-obs-2"), act_web("OS Ch1 刷题", "https://dou307.github.io/os-exercises/#/ch/1", "exercise"), act_web("OS Ch2 刷题", "https://dou307.github.io/os-exercises/#/ch/2", "exercise")], "core"),
            task("d01-mg1", "mg", "evening", "21:10-22:40", 1.5,
                 "毛概阅卷红线 + 选择题导论/1-2章",
                 "对照赵永帅 12-27 期末范围与 8m 指导回放 + 《04 智云精华》；背《01 选择题必背》导论与 1-2 章（标出教材 P3 与 P17 确定性原句）。",
                 [act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227"), act_zy("赵永帅本班8m指导", "https://classroom.zju.edu.cn/livingroom?course_id=86025&sub_id=2076807", "74:09-82:17"), act_local("04 智云精华整合", "mg-zhiyun"), act_local("01 选择题必背", "mg-choice")], "core"),
            task("d01-ddl", "cn", "evening", "22:45-23:45", 0.5,
                 "DDL 核验：Python 练习 10 & 计网 Lab 6",
                 "Python PTA 练习 10 已 21:33 实时核验 11/11 全交（风险解除）；核查学在浙大计网 Lab 6 已交。",
                 [act_web("Python 练习10", "https://dou307.github.io/py-exercises/#/source/s16", "exercise")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2026-12-28",
        "weekday": "周一",
        "phase": "黄金夯实期",
        "theme": "CN Ch3 + CV 主线一收官 & 同步考纲 + OS Ch3-4 + Py 补章",
        "alert": "追更：16:15 CV L15 划考纲（课后同步）；陈晓伟毛概复习课上线。",
        "tasks": [
            task("d02-cn3", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch3 数据链路层（含 STP & 自适应树）",
                 "精读 Ch3：成帧/CRC/海明、GBN/SR(RTT+2T_frame)、CSMA/CD、802.11 RTS/CTS、VLAN、STP 三步选举、自适应树；刷通 Ch3。",
                 [act_local("Obsidian CN Ch3", "cn-obs-3"), act_local("许海涛 L16 STP补漏", "cn-xht-l16"), act_web("CN Ch3 刷题", "https://dou307.github.io/cn-exercises/#/ch/3", "exercise")], "must"),
            task("d02-cv2", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线一收官：Harris + SIFT + RANSAC + 金字塔",
                 "看 S3 配 04a 补缺；读 Obsidian CV Ch4-5 图文笔记与讲义 4-6 站；默写 Harris M 推导与 RANSAC 概率公式；刷真题对 05 详解。",
                 [act_zy("S3 本届L04 Harris", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=1997451", "67:25-96:00"), act_local("Obsidian CV Ch4 Harris/SIFT", "cv-obs-4"), act_local("Obsidian CV Ch5 拼接/RANSAC", "cv-obs-5"), act_local("04a Harris 补缺课件", "cv-harris-04a"), act_local("零基础速通讲义", "cv-causal"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d02-os2", "os", "evening", "19:00-21:00", 2.0,
                 "OS Ch3 进程 + Ch4 线程（59 题）",
                 "读已精简定稿 Obsidian OS Ch3-4（189 图零丢失）；刷浙大 Ch3-4 全 34 题 + 王道 Ch3(15含多空2)+Ch4(10)（线上已升级至 ?v=20261228-2 / 1037 题，89 题按需显示浙大口径提醒、306 笔记锚点同步、按章视角零跨章标题且 282 浙大题已逐题复核归章）。",
                 [act_local("Obsidian OS Ch3", "os-obs-3"), act_local("Obsidian OS Ch4", "os-obs-4"), act_web("OS Ch3 刷题", "https://dou307.github.io/os-exercises/#/ch/3", "exercise"), act_web("OS Ch4 刷题", "https://dou307.github.io/os-exercises/#/ch/4", "exercise")], "core"),
            task("d02-py1", "py", "evening", "21:10-22:40", 1.5,
                 "Python 补章：Ch6 函数 + Ch7 文件异常 + Ch8 OOP",
                 "读已精简定稿 Obsidian Ch6-8（2,882→2,799 行，0 断链）与易错清单：可变默认参数、r/w/a/with open、try-except-else-finally、__init__/self、冒泡/选择/二分；练习站已升级至 500 题（34 题归正、第 7-8 章 0 编程题、22 题按需显示浙大口径提醒）。",
                 [act_local("Obsidian Py Ch6", "py-obs-6"), act_local("Obsidian Py Ch7", "py-obs-7"), act_local("Obsidian Py Ch8", "py-obs-8"), act_local("Py 高频易错清单", "py-obs-cheat")], "core"),
            task("d02-sync", "cv", "evening", "22:45-23:55", 1.1,
                 "追更 CV L15 考纲 + 毛概选择 3-4 章",
                 "L15 划纲已自动同步至指南与 Obsidian 10 章笔记（恢复迭代 LK、Graph Cuts 降非重点、目标检测定性 4 点、桶形畸变光圈成因）；30m 按需跳看 S0 88322 L15 重点分段并速览 16 号 Self-Attention 课件；40m 背《01 选择题必背》3-4 章。",
                 [act_zy("S0 本届L15划纲", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "07:31-76:54"), act_local("16_Self-Attention 课件", "cv-self-attn-16"), act_local("Obsidian CV 总目录", "cv-obs-index"), act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("CV 核心备考指南", "cv-guide"), act_local("毛概 01 选择题必背", "mg-choice"), act_local("陈晓伟 12-28 全题型样卷 (6页)", "mg-cxw-1228"), act_zy("陈晓伟 86411 午班回放", "https://classroom.zju.edu.cn/livingroom?course_id=86411&sub_id=2015680", "03:59-12:00")], "core", "追更节点"),
        ],
    },
    {
        "date": "2026-12-29",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "CN Ch4 + CV 主线二三维几何 + 四科末课追更",
        "alert": "追更日：高艺 CN L16 (SDN)、郑乾 TOC L16 (20题)、沈睿 Py L16 (删节表)、伍赛 OS L30。",
        "tasks": [
            task("d03-cn4", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch4 网络层（30分大题核心 · 跳过 5.6/5.7/5.8）",
                 "双师官宣今年 30 分填空/计算大题加量且重心在网络层与传输层！精读 Obsidian Ch4：CIDR/VLSM、最长前缀、IPv4 1B/4B/8B 分片手算、NAT、ICMP、RIP/OSPF/BGP 热土豆、RPF、IPv6 与 SDN；刷通 Ch4（含新增 SDN 10 题）。",
                 [act_local("Obsidian CN Ch4", "cn-obs-4"), act_web("CN Ch4 刷题 (含SDN)", "https://dou307.github.io/cn-exercises/#/ch/4", "exercise"), act_local("12-28 考情实录", "cn-1228-recap")], "must"),
            task("d03-cv3", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线二：成像几何 + 张正友 + 双目/结构光/ICP",
                 "读 Obsidian CV Ch7-8 图文笔记与主线二；手画 4 图（景深、FOV、双目/Common FOV、结构光 bf/(f cot θ - x')）；练齐次投影与 s.t. K>1；看 A4/A6 补难点。",
                 [act_local("Obsidian CV Ch7 成像/标定", "cv-obs-7"), act_local("Obsidian CV Ch8 双目/结构光", "cv-obs-8"), act_local("零基础速通讲义", "cv-causal"), act_zy("A4 张正友标定", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1810822", "75:00-96:00"), act_zy("A6 结构光官方图", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1813959", "15:00-45:00"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d03-os3", "os", "evening", "18:50-21:00", 2.1,
                 "OS Ch5 复盘 + Ch6-7 信号量 + Ch8 死锁（60 题）",
                 "读 Ch6-8（跳 Monitor/CV；背 Bounded Buffer/R-W 模板与银行家）；刷浙大 Ch5(15)+Ch6-8(15) + 王道 Ch5/6-7/8 各 10（含 Ch5 多空 1）。",
                 [act_local("Obsidian OS Ch6", "os-obs-6"), act_local("Obsidian OS Ch7", "os-obs-7"), act_local("Obsidian OS Ch8", "os-obs-8"), act_web("OS Ch6 刷题", "https://dou307.github.io/os-exercises/#/ch/6", "exercise"), act_web("OS Ch8 刷题", "https://dou307.github.io/os-exercises/#/ch/8", "exercise")], "core"),
            task("d03-py2", "py", "evening", "21:10-22:45", 1.6,
                 "Python 沈睿阶段测四（42 理论 + 5 实验）",
                 "刷阶段测四理论 42 题（含 5 道 8/9 选 3）与实验 5 题（统计选课人数两届连考）；核对 L16 删节表。",
                 [act_web("阶段测四·理论 42题", "https://dou307.github.io/py-exercises/#/source/cc98_sr_s4_theory", "exercise"), act_web("阶段测四·实验 5题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_sr_s4", "exercise"), act_zy("沈睿 L16 删节表", "https://classroom.zju.edu.cn/livingroom?course_id=86924", "12-29回放")], "core"),
            task("d03-zy", "cn", "evening", "22:50-24:00", 1.1,
                 "追更：高艺 CN L16 (SDN) & 伍赛 OS L30",
                 "2x 速览高艺 87042 L16（出题主讲总复习 + SDN 考法）与伍赛 OS L30 重点，并留意明日 12-30 韩劲松 87579 L16 本班总复习。",
                 [act_zy("高艺 CN L16", "https://classroom.zju.edu.cn/livingroom?course_id=87042", "12-29回放"), act_zy("伍赛 OS L30", "https://classroom.zju.edu.cn/livingroom?course_id=86634", "12-29回放"), act_local("12-28 CN 考情实录", "cn-1228-recap")], "must", "追更节点"),
        ],
    },
    {
        "date": "2026-12-30",
        "weekday": "周三",
        "phase": "黄金夯实期",
        "theme": "CN Ch5 传输层 + CV 光流/分割/PCA + OS Ch9-10 + 毛概肖1000",
        "alert": None,
        "tasks": [
            task("d04-cn5", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch5 传输层（30分大题核心 · 跳过 +3 MSS 与 BBR）",
                 "30 分计算大题另一核心章！精读 Ch5：UDP 伪首部、TCP 11 状态、seq/ack 口诀、Jacobson α×旧SRTT、未满窗不+1、Reno 锯齿、Nagle/SWS；刷通 Ch5；晚间巡检同步韩劲松 87579 L16 总复习。",
                 [act_local("Obsidian CN Ch5", "cn-obs-5"), act_web("CN Ch5 刷题", "https://dou307.github.io/cn-exercises/#/ch/5", "exercise")], "must"),
            task("d04-cv4", "cv", "afternoon", "13:00-17:30", 4.3,
                 "CV 主线三（光流/分割）+ PCA/Eigenface/BoW",
                 "读已同步 L15 划纲的 Obsidian CV Ch9 & Ch6（恢复迭代 LK 三步闭环；Graph Cuts 降非重点，聚焦 K-means/Mean Shift；PCA 重点推第一个主成分、第二个了解）；看 A7 光流 + S7 分割；刷对应真题。",
                 [act_local("Obsidian CV Ch9 光流/分割", "cv-obs-9"), act_local("Obsidian CV Ch6 PCA/识别", "cv-obs-6"), act_local("零基础速通讲义", "cv-causal"), act_zy("A7 本届光流", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2005406", "79:34-98:23"), act_zy("S7 夏班分割串联", "https://classroom.zju.edu.cn/livingroom?course_id=70439&sub_id=1519115", "00:10-22:48"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d04-os4", "os", "evening", "19:00-21:15", 2.2,
                 "OS Ch9 复盘 + Ch10 虚存（60 题）",
                 "读 Ch10（初始填满缺页、COW 双口径、Belady、抖动）；刷浙大 Ch9(20)+Ch10(10) + 王道 Ch9(15含多空1)+Ch10(15)。",
                 [act_local("Obsidian OS Ch9", "os-obs-9"), act_local("Obsidian OS Ch10", "os-obs-10"), act_web("OS Ch9 刷题", "https://dou307.github.io/os-exercises/#/ch/9", "exercise"), act_web("OS Ch10 刷题", "https://dou307.github.io/os-exercises/#/ch/10", "exercise")], "core"),
            task("d04-mg2", "mg", "evening", "21:25-23:55", 2.4,
                 "毛概选择 5-8 章 + 肖 1000 毛概 1-150 题",
                 "背《01 选择题必背》5-8 章（第 5 章免大题但含邓江胡总论、选择题权重极高）+ 高永第七章精选 + 10 大坑；刷肖 1000 毛概 1-150 题。",
                 [act_local("高永第七章客观题精选 (3页)", "mg-gy-ch7"), act_local("01 选择题必背", "mg-choice"), act_web("校内思政刷题器", "https://study.zjueva.net", "exercise")], "core"),
        ],
    },
    {
        "date": "2026-12-31",
        "weekday": "周四",
        "phase": "黄金夯实期",
        "theme": "LDSDT 点名课 + TOC Ch1-2 + OS Ch11/13 + Python 错题",
        "alert": "10:00-12:25 LDSDT 必到点名（对齐队友后调 6h 占位）；23:59 B/S 性能实验截止。",
        "tasks": [
            task("d05-toc0", "toc", "morning", "08:00-09:40", 1.6,
                 "TOC 考纲红线 + Ch1 集合/关系/可数性",
                 "读速查手册红线与勘误榜；读已精简定稿 Obsidian Ch1（5 章 3,249→2,871 行、51 图零丢失）；刷 toc-exercises 全英客观题与郑乾 Quiz1 基础题。",
                 [act_local("TOC 考点速查手册", "toc-handbook"), act_local("Obsidian TOC Ch1", "toc-obs-1"), act_local("26-27 郑乾 Quiz1-2", "toc-zq-40")], "core"),
            task("d05-ldsdt-cls", "ldsdt", "morning", "09:50-12:30", 2.5,
                 "【必到】LDSDT 点名课 + 对齐队友进度",
                 "签到；确认 A/B 队友代码与实验日志交付时间，决定 01-01/01-02 的 6h 占位增减。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "must", "刚需到课"),
            task("d05-toc2", "toc", "afternoon", "13:15-17:30", 4.2,
                 "TOC Ch2 自动机与正则语言",
                 "读 Ch2（子集构造含空集死态、Myhill-Nerode、RE 互转、正则泵引理、封闭性）；在线刷 toc-exercises Ch2 真题与顾实 Quiz1 + 60p 分类题集 + 金小刚 L08 6 陷阱。",
                 [act_web("TOC 真题库 (Ch2)", "https://dou307.github.io/toc-exercises/#/bank", "exercise"), act_local("Obsidian TOC Ch2", "toc-obs-2"), act_local("26-27 顾实 Quiz1", "toc-gs-q1"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_local("正则语言专题题集", "toc-regular"), act_local("24-25 金小刚期中卷", "toc-jxg-mid"), act_zy("金小刚 L08 期中诊断", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1399964", "52:00-70:51")], "must"),
            task("d05-os5", "os", "evening", "19:00-20:45", 1.7,
                 "OS Ch11 磁盘调度(必考) + Ch13 文件接口（40 题）",
                 "读 Ch11（SCAN/LOOK/C-SCAN/C-LOOK、多盘面、RAID 0-6/swap）+ Ch13；刷浙大 Ch11(5)+Ch13(10)+Ch14(10) 与王道 Ch11(10)+Ch13(5)。",
                 [act_local("Obsidian OS Ch11", "os-obs-11"), act_local("Obsidian OS Ch13", "os-obs-13"), act_web("OS Ch11 刷题", "https://dou307.github.io/os-exercises/#/ch/11", "exercise"), act_web("OS Ch13 刷题", "https://dou307.github.io/os-exercises/#/ch/13", "exercise")], "core"),
            task("d05-py3", "py", "evening", "20:55-22:50", 1.9,
                 "Python 错题清零 + 23-24 理论卷 & 平行班题库",
                 "清本人历史错题（7 处惯性坑）；刷 23-24 理论卷(20题)与 25-26 平行班题库。",
                 [act_web("本人历史错题", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_web("23-24 理论期末卷", "https://dou307.github.io/py-exercises/#/source/cc98_2324_final", "exercise"), act_web("25-26 平行班理论", "https://dou307.github.io/py-exercises/#/source/cc98_2526_parallel", "exercise")], "core"),
            task("d05-bs-ddl", "ldsdt", "evening", "22:55-23:45", 0.5,
                 "DDL 核验：B/S 性能对比作业（23:59 截止）",
                 "核查 perf-lab 归档包与报告并上传学在浙大，确认「已交」。",
                 [act_local("打开 BS perf-lab 目录", "bs-perf-dir")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2027-01-01",
        "weekday": "周五",
        "phase": "黄金夯实期",
        "theme": "CN Ch6-7/SDN 收尾 + CV 深度/BP/Attention + LDSDT 2h + OS 全书首轮",
        "alert": None,
        "tasks": [
            task("d06-cn67", "cn", "morning", "08:00-12:00", 4.0,
                 "CN Ch6 应用层 + Ch7 安全 + SDN",
                 "读 Ch6（DNS/HTTP/SMTP/Base64）+ Ch7 + 韩劲松 50 页（必拿对称/非对称分类、Public-Key Signature 先签后加密次序图 E_B(D_A(P))、RSA 4步、Challenge-Response/CA/TLS；跳过 DES/AES 轮次与 SHA-1 细节）+ SDN；刷通 Ch6 & Ch7。",
                 [act_local("Obsidian CN Ch6", "cn-obs-6"), act_local("Obsidian CN Ch7", "cn-obs-7"), act_local("韩劲松第8章50页", "cn-sec-50p"), act_web("CN Ch6 刷题", "https://dou307.github.io/cn-exercises/#/ch/6", "exercise"), act_web("CN Ch7 刷题", "https://dou307.github.io/cn-exercises/#/ch/7", "exercise")], "must"),
            task("d06-cv5", "cv", "afternoon", "13:00-16:00", 3.0,
                 "CV 主线四收官：BP 手算 + CNN 参数 + Training Tips + Self-Attention",
                 "读已同步 L15 的 Obsidian CV Ch10 与 16 号 Self-Attention 课件（目标检测锁死自然语言 4 点不背符号；CNN 练 0-255 像素+stride/padding 手算；Self-Attention 矩阵式）；看 S6、S0 L15 续讲与 S4/S5。",
                 [act_local("Obsidian CV Ch10 深度/Attention", "cv-obs-10"), act_local("16_Self-Attention 课件", "cv-self-attn-16"), act_zy("S0 L15 Self-Attention", "https://classroom.zju.edu.cn/livingroom?course_id=88322&sub_id=2015749", "77:40-98:11"), act_zy("S6 BP计算图两原题", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1807568", "36:00-57:00"), act_zy("S4/S5 Attention+BN", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "10:00-62:00"), act_local("零基础速通讲义", "cv-causal")], "must"),
            task("d06-ldsdt1", "ldsdt", "afternoon", "16:10-18:10", 2.0,
                 "【占位 2/6h】LDSDT 报告骨架与数据汇集",
                 "按模板搭报告结构，汇总 A/B 队友日志与图表。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d06-os6", "os", "evening", "19:00-21:30", 2.5,
                 "OS Ch14 变参 inode + Ch15 + Ch12 I/O（60 题）",
                 "读 Ch14/15/12（变参两级/混合索引算最大文件与 I/O）；刷浙大 Ch14(4)+Ch15(3)+Ch12(2)+Ch6-8(21)=30 + 王道 Ch14(15)+Ch12(15)。",
                 [act_local("Obsidian OS Ch14", "os-obs-14"), act_local("Obsidian OS Ch15", "os-obs-15"), act_local("Obsidian OS Ch12", "os-obs-12"), act_web("OS Ch14 刷题", "https://dou307.github.io/os-exercises/#/ch/14", "exercise"), act_web("OS Ch12 刷题", "https://dou307.github.io/os-exercises/#/ch/12", "exercise")], "must"),
            task("d06-cv-qa", "cv", "evening", "21:40-23:45", 2.0,
                 "CV 推导验收：S2 答疑 + 2017/2019 真题",
                 "看 S2（79:00-106:00）核对推导；对照考前速查清单做 2017-2019 真题对 05 详解。",
                 [act_zy("S2 潘纲推导答疑", "https://classroom.zju.edu.cn/livingroom?course_id=75059&sub_id=1819046", "79:00-106:00"), act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "core"),
        ],
    },
    {
        "date": "2027-01-02",
        "weekday": "周六",
        "phase": "黄金夯实期",
        "theme": "TOC Ch3 + LDSDT 报告定稿 (6/6h) + OS 浙大203题清零 + 毛概肖1000收尾",
        "alert": None,
        "tasks": [
            task("d07-toc3", "toc", "morning", "08:00-12:00", 4.0,
                 "TOC Ch3 CFL + PDA + 强版泵引理 (|vxy|≤n)",
                 "读 Ch3 + 顾实补页（看 L11 03:40-14:48）；用自测卡手写 Lemma 3.4.1 与强版泵；在线刷 Ch3 真题、顾实 Quiz 1 与郑乾 40 题。",
                 [act_web("TOC 真题库 (Ch3)", "https://dou307.github.io/toc-exercises/#/bank", "exercise"), act_web("证明自测卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch3", "toc-obs-3"), act_local("顾实 Ch3 强版泵补页", "toc-gs-ch3"), act_local("26-27 顾实 Quiz1 (10题)", "toc-gs-q1"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_zy("顾实 L11 强版泵引理", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=2000100", "03:40-14:48"), act_local("26-27 郑乾 40题", "toc-zq-40")], "must"),
            task("d07-ldsdt2", "ldsdt", "afternoon", "13:00-17:00", 4.0,
                 "【占位 6/6h】LDSDT 报告定稿导出 PDF",
                 "完成撰稿、结果表、校对并导出 PDF；交 C 同学核验上传（DDL 01-03 23:59）。",
                 [act_local("LDSDT 项目目录", "ldsdt-dir")], "flex", "弹性占位"),
            task("d07-os7", "os", "evening", "18:50-21:20", 2.5,
                 "OS 浙大 203 题清零 + 王道 22 题 + 23-24 卷",
                 "清浙大余 38 题（Ch1-2 10 + Ch5 10 + Ch6-8 7 + Ch10 11）+ 王道新题 22 题；精读 23-24 7 图卷。",
                 [act_web("OS 浙大专区", "https://dou307.github.io/os-exercises/#/zju", "exercise"), act_local("23-24 OS 7图回忆卷", "os-exam-2324")], "must"),
            task("d07-mg3", "mg", "evening", "21:30-23:55", 2.4,
                 "毛概肖 1000 151-300 题 + 第 2/3 章简答与辨析 1-12",
                 "刷完肖 1000 毛概 151-300 题；背《02 主观题必背》第 2-3 章简答与辨析 1-12。",
                 [act_web("校内思政刷题器", "https://study.zjueva.net", "exercise"), act_local("02 主观题高频必背", "mg-essay")], "core"),
        ],
    },
    {
        "date": "2027-01-03",
        "weekday": "周日",
        "phase": "黄金夯实期",
        "theme": "CN LKJ100 + TOC Ch4 + OS A4 V1 + Py 编程专题",
        "alert": "23:59 硬 DDL：LDSDT 期末报告 PDF & 计网 hw6（21:30 前上传复查）。",
        "tasks": [
            task("d08-cn-lkj", "cn", "morning", "08:00-12:00", 4.0,
                 "CN LKJ 核心英文百题 (100 题) 全通",
                 "刷 cn-exercises LKJ100，卡题对 TH讠NK 162 批注 PDF 记术语；核对韩劲松班 hw6。",
                 [act_web("CN LKJ100 在线刷", "https://dou307.github.io/cn-exercises/#/zju/lkj100", "exercise"), act_local("LKJ100 批注解析PDF", "cn-lkj100"), act_local("韩劲松班 hw1-6", "cn-hjs-hw")], "must"),
            task("d08-toc4", "toc", "afternoon", "13:00-17:30", 4.3,
                 "TOC Ch4 图灵机 + UTM + 原始/μ-递归",
                 "读已精简定稿 Obsidian Ch4（已移出不考 RAM 汇编与逐位公式，并按 Lewis P238-239 补齐 μ-递归最小化严谨辨析）+ 顾实补全；看金小刚 L15；在线刷 Ch4 真题与机制自测卡（按 Lewis 5.2 三带 UTM 规范，避 p.37 互换勘误）+ 练格局/a^nb^nc^n Bug/递归对角线。",
                 [act_web("TOC 真题库 (Ch4)", "https://dou307.github.io/toc-exercises/#/bank", "exercise"), act_web("UTM/NTM 自测卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch4", "toc-obs-4"), act_local("顾实 Ch4 补全课件", "toc-gs-ch4"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_zy("金小刚 L15 UTM+停机", "https://classroom.zju.edu.cn/livingroom?course_id=65571&sub_id=1453879", "41:18-89:00"), act_local("金小刚 Ch4.5-5 原版", "toc-jxg-ch45")], "must"),
            task("d08-os8", "os", "evening", "19:00-21:15", 2.2,
                 "OS 3 张双面 A4 初稿 V1 + 44 题",
                 "用 THiNK Word 对照 NoughtQ 搭 6 面 V1（留 1/3 空白给错题）；刷浙大历年综合前 6 题 + 王道薄弱章 38 题。",
                 [act_local("A4 底板目录", "os-a4-dir"), act_local("OS A4 六面蓝图", "os-plan"), act_web("OS 历年综合专题", "https://dou307.github.io/os-exercises/#/zju/zju-past-constructed", "exercise")], "core"),
            task("d08-py4", "py", "evening", "21:25-23:15", 1.8,
                 "Python 30 分编程专题：历年实验真题 + 四类模板",
                 "对照高频模板速查，刷历年实验真题与浙大版高频（求和/清洗/字典统计/多键排序）。",
                 [act_local("编程高频模板速查", "py-templates"), act_web("历年实验真题", "https://dou307.github.io/py-exercises/#/source/cc98_exp_past", "exercise"), act_web("浙大版 95 题库", "https://dou307.github.io/py-exercises/#/source/book", "exercise")], "core"),
            task("d08-ddl", "ldsdt", "evening", "23:20-23:50", 0.4,
                 "DDL 终检：LDSDT 报告 & CN hw6",
                 "核查学在浙大两项状态「已交」且附件完整。",
                 [act_local("LDSDT 目录", "ldsdt-dir"), act_local("韩劲松班 hw6", "cn-hjs-hw")], "ddl", "DDL 核验"),
        ],
    },
    {
        "date": "2027-01-04",
        "weekday": "周一",
        "phase": "黄金夯实期",
        "theme": "TOC Ch5 归约 + CV 20-23 真题 + OS L31 & 毛概末课",
        "alert": "补周四课：下午追更伍赛 OS L31 & 毛概陶俊怡/陈晓伟末课。",
        "tasks": [
            task("d09-toc5", "toc", "morning", "08:00-12:00", 4.0,
                 "TOC Ch5 不可判定性与归约（禁一句 Rice）",
                 "读 Ch5 + 顾实补全；看郑乾 L15 + 金小刚 L16；用 Ch5 归约自测卡手写核对五要素（含 p.46 上划线修正），刷 COMP481 前半与 60p 分类题集 Ch5。",
                 [act_web("Ch5 归约自测卡", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_local("Obsidian TOC Ch5", "toc-obs-5"), act_local("顾实 Ch5 补全课件", "toc-gs-ch5"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_zy("郑乾 L15 归约分类", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2012639", "09:40-66:00"), act_local("COMP481 官方详解", "toc-comp481")], "must"),
            task("d09-cv6", "cv", "afternoon", "13:00-16:30", 3.5,
                 "CV 闭卷手写 2020-2023 三场真题",
                 "闭卷手写推导/画图/BP/CNN 算题，逐题对 05 详解红笔纠偏。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d09-os9", "os", "afternoon", "16:40-18:10", 1.5,
                 "追更伍赛 OS L31 + 更新 A4 V1",
                 "1.5x 看伍赛 L31 确认考点删减与大题提示，补入 A4 V1。",
                 [act_zy("伍赛 L31 最后复习课", "https://classroom.zju.edu.cn/livingroom?course_id=86634", "01-04回放"), act_local("A4 底板目录", "os-a4-dir")], "core", "追更节点"),
            task("d09-os10", "os", "evening", "19:00-20:45", 1.7,
                 "OS 历年综合专题 (19 题) + 26-27 精选与王道 35 题",
                 "清完已扩充的浙大历年综合 19 题（含 25-26 三大题及 20-23 补齐题，留 24-25 整卷 36 题待盲考）+ 刷套卷 #6「26-27 复习精选」薄弱题与王道 35 题。",
                 [act_web("OS 历年综合 (19题)", "https://dou307.github.io/os-exercises/#/zju/zju-past-constructed", "exercise"), act_web("26-27 复习精选 (23题)", "https://dou307.github.io/os-exercises/#/zju/zju-2026-focus-drill", "exercise"), act_web("OS 练习站查漏", "https://dou307.github.io/os-exercises/", "exercise")], "core"),
            task("d09-mg4", "mg", "evening", "21:00-23:50", 2.8,
                 "毛概同步末课范围 + 导论/1/4/6章简答与辨析 13-24",
                 "15m 核对 01-04 末课范围（本学期已实锤主观题聚焦导论与 1/2/3/4/6 章，先默背六章二级标题）；背简答与辨析 13-24（含第 24 题“三个代表”缺项陷阱）。",
                 [act_local("赵永帅 12-27 期末范围 (1页)", "mg-zys-1227"), act_zy("陶俊怡 01-04 末课", "https://classroom.zju.edu.cn/livingroom?course_id=87919&sub_id=2018214", "01-04回放"), act_local("02 主观题高频必背", "mg-essay")], "must"),
        ],
    },
    {
        "date": "2027-01-05",
        "weekday": "周二",
        "phase": "黄金夯实期",
        "theme": "CN 平行班题库 + TOC COMP481 & 郑乾20题 + Py 首次全真模考",
        "alert": None,
        "tasks": [
            task("d10-cn-zju", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 平行班与本班作业小测全清（172 题）",
                 "在线全清 xht-quiz(20) + xht-hw(70) + lkj-hw(24，含 7 连十六进制抓包) + 韩劲松 26-27 本班 HW1-6(51) + 智云陷阱题(7)。",
                 [act_web("韩劲松 HW1-6 (51)", "https://dou307.github.io/cn-exercises/#/zju/hjs-hw", "exercise"), act_web("智云陷阱题 (7)", "https://dou307.github.io/cn-exercises/#/zju/zju-extra", "exercise"), act_web("许海涛小测 (20)", "https://dou307.github.io/cn-exercises/#/zju/xht-quiz", "exercise"), act_web("许海涛作业 (70)", "https://dou307.github.io/cn-exercises/#/zju/xht-hw", "exercise"), act_web("陆魁军大题 (24)", "https://dou307.github.io/cn-exercises/#/zju/lkj-hw", "exercise")], "must"),
            task("d10-toc6", "toc", "afternoon", "13:00-17:30", 4.3,
                 "TOC COMP481 后半 + 65 页精华 + 郑乾 20 题模考",
                 "清 COMP481 后半；过 65 页名师合集与 8 证明骨架；在线跑 20 题 30m 限时模考并看 12-29 郑乾 L16 20 题讲评。",
                 [act_web("20题 30m 限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"), act_local("COMP481 官方详解", "toc-comp481"), act_local("全校名师 65 页精华", "toc-65p"), act_zy("郑乾 12-29 20题模考", "https://classroom.zju.edu.cn/livingroom?course_id=87205&sub_id=2016194", "12-29回放"), act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d10-py5", "py", "evening", "19:00-21:20", 2.3,
                 "Python 120m 全真限时模拟（理论 70m + 实验 50m）",
                 "限时跑理论仿真 + 3 题实验仿真，练 dir()/help()/exit(0) 排错，记错题。",
                 [act_web("理论 70 分仿真", "https://dou307.github.io/py-exercises/#/exam/theory", "exercise"), act_web("实验 50 分钟仿真", "https://dou307.github.io/py-exercises/#/exam/lab", "exercise")], "must"),
            task("d10-os-warm1", "os", "evening", "21:30-22:10", 0.6,
                 "OS 保温 (1/7)：错题 10 + 王道新题 15",
                 "连错 2 次的概念补入 A4 V1。",
                 [act_web("OS 错题与新题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
            task("d10-mg-rev", "mg", "evening", "22:15-23:55", 1.6,
                 "毛概样题结构 + A3 答题纸示范",
                 "1.5x 看伏佳佳 82629 L12 9 道样题结构与陈晓伟 A3 答题纸排版规范。",
                 [act_zy("伏佳佳 9道样题", "https://classroom.zju.edu.cn/livingroom?course_id=82629&sub_id=1941493", "47:48-74:44"), act_local("陈晓伟样卷答题纸", "mg-cxw-sample")], "core"),
        ],
    },

    # ===================== PHASE 2: 首考双线封顶期 (01-06 ~ 01-09) =====================
    {
        "date": "2027-01-06",
        "weekday": "周三",
        "phase": "考前封顶决战",
        "theme": "CV 2024/2025 闭卷模考 + 毛概 9 母题与真题",
        "alert": None,
        "tasks": [
            task("d11-cv-mock1", "cv", "morning", "08:00-12:00", 4.0,
                 "CV 限时闭卷：2024 & 2025 两场完整真题",
                 "各限 90m 手写两场最新真题（全覆盖推导/画图/BP/CNN/BN/Attention），对 05 详解复盘。",
                 [act_local("历年回忆卷题干", "cv-exams"), act_local("真题满分详解", "cv-solutions")], "must"),
            task("d11-cv-patch", "cv", "afternoon", "13:00-16:30", 3.5,
                 "CV 错题清零 + 14 章概念简答背诵",
                 "清 7 场 91 题失分推导与画图；结合 Obsidian CV 考前速查清单与 Ch10 背高频概念（Marr/格式塔/Canny 5 步/SIFT 4 步/桶形畸变光圈成因/迭代 LK 三步/目标检测自然语言 4 点/Bias-Variance/Attention vs GNN）。",
                 [act_local("Obsidian CV 总目录", "cv-obs-index"), act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("Obsidian CV Ch10", "cv-obs-10"), act_local("16_Self-Attention 课件", "cv-self-attn-16"), act_local("CV 核心备考指南", "cv-guide"), act_local("2022 核心背诵17页", "cv-note-2022")], "must"),
            task("d11-os-warm2", "os", "afternoon", "16:45-17:30", 0.7,
                 "OS 保温 (2/7) + CN 端口表 15m",
                 "浙大错题 10 + 王道新题 15；过 15m CN 端口与缩写表。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise"), act_local("CN 端口速记", "cn-ports")], "core"),
            task("d11-mg5", "mg", "evening", "19:00-23:55", 4.8,
                 "毛概 9 大论述母题 + 前 3 学期精校卷",
                 "背《02 主观题必背》9 大母题（重点党建+民主集中制四个服从、十五五、2026长征90周年+建军百年军队建设四层面；严守三大法宝不混入巩固国防）；简答稍展开同时控时护 30 分论述；限时刷《03 历年真题》前 3 套并看陈晓伟 12-28 样卷与 A3 规范。",
                 [act_local("陈晓伟 12-28 全题型样卷 (6页)", "mg-cxw-1228"), act_local("02 主观题高频必背", "mg-essay"), act_local("03 6学期真题精校", "mg-exams")], "must"),
        ],
    },
    {
        "date": "2027-01-07",
        "weekday": "周四",
        "phase": "考前封顶决战",
        "theme": "CV 盲默封顶 + 毛概最新 3 套真题 + Py/OS 保温",
        "alert": "明日 14:00 统考 #1 计算机视觉；23:30 休整。",
        "tasks": [
            task("d12-cv-final1", "cv", "morning", "08:00-12:00", 4.0,
                 "CV 白纸盲默：7 推导 + 5 图 + 4 数值算题",
                 "无提示默写：Harris M&R、RANSAC 概率公式、张正友 2NK≥6K+4 (s.t. K>1)、景深/FOV/双目、结构光 bf/(f cot θ - x')、光流、PCA+BP+CNN+Attention。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d12-cv-final2", "cv", "afternoon", "13:00-15:30", 2.5,
                 "CV 官方 L14/L16 PPT 逐页查漏 + 7 条避坑",
                 "对照 12-28 删减清单速过 25-26 L14 & L16 PPT，查符号笔误。",
                 [act_local("25-26 L14 复习PPT", "cv-review-2526-l14"), act_local("25-26 L16 答疑PPT", "cv-review-2526-l16")], "must"),
            task("d12-py-warm", "py", "afternoon", "15:45-17:30", 1.7,
                 "Python 理论弱项 + OS 保温 (3/7)",
                 "1.2h 扫 py-exercises 理论弱项与 mbq 29 页易错；30m OS 保温 25 题。",
                 [act_web("Python 练习站", "https://dou307.github.io/py-exercises/", "exercise"), act_local("mbq 29页理论笔记", "py-mbq-29p"), act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
            task("d12-mg6", "mg", "evening", "19:00-23:30", 4.3,
                 "毛概最新 3 套真题 + 伏佳佳全章盖答案自测",
                 "限时刷《03 历年真题》后 3 套；用伏佳佳自测 PDF 盖答案抽背，标出未熟题留明晚突击。",
                 [act_local("03 6学期真题精校", "mg-exams"), act_local("伏佳佳全章自测", "mg-fjj-quiz"), act_local("01 选择题必背", "mg-choice")], "must"),
        ],
    },
    {
        "date": "2027-01-08",
        "weekday": "周五",
        "phase": "考试周决战",
        "theme": "【统考 #1】计算机视觉 14:00-16:00 → 晚间毛概总决战",
        "alert": "14:00-16:00 计算机视觉统考（提前 20m 带证件/黑笔/直尺入场）。",
        "tasks": [
            task("d13-cv-pre", "cv", "morning", "08:00-12:00", 3.8,
                 "CV 考前复盘：速通讲义 + 红笔错题 + 5 图",
                 "只看考前速查清单、7 推导、5 标准图、BN/BP/Attention 踩分句与 7 条避坑；12:00 午饭小憩 30m。",
                 [act_local("CV 考前速查清单", "cv-obs-cheat"), act_local("零基础速通讲义", "cv-causal"), act_local("CV 核心备考指南", "cv-guide")], "must"),
            task("d13-exam-cv", "cv", "afternoon", "13:30-16:15", 2.5,
                 "🔥 统考 #1：计算机视觉（14:00-16:00）",
                 "公式先写定义再推导，画图标坐标轴/光心/辅助线，计算分步写式。",
                 [], "must", "正式考试"),
            task("d13-mg-sprint1", "mg", "evening", "17:00-23:45", 5.8,
                 "毛概总决战：6 套错题 + 24 辨析 + 9 母题 + 4 张导图",
                 "过 24 辨析（禁「片面」，警惕三个代表缺项）；默背 9 母题与长征 90 周年方向；清 6 套错题；红线：禁留白，信审慎第一直觉勿乱改。",
                 [act_local("02 主观题高频必背", "mg-essay"), act_local("01 选择题必背", "mg-choice"), act_local("03 6学期真题精校", "mg-exams"), act_local("鱼小象四大章导图", "mg-yxx-maps")], "must"),
            task("d13-os-warm4", "os", "evening", "23:45-24:10", 0.4,
                 "OS 保温 (4/7)：25 题打卡（可选）",
                 "王道新题 15 + 错题 10（疲惫可并入明日）。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "flex"),
        ],
    },
    {
        "date": "2027-01-09",
        "weekday": "周六",
        "phase": "考试周决战",
        "theme": "【统考 #2】毛概 14:00-16:00 → 交 TOC HW2 → CN 36h 决战启动",
        "alert": "14:00-16:00 毛概统考（A3 左上角写老师+周一6-8节+教务原序号）；23:59 TOC HW2 截止。",
        "tasks": [
            task("d14-mg-pre", "mg", "morning", "08:00-12:30", 4.3,
                 "毛概考前极速扫描（框架 + 时间线 + 阅卷 8m）",
                 "4 页目录盲背查漏；过时间线与 10 大坑；听王晓梅 8m 避坑；过万能套话与 4 张导图。",
                 [act_local("4页目录自检版", "mg-tree-4p"), act_local("01 选择题必背", "mg-choice"), act_zy("王晓梅 8min 阅卷避坑", "https://classroom.zju.edu.cn/livingroom?course_id=74781&sub_id=1826575", "31:35-39:20"), act_local("巳汜万能套话图", "mg-taohua")], "must"),
            task("d14-exam-mg", "mg", "afternoon", "13:30-16:15", 2.5,
                 "🔥 统考 #2：毛概（14:00-16:00）",
                 "先填左上角原序号；辨析禁「片面」；简答 4-6 行，两论述均衡留足 30m+。",
                 [], "must", "正式考试"),
            task("d14-toc-hw2", "toc", "afternoon", "16:45-17:15", 0.5,
                 "DDL 核验：上传计算理论 HW2（23:59 截止）",
                 "核对本地 12 页 PDF 并上传学在浙大，确认「已交」。",
                 [act_local("打开 TOC HW2 PDF", "toc-hw2-pdf")], "ddl", "DDL 核验"),
            task("d14-cn-sprint1", "cn", "evening", "18:30-23:25", 4.8,
                 "CN 决战启动：25-26 & 24-25 回忆卷 + 五大陷阱",
                 "无计算器限时刷两套计院回忆卷 + 在线刷浙大历年期末真题(57)与智云陷阱题(7)；复盘五大低分率陷阱与 STP/自适应树/海明距离。",
                 [act_web("浙大历年期末真题 (57)", "https://dou307.github.io/cn-exercises/#/zju/zju-past", "exercise"), act_web("智云陷阱题 (7)", "https://dou307.github.io/cn-exercises/#/zju/zju-extra", "exercise"), act_local("25-26 计院回忆卷", "cn-exam-2526"), act_local("24-25 计院回忆卷", "cn-exam-2425"), act_local("智云全10师考情与陷阱", "cn-zhiyun")], "must"),
            task("d14-os-warm5", "os", "evening", "23:30-24:00", 0.5,
                 "OS 保温 (5/7)：错题 10 + 王道新题 15",
                 "25 题保温打卡。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
        ],
    },

    # ===================== PHASE 3: 硬核三连考总决战 (01-10 ~ 01-12) =====================
    {
        "date": "2027-01-10",
        "weekday": "周日",
        "phase": "考试周决战",
        "theme": "CN (4.5学分) 决战主战场 + 晚间 TOC 预热 + OS 保温",
        "alert": "明日 10:30 计算机网络（4.5 学分，全英闭卷禁计算器）。",
        "tasks": [
            task("d15-cn-mock", "cn", "morning", "08:00-12:00", 4.0,
                 "CN 历年真题 (23-24/21-22/18-19A) + 两套 40 题仿真",
                 "刷三套大题与在线浙大历年期末真题(57)；在 cn-exercises 跑两套 40 题英文仿真（目标 ≥90%）。",
                 [act_web("浙大历年期末真题 (57)", "https://dou307.github.io/cn-exercises/#/zju/zju-past", "exercise"), act_local("历年回忆卷导航", "cn-exam-nav"), act_web("CN 40题英文仿真", "https://dou307.github.io/cn-exercises/#/exam", "exercise")], "must"),
            task("d15-cn-calc", "cn", "afternoon", "13:00-17:30", 4.3,
                 "CN 30分大题纯手算 + 错题清零 + SDN/安全",
                 "针对今年 30 分计算加量（重心在网络层与传输层），无计算器手算：Nyquist/Shannon、子网/分片(1B/4B/8B)、GBN/SR/Reno/Jacobson、RSA/Base64、16进制抓包；默画安全 E_B(D_A(P)) 次序图；清 #/wrong 错题本。",
                 [act_web("CN 全站错题清零", "https://dou307.github.io/cn-exercises/#/wrong", "exercise"), act_local("12-28 考情实录", "cn-1228-recap"), act_local("核心考点与易混点精编", "cn-core"), act_local("网络安全专题PDF", "cn-sec-pdf")], "must"),
            task("d15-cn-wrap", "cn", "evening", "19:00-21:00", 2.0,
                 "CN 收口：14 页突击 + 中英术语/端口",
                 "过《一二的夏季 14 页突击》与术语/端口速查表，清生词。",
                 [act_local("一二的夏季 14页突击", "cn-sprint-14p"), act_local("CN 中英术语与端口", "cn-terms")], "must"),
            task("d15-toc-warm", "toc", "evening", "21:10-23:10", 2.0,
                 "TOC 预热：封闭性 3/5/4 表 + 勘误榜 + HW2",
                 "在 toc-exercises 交互刷 40 题语言五档速判与 12×4 封闭性盲测；过速查手册勘误榜、顾实 Quiz 1 与 HW2 12 题。",
                 [act_web("语言速判 & 封闭性盲测", "https://dou307.github.io/toc-exercises/#/classify", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("26-27 顾实 Quiz1 (10题)", "toc-gs-q1"), act_local("顾实班 HW1-2 题面", "toc-hw")], "core"),
            task("d15-os-warm6", "os", "evening", "23:15-23:45", 0.5,
                 "OS 保温 (6/7)：错题 10 + 王道新题 15",
                 "25 题打卡，24:00 前睡。",
                 [act_web("OS 保温刷题", "https://dou307.github.io/os-exercises/#/review", "exercise")], "core"),
        ],
    },
    {
        "date": "2027-01-11",
        "weekday": "周一",
        "phase": "考试周决战",
        "theme": "【统考 #3】计算机网络 10:30-12:30 → TOC 早八总决战（23:30 熄灯）",
        "alert": "10:30-12:30 计网统考（禁计算器）；23:30 强制熄灯护明日 08:00 TOC + 15:30 紫金港 Python！",
        "tasks": [
            task("d16-cn-pre", "cn", "morning", "08:00-10:00", 1.8,
                 "CN 考前扫雷：五大陷阱 + 端口 + SDN",
                 "速过五大陷阱、IP 三单位、端口号与 SDN；10:00 入场（禁计算器）。",
                 [act_local("CN 智云考情陷阱", "cn-zhiyun"), act_local("CN 端口速记", "cn-ports")], "must"),
            task("d16-exam-cn", "cn", "morning", "10:15-12:40", 2.3,
                 "🔥 统考 #3：计算机网络（10:30-12:30 · 4.5 学分）",
                 "80 单选控时 ≤75m，留 45m 攻 20 分大题；生词可举手问监考。",
                 [], "must", "正式考试"),
            task("d16-toc-sprint1", "toc", "afternoon", "13:30-18:00", 4.3,
                 "TOC 决战上：21-26 真题 + 60p 分类题集 + 朋辈精讲",
                 "在 toc-exercises 刷通 107 题真题库 + 跑 20 题限时模考；配合 21-26 回忆卷、60p 分类英文详解（跳 p.49/p.58-59 部分超纲，避 24-25 民间卷 3 硬错）与朋辈 PDF。",
                 [act_web("TOC 107真题库", "https://dou307.github.io/toc-exercises/#/bank", "exercise"), act_web("20题限时模考", "https://dou307.github.io/toc-exercises/#/exam", "exercise"), act_local("21-26 历年回忆卷", "toc-exams"), act_local("17-27 分类英文详解(60p)", "toc-classified-60p"), act_local("23-24 朋辈真题精讲", "toc-peer-2324"), act_zy("顾实 L10 去年真题讲评", "https://classroom.zju.edu.cn/livingroom?course_id=87047&sub_id=1996871", "27:11-55:30")], "must"),
            task("d16-toc-sprint2", "toc", "evening", "19:00-22:15", 3.2,
                 "TOC 决战下：默写 8 个原书证明 + 归约五要素",
                 "用 18 张遮答案自测卡盲默 8 个原书证明与 8 道高频归约（标掌握状态）；清零错题本与薄弱卡，过勘误榜。",
                 [act_web("证明/归约自测卡 (18)", "https://dou307.github.io/toc-exercises/#/cards", "exercise"), act_web("错题与薄弱卡清零", "https://dou307.github.io/toc-exercises/#/wrong", "exercise"), act_local("TOC 考点速查手册", "toc-handbook"), act_local("全校名师 65 页精华", "toc-65p"), act_local("英文原版教材", "toc-textbook")], "must"),
            task("d16-py-os", "py", "evening", "22:20-23:30", 1.1,
                 "Py 模板热身 + OS 保温收官 (7/7) → 23:30 熄灯",
                 "45m 过 Python 易错清单与 3 类模板；20m OS 保温最后 25 题（累计 105 新题）；23:30 熄灯。",
                 [act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程高频模板", "py-templates"), act_web("OS 保温收官", "https://dou307.github.io/os-exercises/#/review", "exercise")], "must", "23:30 熄灯"),
        ],
    },
    {
        "date": "2027-01-12",
        "weekday": "周二",
        "phase": "考试周决战",
        "theme": "【双考跨校区】08:00 玉泉 TOC → 紫金港 15:30 Python → 晚启动 OS 决战",
        "alert": "10:00 考完 TOC 立刻从玉泉出发去紫金港；午餐后强制午休 40m！",
        "tasks": [
            task("d17-toc-pre", "toc", "morning", "07:00-07:45", 0.7,
                 "TOC 考前 45m：封闭性 3/5/4 + 归约五要素",
                 "极速过封闭性 3/5/4 盲测与未清零薄弱归约卡；只看红线：禁一句 Rice、首行写类别、交代非法编码、禁写 if M not halt reject。",
                 [act_web("封闭性 3/5/4 速测", "https://dou307.github.io/toc-exercises/#/classify", "exercise"), act_web("考前错题/薄弱卡", "https://dou307.github.io/toc-exercises/#/wrong", "exercise"), act_local("TOC 考点速查手册", "toc-handbook")], "must"),
            task("d17-exam-toc", "toc", "morning", "08:00-10:00", 2.0,
                 "🔥 统考 #4：计算理论（08:00-10:00 · 玉泉）",
                 "归约先写类别结论，证明写清构造与双向推导。",
                 [], "must", "正式考试"),
            task("d17-transfer", "py", "morning", "10:15-12:40", 1.0,
                 "🚌 玉泉 → 紫金港转场 + 午餐 + 40m 午休",
                 "10:15 出发紫金港；11:15 午餐；11:50-12:30 强制午休 40m。",
                 [], "must", "跨校区转场"),
            task("d17-py-pre", "py", "afternoon", "12:40-15:05", 2.4,
                 "Python 考前 2.5h：错题 + 3 类编程模板",
                 "复刷错题本与 4 类惯性坑，默写求和/清洗/词频多键排序骨架，过 PTA 调试四招；务必带齐实体身份证/学生证/校园卡，15:10 前到紫金港计算中心东门。",
                 [act_web("Python 错题冲刺", "https://dou307.github.io/py-exercises/#/wrong/history", "exercise"), act_local("Py 高频易错清单", "py-obs-cheat"), act_local("Py 编程模板速查", "py-templates"), act_local("官方考试须知·理论删节", "py-notice-p1")], "must"),
            task("d17-exam-py", "py", "afternoon", "15:30-17:30", 2.0,
                 "🔥 统考 #5：Python（15:30-17:30 · 紫金港机房）",
                 "全程 OMS 勿退出：理论 (15:29-16:40，70m) 严禁开浏览器/Python/AI/通讯防自动截屏，结束直接切实验 (16:39-17:30，50m) 先速 AC 1 题保底，每题必点「提交本题作答」。",
                 [], "must", "正式考试"),
            task("d17-os-launch", "os", "evening", "20:00-23:30", 3.5,
                 "OS 决战启动：限时 120m 盲考 24-25 完整真题 (251/251)",
                 "查 A4 V1 限时 120m 模考 24-25 卷（同步清 #/zju/zju-2024-final 36 题）；1h 复盘 Sv39 页表与 COW 缺页。",
                 [act_local("24-25 OS 回忆卷PDF", "os-exam-2425"), act_web("OS 24-25 整卷 36 题", "https://dou307.github.io/os-exercises/#/zju/zju-2024-final", "exercise"), act_local("OS 补天计划", "os-plan")], "must"),
        ],
    },

    # ===================== PHASE 4: OS 5.0学分专属收官决战 (01-13 ~ 01-15) =====================
    {
        "date": "2027-01-13",
        "weekday": "周三",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 五大高频大题手算 + 王道 80 题模考 + 伍赛 PPT 扫雷",
        "alert": None,
        "tasks": [
            task("d18-os-big5", "os", "morning", "08:00-12:00", 4.0,
                 "OS 五大高频大题手算（每类 ≥ 2 题）",
                 "① CPU→I/O→CPU 甘特图；② 信号量 P/V；③ Sv39 页表/进制/EAT/COW/置换初始缺页；④ 银行家+RAG；⑤ 磁盘四算法+变参 inode+RAID 0-6。",
                 [act_local("2016-2026 历年回忆卷汇编", "os-exams-all"), act_local("OS 补天计划与大题清单", "os-plan")], "must"),
            task("d18-os-mock", "os", "afternoon", "13:00-17:30", 4.3,
                 "OS 错题清零 + 王道 2 套 40 题未做新题模拟（80 题）",
                 "清全站错题与收藏；王道只出未做题跑 2 套 40 题（达 430 去重新题基线），易混英文句抄入 A4。",
                 [act_web("OS 错题与收藏清零", "https://dou307.github.io/os-exercises/#/review", "exercise"), act_web("OS 模考组卷", "https://dou307.github.io/os-exercises/#/exam", "exercise")], "must"),
            task("d18-os-ppt", "os", "evening", "19:00-23:00", 3.8,
                 "OS 扫雷伍赛复习 PPT + 定稿 3 张双面 A4",
                 "逐页过 Ch1-5/6-9/10-13 复习 PPT；将定义、公式、二/十六进制表、scause/satp 与错题防坑排入 6 面 A4。",
                 [act_local("伍赛复习 Ch1-5", "os-review-1-5"), act_local("伍赛复习 Ch6-9", "os-review-6-9"), act_local("A4 底板 THiNK Word", "os-a4-think"), act_local("NoughtQ 25-26 A4参考", "os-a4-nq")], "must"),
        ],
    },
    {
        "date": "2027-01-14",
        "weekday": "周四",
        "phase": "OS 5.0 专属收官",
        "theme": "OS 3 张双面 A4 终版打印 + 纸面压测 + 第二套模考",
        "alert": "下午必打印 3 张双面 A4（6 面 ≥7.5pt）并用纸质版模考；23:00 熄灯。",
        "tasks": [
            task("d19-os-a4", "os", "morning", "08:00-11:30", 3.5,
                 "OS 3 张双面 A4 终稿排版 + 六面清单核验",
                 "核验 P1 Ch1-4 / P2 调度+信号量(删Monitor/CV) / P3 死锁+主存 / P4 虚存+Sv39/进制 / P5 磁盘四算法+RAID+I/O / P6 变参inode+ext2/VFS+错题墙；导出 PDF（≥7.5pt 三栏）。",
                 [act_local("OS A4 六面蓝图", "os-plan"), act_local("A4 底板目录", "os-a4-dir")], "must"),
            task("d19-os-print", "os", "afternoon", "12:30-14:00", 1.0,
                 "🖨️ 双面打印 3 张 A4 + 10 题 3-5 秒检索压测",
                 "荧光笔标 6 大区块；随机抽 10 个公式/定义做 3-5 秒纸面翻找实测。",
                 [], "must", "必打纸质A4"),
            task("d19-os-mock2", "os", "afternoon", "14:15-17:30", 3.2,
                 "OS 手持纸质 A4 限时 120m 第二套综合模考",
                 "组合 20-21/21-22/25-26 大题 + 季江民小测：小题 ≤45m、3 大题 ≤65m、留 10m 复算。",
                 [act_local("历年回忆卷汇编", "os-exams-all"), act_web("OS 季江民小测", "https://dou307.github.io/os-exercises/#/zju/zju-2021-jjm-quiz", "exercise")], "must"),
            task("d19-os-chill", "os", "evening", "19:00-22:30", 3.0,
                 "OS 模考复盘 + 手写补记 A4 留白 → 23:00 熄灯",
                 "复盘两套模考错题，手写补入 A4 空白角；装齐证件、笔与 3 张 A4；23:00 睡。",
                 [act_local("24-25 OS 回忆卷", "os-exam-2425"), act_local("23-24 OS 回忆卷", "os-exam-2324")], "core", "23:00 熄灯"),
        ],
    },
    {
        "date": "2027-01-15",
        "weekday": "周五",
        "phase": "OS 5.0 专属收官",
        "theme": "【统考 #6 · 收官】操作系统 10:30-12:30",
        "alert": "10:30-12:30 OS 统考（必带 3 张双面打印 A4 + 证件）；01-17 23:59 计网 Project 截止。",
        "tasks": [
            task("d20-os-pre", "os", "morning", "08:00-10:00", 1.8,
                 "OS 考前 2h：纸质 3 张 A4 分区索引 + 五大易错",
                 "默过 6 面分区索引与五大计算易错点；10:00 提前入场。",
                 [act_local("OS 补天计划", "os-plan")], "must"),
            task("d20-exam-os", "os", "morning", "10:15-12:40", 2.3,
                 "🔥 统考 #6：操作系统（10:30-12:30 · 5.0 学分）",
                 "小题先秒、疑难标记后翻 A4；计算题留 10m 复核算术与进制。",
                 [], "must", "正式考试"),
            task("d20-after", "cn", "afternoon", "15:00-16:00", 0.5,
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

    # 1. Six Official Exams (with 60m + 180m awareness via 60m alarm)
    for subj in SUBJECTS:
        if subj["id"] == "ldsdt":
            continue
        start, end = subj["examTime"].split("-")
        loc = subj["campus"]
        extra = ""
        if include_private and subj["id"] in PRIVATE_EXAMS:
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
            "mode": "08:00-24:00 均衡冲刺",
            "rhythm": "上午 CN/TOC · 下午 CV/LDSDT · 晚间 OS/Python/毛概",
            "ldsdtNote": "LDSDT 占位 6h（01-01 2h + 01-02 4h），12-31 课后按进度调整。",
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
