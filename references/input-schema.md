# 日报生成输入规范

## 文件结构

输入为 UTF-8 JSON。顶层字段：

| 字段 | 必需 | 说明 |
|---|---|---|
| `title` | 是 | 例如“软科技日报” |
| `layout` | 软科技新刊默认 | `magazine-004` 为五条大字版；扩展字段见 [magazine-layout.md](magazine-layout.md)。历史输入省略则使用旧版 |
| `date_label` | 是 | 页头覆盖日期，例如 `12.03—12.07` |
| `issue` | 是 | 三位期数字符串，例如 `003` |
| `subtitle` | 是 | 例如“应用研究版”；条数由脚本自动添加 |
| `selection_note` | 是 | 期数后的简短编辑说明，不包含重复品牌名 |
| `next_label` | 是 | 下一主题，例如“机会与实践日报”；未确定时写“主题群内投票” |
| `source_list` | 是 | 页脚信源说明，可提示“依据见研究底稿” |
| `output_name` | 否 | 输出文件名，必须以 `.kanva.pptd` 结尾 |
| `count_label` | 否 | 条数后的栏目名，默认“前沿”；机会日报可写“机会” |
| `theme_icon` | 否 | 页头主题图标，默认 `fas:code` |
| `visual_style` | 新刊建议 | 本期独立的视觉风格说明，见 [visual-style.md](visual-style.md)；旧输入省略时保持兼容 |
| `groups` | 是 | 五条版可用一组「五条精选」；历史 12 条模式用「国际前沿」「国内前沿」两组 |
| `editorial_log` | 新刊必填 | 本期检索、筛选和编辑记录 |

分组字段：

- `title`：中文分组名。
- `english`：英文小标题与日期范围。
- `icon`：Font Awesome 图标，例如 `fas:globe`、`fas:microchip`。
- `items`：条目数组。`magazine-004` 展平后正好 5 条，首条为主打；历史 12 条模式按内容需要增加高度。

每条必需字段：

| 字段 | 说明 |
|---|---|
| `title` | 机构／项目＋具体变化 |
| `body` | 白话事实摘要，含开放状态与必要限制 |
| `direction` | 具体方向或选择标签，不使用重复“学生视角” |
| `takeaway` | 从本条证据提炼的一项判断，可写真实用途、可达到的效果、选用条件或待观察的边界 |
| `source` | 页面上展示的来源与事件日期 |
| `event_date` | `YYYY-MM-DD`，事件发生日期 |
| `url` | 实际打开的原始 HTTPS 来源 |
| `research` | 研究底稿字段，见下表 |

`research` 必须包含：

| 字段 | 说明 |
|---|---|
| `application` | 最新真实应用／生态；找不到时明确写未找到 |
| `evidence` | 性能、榜单、生产或研究证据及其条件 |
| `comparison` | 与主流或同类的比较；没有可比证据时说明原因 |
| `cost` | 价格、额度、整项任务成本或硬件门槛 |
| `boundary` | 预览、官方自测、研究演示、权重、平台等边界 |
| `student_value` | 对大学生的真实信息或选择价值，不布置无意义任务 |
| `research_urls` | 非空 HTTPS 数组，保存本轮实际阅读的补充来源 |
| `frontier` | 新刊必填。最前沿的同类方案、可比基线和本次变化，含已知条件或对照缺口 |
| `adoption` | 新刊必填。代表性广泛应用的场景、用户、工作流程与采用证据，区分演示和部署，缺资料时写明实际检索和结果 |
| `outlook` | 新刊必填。下一步可能变化、支持该判断的信号和制约条件，或目前仍缺什么证据 |
| `takeaway_basis` | 新刊必填。写清实际信源到本条发现，再到对读者的判断，能对应成稿蓝字 |
| `takeaway_review` | 新一期软科技或逐条修订时填写。含 `decision`（为何选此洞察，或为何改写或保留旧稿）和 `evidence_urls`（直接用于该判断的已核验链接）。修订时另填 `before`（原蓝字）。证据只支持较窄结论时，在 `decision` 记录查过的范围或缺口。旧刊可沿用原格式。 |
| `source_notes` | 新刊必填。非空数组，每条含 `url`、`role`（如一手发布、独立评测或第三方采用）、`verified_at`（本地日期或带时区时间）、`supports`（支撑的结论和必要限制）。覆盖原文和实际引用的补充来源。可另填 `article_date`（来源发布日） |

## 本期编辑记录

新刊提供 `editorial_log`，与海报一起生成研究底稿。历史输入缺少该字段时仍按原格式重渲染。新刊还应在顶层 `visual_style` 或 `editorial_log.strategy` 中记录本期为什么采用这套美术风格；它只约束本期，不会覆盖其他期的风格。

| 字段 | 说明 |
|---|---|
| `scope` | 实际检索范围、截稿时间及当地时区 |
| `searches` | 非空数组，每条含 `channel`（渠道）、`query`（检索词或实际入口）和 `result`（找到的线索、覆盖情况或无结果） |
| `candidates` | 非空数组，记录每个实质筛选候选的 `title`、`event_date`（待核时可填 null）、`url`、`decision`（入选／备选／淘汰／合并）和 `reason`（实际原因，合并须注明对象）。入选项的标题须与成稿一致 |
| `strategy` | 对象，含 `selection`、`writing`、`takeaway`，分别记录本期实际采用的筛选标准、正文取舍和蓝字取舍 |

## 历史输入兼容示例

```json
{
  "title": "软科技日报",
  "date_label": "12.07",
  "issue": "003",
  "subtitle": "应用研究版",
  "selection_note": "国内外前沿技术｜每条附选择建议",
  "next_label": "机会与实践日报",
  "source_list": "信源见研究底稿",
  "groups": [
    {
      "title": "国际前沿",
      "english": "GLOBAL · 12.07",
      "icon": "fas:globe",
      "items": [
        {
          "title": "机构｜具体更新",
          "body": "用白话说明更新、开放状态与限制。",
          "direction": "模型选择",
          "takeaway": "有对应需求可试，现有工具够用则不用换。",
          "source": "机构 · 12.07",
          "event_date": "2026-12-07",
          "url": "https://example.com/official-release",
          "research": {
            "application": "已核实的使用场景。",
            "evidence": "榜单或工程证据及测试条件。",
            "comparison": "与同类主流方案的差距；没有则说明。",
            "cost": "价格、额度或硬件门槛。",
            "boundary": "预览、官方自测或其他限制。",
            "student_value": "帮助读者决定是否值得使用。",
            "research_urls": ["https://example.com/evidence"]
          }
        }
      ]
    }
  ]
}
```

`example.com` 仅作结构示例。新刊在此结构上补齐本期编辑记录和新刊研究字段，来源填入实际阅读的链接。
