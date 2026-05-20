# Codex Skills

This repository contains reusable Codex skills.

## Available Skills

### `csdn-blog-to-obsidian-note`

Convert a user-authored CSDN blog post into an Obsidian Markdown note while preserving the original article order.

The skill is designed for workflows like:

1. You provide a CSDN blog URL.
2. You confirm that the article is your own content or that you have permission to convert it verbatim.
3. You provide the target Obsidian note path.
4. Codex converts the blog into Markdown, downloads images, stores local attachments, fixes code block language labels, and writes the result into the target note.

## Features

- Preserves article order: title, text, headings, lists, links, images, code blocks, tables, and formulas where the source HTML exposes them.
- Downloads article images and rewrites image links to local Obsidian-friendly relative paths.
- Converts images to WebP by default to reduce note size.
- Supports custom image folder, image filename prefix, image format, and compression quality.
- Adds code fence language labels when confident:
  - JSON config snippets -> `json`
  - Python code -> `python`
  - shell commands -> `bash`
- Leaves uncertain code blocks unlabeled instead of guessing.
- Writes into a managed block by default, so the same note can be updated later without overwriting unrelated content.
- Avoids editing `.obsidian` plugin configuration files.

## Requirements

- Codex with local skills support.
- Python 3.10 or newer.
- Network access to download the CSDN article and its images.
- Python packages:

```powershell
python -m pip install beautifulsoup4 markdownify Pillow
```

`Pillow` is required for WebP/JPG/PNG conversion. If you use `--format original`, image conversion is not needed, but installing Pillow is still recommended.

## Install

Install this skill from GitHub with Codex's skill installer:

```powershell
python C:\Users\25130\.codex\skills\.system\skill-installer\scripts\install-skill-from-github.py `
  --repo Harrison0523/codex-skills `
  --path skills/csdn-blog-to-obsidian-note
```

After installation, restart Codex so the skill list refreshes.

If your Codex home is not `C:\Users\25130\.codex`, adjust the path to your local `skill-installer` script.

## Usage In Codex

Start a new Codex conversation and ask:

```text
$csdn-blog-to-obsidian-note
博客链接：https://blog.csdn.net/USER/article/details/ARTICLE_ID
这篇文章是我自己的，请原样转换。
Obsidian 目标路径：D:\Obsidian\Study\Study\LLM\MCP.md
```

Codex should then run the bundled script and report:

- target note path
- attachment folder
- image count
- image reference count
- code block count
- detected code fence languages

## Direct Script Usage

You can also run the script directly after cloning this repository:

```powershell
python .\skills\csdn-blog-to-obsidian-note\scripts\csdn_to_obsidian.py `
  --url "https://blog.csdn.net/USER/article/details/ARTICLE_ID" `
  --target "D:\Obsidian\Study\Study\LLM\MCP.md"
```

Default behavior:

- writes to a managed block in the target note
- stores attachments in `images` next to the target note
- names images from the note name, for example `MCP-01.webp`
- converts images to WebP with quality `75`

### Useful Options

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

Options:

- `--attachment-dir`: where local images should be saved.
- `--image-prefix`: image filename prefix.
- `--format`: `webp`, `png`, `jpg`, or `original`.
- `--quality`: WebP/JPG quality.
- `--mode replace-block`: update only the managed block. Default.
- `--mode append`: append a new managed block.
- `--mode replace`: replace the entire target note.
- `--marker-id`: custom managed block marker id.

## Obsidian Image Behavior

The skill does not rely on Obsidian's paste event. Instead, it mirrors the useful result of image-paste plugins:

- images are stored locally
- images are compressed when requested
- note links are relative Markdown links

Example generated image link:

```markdown
![在这里插入图片描述](./images/MCP-01.webp)
```

This works even when Obsidian is closed.

## Copyright And Permission

This skill is intended for user-authored posts or content where the user has permission to make a verbatim local copy.

If the article is not user-authored or permission is unclear, Codex should not reproduce the full article verbatim. In that case, use a summary or structured study-note workflow instead.

## Known Limitations

- CSDN page structure may change. The script currently expects the article body at `#content_views`.
- Some dynamic or lazy-loaded content may not appear in the downloaded HTML.
- Formula preservation depends on how formulas appear in the CSDN HTML.
- Code language detection is heuristic. It intentionally avoids guessing when uncertain.
- Private or login-required articles may need cookies or manual export, which this script does not currently handle.

## Repository Layout

```text
skills/
  csdn-blog-to-obsidian-note/
    SKILL.md
    agents/
      openai.yaml
    scripts/
      csdn_to_obsidian.py
```
