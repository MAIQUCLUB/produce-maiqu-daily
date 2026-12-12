# 麦趣社日报 Skill

把一批待筛选的资讯做成一份可复查的科技日报。这个 Skill 公开了麦趣社从搜索、筛选到逐条核验和编辑启发的做法，也提供可换署名和标志的模板。

- 来源先看官方发布、论文、工程文档和独立评测。媒体和聚合站可用来发现线索。
- 软科技日报回溯四天，至少建立 12 条候选，再按证据和读者价值制作默认的一主打加四短讯；用户明确要求时才使用历史 12 条长图。逐条查应用、效果和限制，为读者写一句能用来判断的启发。
- 内容栏目和美术风格分开决定：每期可以有自己的色彩、版式和图像语言，同一期内部保持统一。当前软科技参考 005 期的简明薄荷蓝日报杂志版，规则见 [视觉风格策略](references/visual-style.md)。
- 每期保存筛选理由、来源、核验日期、逐条调研和编辑取舍。

## 用在 Codex 或兼容 Agent Skills 的工具

从 GitHub 下载或克隆仓库。把包含 `SKILL.md`、`references/`、`scripts/` 和 `assets/` 的整个目录放到你的工具识别的 Skills 目录。Codex 可放到用户目录下的 `.agents/skills/produce-maiqu-daily/`。加载后在对话中指定日期、主题和输出位置。

```text
用 produce-maiqu-daily 做一份今天的软科技日报。搜国内外前沿，逐条核查原文、应用与效果，生成日报和研究底稿。
```

## 在本地试跑

需要 Python 3.10 或更新版本。下面的示例使用虚构条目，只用于检查输入格式与生成流程。

```sh
git clone https://github.com/MAIQUCLUB/produce-maiqu-daily.git
cd produce-maiqu-daily
python -m pip install -r requirements.txt
python scripts/build_poster.py --input examples/input.json --output out/example
```

输出包含可编辑的 `.kanva.pptd`、对应的页面与素材、以及 `研究底稿.md`。图片可在 Kimi 设计编辑器里导出，也可使用已安装的 `kimi-slides`。生成脚本负责结构检查与排版，资讯查找、证据核验和编辑仍按 Skill 里的步骤完成。

要使用自己的品牌，可替换 `assets/poster-template/media/logo.png`。填写第一期时可参考 [输入规范](references/input-schema.md)、[视觉风格策略](references/visual-style.md) 和 [编辑策略](references/editorial-policy.md)。

## 许可证

仓库内容采用 [MIT 许可证](LICENSE)。新闻原文和外部素材沿用各自权利方的条款。
