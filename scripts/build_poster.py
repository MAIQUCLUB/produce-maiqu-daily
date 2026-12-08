from pathlib import Path
import argparse
import copy
import datetime as dt
import html
import json
import math
import re
import shutil

import yaml

ACCENT = "$green"
BODY_WIDTH = 856
RESEARCH_FIELDS = [
    "application",
    "evidence",
    "comparison",
    "cost",
    "boundary",
    "student_value",
    "research_urls",
]
DEEP_RESEARCH = {
    "frontier": "前沿坐标与本次进展",
    "adoption": "应用场景与采用范围",
    "outlook": "下一步及其证据边界",
    "takeaway_basis": "蓝字的证据与推导",
}
EDITORIAL_STRATEGY = {
    "selection": "筛选标准",
    "writing": "正文取舍",
    "takeaway": "蓝字取舍",
}
HEADER_IDS = [
    "brand-logo", "brand-name", "issue", "main-title", "date-marker", "date",
    "header-subtitle", "subtitle-rule", "subtitle-star", "selection-note", "header-seal",
    "header-theme-icon", "header-count", "header-count-note", "header-star-left",
    "header-star-right", "header-rule",
]
FOOTER_IDS = ["footer-rule", "footer-rule-accent", "footer-brand", "footer-next", "source-list"]


def fill(color):
    return {"type": "solid", "color": color}


def text(eid, box, value, size=20, color="$ink", bold=False, family="MiSans", align="left", lh=1.3, wrap=True):
    return {
        "elementId": eid,
        "elementType": "text",
        "bounds": box,
        "content": {
            "text": value,
            "fontSize": size,
            "color": color,
            "fontFamily": family,
            "lineHeight": lh,
            "align": [align, "top"],
            "wrap": wrap,
            **({"bold": True} if bold else {}),
        },
    }


def hline(eid, x, y, width, color="$line", stroke=1):
    return {
        "elementId": eid,
        "elementType": "line",
        "bounds": [x, y, width, 2],
        "viewBox": [width, 2],
        "points": f"0,1 {width},1",
        "curve": "sharp",
        "border": {"style": "solid", "width": stroke, "color": color},
    }


def rect(eid, box, color):
    return {"elementId": eid, "elementType": "shape", "bounds": box, "shapeName": "rect", "fill": fill(color)}


def ellipse(eid, box, color):
    return {"elementId": eid, "elementType": "shape", "bounds": box, "shapeName": "ellipse", "fill": fill(color)}


def icon(eid, box, name, color=ACCENT):
    return {"elementId": eid, "elementType": "icon", "bounds": box, "iconName": name, "fill": fill(color)}


def visual_width(value, size):
    total = 0.0
    for char in value:
        code = ord(char)
        if char == " ":
            total += size * 0.34
        elif code >= 0x2E80:
            total += size
        elif char.isupper():
            total += size * 0.66
        elif char.isdigit():
            total += size * 0.58
        elif char in "|/·—–-_:.,;()[]":
            total += size * 0.38
        else:
            total += size * 0.53
    return total


def student_line(item):
    return f'{item["direction"]}｜{item["takeaway"]}'


def story_metrics(item):
    width = visual_width(item["title"], 24) + visual_width("　", 20) + visual_width(item["body"], 20)
    lines = max(1, math.ceil(width * 1.10 / BODY_WIDTH))
    paragraph_height = lines * 27 + 6
    takeaway_width = visual_width(student_line(item), 16)
    if takeaway_width > 640:
        raise ValueError(f'建议文字超过单行宽度（{takeaway_width:.0f}px）：{student_line(item)}')
    return lines, paragraph_height


