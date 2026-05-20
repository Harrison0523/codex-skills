# Codex Skills

这个仓库用于分享可复用的 Codex skill。

当前包含：

- `csdn-blog-to-obsidian-note`：把用户自己的 CSDN 博客原样转换为 Obsidian Markdown 笔记。

## `csdn-blog-to-obsidian-note`

这个 skill 用于把一篇 CSDN 博客转换成 Obsidian 笔记，并尽量保持原文顺序不变，包括标题、正文、图片、代码块、列表、链接、表格和公式。

典型使用场景：

1. 用户提供一篇 CSDN 博客链接。
2. 用户确认这篇文章是自己写的，或者自己有权做原样转换。
3. 用户提供 Obsidian 目标笔记路径。
4. Codex 抓取博客正文，下载图片，转换 Markdown，补全代码块语言，压缩图片并写入 Obsidian 笔记。

## 功能

- 保留文章原始顺序：标题、正文、图片、代码、列表、链接、表格、公式等尽量按网页正文顺序输出。
- 下载正文图片，并改写为 Obsidian 可直接显示的本地相对路径。
- 默认把图片转换为 WebP，减少 Obsidian 仓库体积。
- 支持自定义图片目录、图片名前缀、图片格式和压缩质量。
- 自动给代码块补语言名：
  - JSON 配置片段：`json`
  - Python 代码：`python`
  - 命令行片段：`bash`
- 不确定语言的代码块不会强行猜测。
- 默认写入一个可重复更新的托管块，避免覆盖目标笔记中的其他内容。
- 不修改 `.obsidian` 插件配置文件。

## 使用条件

你需要准备：

- 支持本地 skills 的 Codex。
- Python 3.10 或更高版本。
- 能访问 CSDN 页面和图片的网络环境。
- Python 依赖：

```powershell
python -m pip install beautifulsoup4 markdownify Pillow
```

说明：

- `beautifulsoup4` 用于解析网页正文。
- `markdownify` 用于 HTML 到 Markdown 的基础转换。
- `Pillow` 用于图片格式转换和压缩。
- 如果使用 `--format original`，可以不转换图片格式，但仍建议安装 `Pillow`。

## 安装 Skill

使用 Codex 自带的 skill installer 从 GitHub 安装：

```powershell
python C:\Users\25130\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py `
  --repo Harrison0523/codex-skills `
  --path skills/csdn-blog-to-obsidian-note
```

安装后重启 Codex，让 skill 列表刷新。

如果你的 Codex 目录不是 `C:\Users\25130\.codex`，请把命令前半段改成你自己机器上的 `.codex` 路径。

## 在 Codex 中使用

新开一个 Codex 对话，然后这样说：

```text
$csdn-blog-to-obsidian-note
博客链接：https://blog.csdn.net/USER/article/details/ARTICLE_ID
这篇文章是我自己的，请原样转换。
Obsidian 目标路径：D:\Obsidian\Study\Study\LLM\MCP.md
```

Codex 会调用 skill 中的脚本，并在完成后报告：

- 目标笔记路径
- 图片附件目录
- 图片数量
- Markdown 中的图片引用数量
- 代码块数量
- 自动识别出的代码块语言

## 直接运行脚本

如果你只是克隆了这个仓库，也可以直接运行脚本：

```powershell
python .\skills\csdn-blog-to-obsidian-note\scripts\csdn_to_obsidian.py `
  --url "https://blog.csdn.net/USER/article/details/ARTICLE_ID" `
  --target "D:\Obsidian\Study\Study\LLM\MCP.md"
```

默认行为：

- 写入目标笔记中的托管块。
- 图片保存到目标笔记同级的 `images` 文件夹。
- 图片名使用笔记文件名作为前缀，例如 `MCP-01.webp`。
- 图片转换为 WebP，质量为 `75`。

## 常用参数

```powershell
python .\skills\csdn-blog-to-obsidian-note\scripts\csdn_to_obsidian.py `
  --url "https://blog.csdn.net/USER/article/details/ARTICLE_ID" `
  --target "D:\Obsidian\Study\Study\LLM\MCP.md" `
  --attachment-dir "D:\Obsidian\Study\Study\LLM\images" `
  --image-prefix "MCP" `
  --format webp `
  --quality 75 `
  --mode replace-block
```

参数说明：

- `--attachment-dir`：图片保存目录。
- `--image-prefix`：图片文件名前缀。
- `--format`：图片格式，可选 `webp`、`png`、`jpg`、`original`。
- `--quality`：WebP/JPG 压缩质量。
- `--mode replace-block`：只更新托管块，默认值。
- `--mode append`：追加一个新的托管块。
- `--mode replace`：替换整个目标笔记。
- `--marker-id`：自定义托管块标记。

## Obsidian 图片处理方式

这个 skill 不依赖 Obsidian 的粘贴事件，也不要求 Obsidian 正在打开。

它会直接实现类似图片粘贴压缩插件的最终效果：

- 图片保存在本地附件目录。
- 图片按需压缩。
- Markdown 中使用相对路径引用图片。

生成示例：

```markdown
![在这里插入图片描述](./images/MCP-01.webp)
```

这样笔记在 Obsidian 中可以直接显示图片，也不依赖临时工作目录。

## 版权和授权说明

这个 skill 适用于：

- 用户自己写的 CSDN 文章。
- 用户拥有授权、可以原样转换的文章。

如果文章不是用户自己的，或者授权不明确，不应该把整篇文章原样复制成 Markdown。此时应该改为摘要、学习笔记或结构化整理。

## 已知限制

- CSDN 页面结构可能变化。当前脚本默认从 `#content_views` 提取正文。
- 一些动态加载或登录后才显示的内容，普通 HTML 抓取可能拿不到。
- 公式能否完整保留，取决于 CSDN 页面里公式的 HTML 表达方式。
- 代码语言识别是启发式的；不确定时会留空，避免误标。
- 私密文章、付费文章或需要登录的文章，当前脚本不处理 cookie。

## 仓库结构

```text
skills/
  csdn-blog-to-obsidian-note/
    SKILL.md
    agents/
      openai.yaml
    scripts/
      csdn_to_obsidian.py
```