def group_header(group, number, y, count):
    return [
        rect(f"group-{number}-wash", [40, y - 8, 1000, 62], "$tintGreen"),
        rect(f"group-{number}-edge", [40, y - 8, 6, 62], ACCENT),
        icon(f"group-{number}-icon", [56, y + 4, 28, 28], group["icon"]),
        text(f"group-{number}-number", [96, y, 62, 40], f"0{number}", 32, ACCENT, True, wrap=False),
        text(f"group-{number}-title", [166, y + 2, 340, 38], group["title"], 27, ACCENT, True, wrap=False),
        text(f"group-{number}-english", [520, y + 12, 280, 22], group["english"], 14, "$muted", wrap=False),
        text(f"group-{number}-count", [814, y + 10, 210, 24], f"{count} 条", 17, "$muted", align="right", wrap=False),
        hline(f"group-{number}-rule", 56, y + 50, 968, ACCENT, 1.5),
    ]


def require_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"缺少必需文本字段：{label}")


def require_records(records, fields, label):
    if not isinstance(records, list) or not records:
        raise ValueError(f"{label} 必须是非空数组")
    for index, record in enumerate(records, 1):
        if not isinstance(record, dict):
            raise ValueError(f"{label} 第 {index} 项必须是对象")
        for field in fields:
            require_text(record.get(field), f"{label} 第 {index} 项.{field}")


def validate_editorial(data, count):
    log = data["editorial_log"]
    if not isinstance(log, dict):
        raise ValueError("editorial_log 必须是对象")
    require_text(log.get("scope"), "editorial_log.scope")
    require_records(log.get("searches"), ("channel", "query", "result"), "检索记录")
    candidates = log.get("candidates")
    require_records(candidates, ("title", "url", "decision", "reason"), "候选记录")
    strategy = log.get("strategy")
    if not isinstance(strategy, dict):
        raise ValueError("editorial_log.strategy 必须是对象")
    for key in EDITORIAL_STRATEGY:
        require_text(strategy.get(key), f"editorial_log.strategy.{key}")

    for row in candidates:
        if row["decision"] not in ("入选", "备选", "淘汰", "合并"):
            raise ValueError(f'候选去向无效：{row["title"]}')
        if not row["url"].startswith("https://"):
            raise ValueError(f'候选须有可回查的 HTTPS 链接：{row["title"]}')
        if row.get("event_date") is not None:
            dt.date.fromisoformat(row["event_date"])
    items = [item for group in data["groups"] for item in group["items"]]
    published_titles = sorted(item["title"] for item in items)
    selected_titles = sorted(row["title"] for row in candidates if row["decision"] == "入选")
    if selected_titles != published_titles:
        raise ValueError("筛选记录中的入选候选须与成稿条目一一对应")
    if "软科技" in data["title"]:
        expected_groups = ["国际前沿", "国内前沿"]
        if count != 12 or sorted(group["title"] for group in data["groups"]) != sorted(expected_groups):
            raise ValueError("软科技正刊须有国际前沿、国内前沿两栏，共 12 条")

    for index, item in enumerate(items, 1):
        research = item["research"]
        for key in DEEP_RESEARCH:
            require_text(research.get(key), f"第 {index} 条 research.{key}")
        notes = research.get("source_notes")
        require_records(notes, ("url", "role", "verified_at", "supports"), f"第 {index} 条信源记录")
        logged_urls = {note["url"] for note in notes}
        required_urls = {item["url"], *research["research_urls"]}
        if not required_urls <= logged_urls or any(not url.startswith("https://") for url in logged_urls):
            raise ValueError(f"第 {index} 条须为原始和补充 HTTPS 来源记录核验日期及依据")
        review = research.get("takeaway_review")
        if review is not None:
            if not isinstance(review, dict):
                raise ValueError(f"第 {index} 条蓝字复盘须是对象")
            require_text(review.get("decision"), f"第 {index} 条蓝字复盘判断")
            if "before" in review:
                require_text(review["before"], f"第 {index} 条原蓝字")
            used = review.get("evidence_urls")
            if not isinstance(used, list) or not used or any(
                not isinstance(url, str) or url not in logged_urls for url in used
            ):
                raise ValueError(f"第 {index} 条蓝字须引用已记录的核验来源")


def validate(data):
    if "brand_name" in data:
        require_text(data["brand_name"], "brand_name")
    for key in ["title", "date_label", "issue", "subtitle", "selection_note", "next_label", "source_list"]:
        require_text(data.get(key), key)
    if not str(data["issue"]).isdigit():
        raise ValueError("issue 必须是数字或数字字符串")
    output_name = data.get("output_name", "maiqu_daily.kanva.pptd")
    if Path(output_name).name != output_name or not output_name.endswith(".kanva.pptd"):
        raise ValueError("output_name 必须是当前目录内的 .kanva.pptd 文件名")
    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("groups 必须是非空数组")
    count = 0
    for group_number, group in enumerate(groups, 1):
        for key in ["title", "english", "icon"]:
            require_text(group.get(key), f"groups[{group_number}].{key}")
        items = group.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError(f"第 {group_number} 组没有 items")
        for item in items:
            count += 1
            for key in ["title", "body", "direction", "takeaway", "source", "url"]:
                require_text(item.get(key), f"第 {count} 条.{key}")
            if not item["url"].startswith("https://"):
                raise ValueError(f"第 {count} 条原始来源必须使用 HTTPS")
            try:
                dt.date.fromisoformat(item.get("event_date", ""))
            except ValueError as exc:
                raise ValueError(f"第 {count} 条 event_date 必须是 YYYY-MM-DD") from exc
            research = item.get("research")
            if not isinstance(research, dict):
                raise ValueError(f"第 {count} 条缺少 research")
            for key in RESEARCH_FIELDS:
                if key not in research:
                    raise ValueError(f"第 {count} 条 research 缺少 {key}")
            for key in RESEARCH_FIELDS[:-1]:
                require_text(research[key], f"第 {count} 条 research.{key}")
            urls = research["research_urls"]
            if not isinstance(urls, list) or not urls or any(not isinstance(url, str) or not url.startswith("https://") for url in urls):
                raise ValueError(f"第 {count} 条 research_urls 必须是非空 HTTPS 数组")
            story_metrics(item)
    if count > 14:
        raise ValueError("单页最多容纳 14 条；请减少条目或重新设计版面")
    if "editorial_log" in data:
        validate_editorial(data, count)
    return count


def write_editorial_log(lines, log):
    lines.extend(["## 本期检索与筛选", "", log["scope"], "", "### 检索记录", ""])
    for row in log["searches"]:
        lines.append(f'- **{row["channel"]}**｜{row["query"]}｜{row["result"]}')
    lines.extend(["", "### 候选去向", ""])
    for row in log["candidates"]:
        event_date = row.get("event_date") or "日期待核"
        lines.append(f'- **{row["decision"]}**｜{row["title"]}（{event_date}）｜{row["reason"]} <{row["url"]}>')
    lines.extend(["", "## 本期编辑策略", ""])
    for key, label in EDITORIAL_STRATEGY.items():
        lines.append(f'- **{label}**｜{log["strategy"][key]}')
    lines.extend(["", "## 逐条研究", ""])


def write_research_notes(data, output):
    lines = [
        f'# {data.get("brand_name", "科技编辑部")} {data["date_label"]} {data["title"]}｜研究底稿',
        "",
        "> 本文件由生成脚本依据输入中的研究字段生成。发布前仍需回到链接复核，不能把结构化输入当作永久有效的事实。",
        "",
    ]
    log = data.get("editorial_log")
    if log is not None:
        lines.extend([
            f'第 {int(data["issue"]):03d} 期 · {data["date_label"]}', "",
            '<div style="page-break-after: always"></div>', "",
            "## 目录", "",
            "- [本期检索与筛选](#本期检索与筛选)",
            "- [本期编辑策略](#本期编辑策略)",
            "- [逐条研究](#逐条研究)", "",
        ])
        write_editorial_log(lines, log)
    index = 1
    group_heading, item_heading = ("###", "####") if log is not None else ("##", "###")
    for group in data["groups"]:
        lines.extend([f'{group_heading} {group["title"]}', ""])
        for item in group["items"]:
            research = item["research"]
            lines.extend([
                f'{item_heading} {index:02d} {item["title"]}',
                "",
                f'- **事件日期**：{item["event_date"]}',
                f'- **事实摘要**：{item["body"]}',
                f'- **蓝字**：{student_line(item)}',
                f'- **最新应用／生态**：{research["application"]}',
                f'- **性能或趋势证据**：{research["evidence"]}',
                f'- **主流对比**：{research["comparison"]}',
                f'- **成本与门槛**：{research["cost"]}',
                f'- **使用边界**：{research["boundary"]}',
                f'- **读者价值**：{research["student_value"]}',
                f'- **原始来源**：{item["url"]}',
            ])
            if log is not None:
                for key, label in DEEP_RESEARCH.items():
                    lines.append(f'- **{label}**｜{research[key]}')
                review = research.get("takeaway_review")
                if review is not None:
                    if "before" in review:
                        lines.append(f'- **原蓝字**｜{review["before"]}')
                    lines.append(f'- **蓝字复盘**｜{review["decision"]}')
                    evidence_links = " · ".join(f"<{url}>" for url in review["evidence_urls"])
                    lines.append(f"- **蓝字直接依据**｜{evidence_links}")
                lines.append("- **核验来源**")
                for note in research["source_notes"]:
                    article_date = f' · 发布 {note["article_date"]}' if note.get("article_date") else ""
                    lines.append(
                        f'  - {note["role"]} · 核验 {note["verified_at"]}{article_date}'
                        f'｜{note["supports"]} <{note["url"]}>'
                    )
            else:
                lines.extend(["- **补充来源**：", *[f"  - {url}" for url in research["research_urls"]]])
            lines.append("")
            index += 1
    (output / "研究底稿.md").write_text("\n".join(lines), encoding="utf-8")


def build(data, output):
    story_count = validate(data)
    skill_root = Path(__file__).resolve().parent.parent
    template = skill_root / "assets" / "poster-template"
    if not template.exists():
        raise FileNotFoundError(f"缺少日报模板：{template}")
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(template, output, dirs_exist_ok=True)

    output_name = data.get("output_name", "maiqu_daily.kanva.pptd")
    main_path = output / output_name
    template_main = output / "template.kanva.pptd"
    if template_main != main_path:
        template_main.replace(main_path)
    template_page = output / "pages" / "template.page"
    page_path = output / "pages" / "daily.page"
    template_page.replace(page_path)

    page = yaml.safe_load(page_path.read_text(encoding="utf-8"))
    by_id = {element["elementId"]: element for element in page["elements"]}
    header = [copy.deepcopy(by_id[eid]) for eid in HEADER_IDS]
    footer = [copy.deepcopy(by_id[eid]) for eid in FOOTER_IDS]
    header_by_id = {element["elementId"]: element for element in header}
    brand = data.get("brand_name", "科技编辑部")
    header_by_id["brand-name"]["content"]["text"] = brand
    header_by_id["main-title"]["content"]["text"] = data["title"]
    header_by_id["date"]["content"]["text"] = data["date_label"]
    count_label = data.get("count_label", "前沿")
    header_by_id["header-subtitle"]["content"]["text"] = f'{story_count} 条{count_label} · {data["subtitle"]}'
    header_by_id["selection-note"]["content"]["text"] = f'第 {int(data["issue"]):03d} 期｜{data["selection_note"]}'
    header_by_id["header-count"]["content"]["text"] = str(story_count)
    if data.get("theme_icon"):
        header_by_id["header-theme-icon"]["iconName"] = data["theme_icon"]
    footer_by_id = {element["elementId"]: element for element in footer}
    footer_by_id["footer-brand"]["content"]["text"] = brand
    footer_by_id["footer-next"]["content"]["text"] = f'NEXT · {data["next_label"]}'
    footer_by_id["source-list"]["content"]["text"] = data["source_list"]

    elements = header
    index = 1
    y = 326
    layout_log = []
    for group_number, group in enumerate(data["groups"], 1):
        if group_number > 1:
            y += 24
        elements.extend(group_header(group, group_number, y, len(group["items"])))
        y += 64
        for item in group["items"]:
            lines, paragraph_height = story_metrics(item)
            paragraph = (
                f'<p><span style="font-size:24px;color:{ACCENT}"><strong>{item["title"]}</strong></span>'
                f'<span style="color:$ink">　{item["body"]}</span></p>'
            )
            takeaway = (
                f'<p><span style="color:$blue"><strong>{item["direction"]}｜</strong></span>'
                f'<span style="color:{ACCENT}">{item["takeaway"]}</span></p>'
            )
            takeaway_y = y + paragraph_height + 2
            rule_y = takeaway_y + 25
            source_text = item["source"]
            source_date = re.fullmatch(r"(.*?)\s+·\s+(\d{2}\.\d{2})", source_text)
            if source_date:
                source_name, date_label = source_date.groups()
                source_text = f'<p>{html.escape(source_name)} · <strong style="color:#365483">{date_label}</strong></p>'
            elements.extend([
                ellipse(f"story-{index:02d}-badge", [52, y + 2, 28, 28], ACCENT),
                # 用富文本显式保留前导零，避免 YAML 将 08、09 当成数字解析。
                text(f"story-{index:02d}-index", [52, y + 7, 28, 18], f"<p>{index:02d}</p>", 13, "$white", True, align="center", wrap=False),
                text(f"story-{index:02d}-paragraph", [112, y, BODY_WIDTH, paragraph_height], paragraph, 20, "$ink", lh=1.28),
                text(f"story-{index:02d}-takeaway", [112, takeaway_y, 640, 21], takeaway, 16, ACCENT, wrap=False),
                text(f"story-{index:02d}-source", [772, takeaway_y + 2, 196, 19], source_text, 14, "$muted", align="right", wrap=False),
                hline(f"story-{index:02d}-rule", 112, rule_y, 912, "$line", 0.8),
            ])
            layout_log.append((index, item["event_date"], lines, rule_y))
            y = rule_y + 13
            index += 1

    extra_height = 0
    if y > 1690:
        if "editorial_log" not in data or "软科技" not in data["title"]:
            raise RuntimeError(f"条目内容与页脚碰撞：final_y={y}；请调整版面")
        extra_height = math.ceil((y - 1690) / 16) * 16
        for element in footer:
            element["bounds"][1] += extra_height
    page["elements"] = elements + footer
    page_path.write_text(yaml.safe_dump(page, allow_unicode=True, sort_keys=False, width=1200), encoding="utf-8")

    main = yaml.safe_load(main_path.read_text(encoding="utf-8"))
    main["title"] = f'{brand} · {data["date_label"]} {data["title"]}｜{data["subtitle"]} {story_count} 条'
    main["pages"] = ["pages/daily.page"]
    main["size"][1] += extra_height
    main_path.write_text(yaml.safe_dump(main, allow_unicode=True, sort_keys=False, width=1200), encoding="utf-8")
    write_research_notes(data, output)

    print(f"已生成 {story_count} 条日报：{main_path}")
    print(f"研究底稿：{output / '研究底稿.md'}")
    print(f"final_y={y}")
    for row in layout_log:
        print("story=%02d date=%s lines=%d rule_y=%d" % row)


def main():
    parser = argparse.ArgumentParser(description="依据已研究并核验的 JSON 内容生成竖屏日报")
    parser.add_argument("--input", required=True, help="符合 input-schema.md 的 JSON 文件")
    parser.add_argument("--output", required=True, help="输出目录")
    args = parser.parse_args()
    input_path = Path(args.input).resolve()
    output = Path(args.output).resolve()
    data = json.loads(input_path.read_text(encoding="utf-8"))
    build(data, output)


if __name__ == "__main__":
    main()
