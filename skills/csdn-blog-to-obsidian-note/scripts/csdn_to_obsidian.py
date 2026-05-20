from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag
from markdownify import markdownify as markdownify

try:
    from PIL import Image
except Exception:  # Pillow is optional unless converting formats.
    Image = None


HEADERS = {
    "User-Agent": "Mozilla/5.0",
}


def read_url(url: str) -> str:
    req = urllib.request.Request(url, headers={**HEADERS, "Referer": url})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read()
        charset = resp.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\xa0", " ")
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text.strip()


def safe_ext(url: str, content_type: str | None = None) -> str:
    suffix = Path(urllib.parse.urlparse(url).path).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}:
        return suffix
    content_type = content_type or ""
    if "jpeg" in content_type:
        return ".jpg"
    if "png" in content_type:
        return ".png"
    if "gif" in content_type:
        return ".gif"
    if "webp" in content_type:
        return ".webp"
    if "svg" in content_type:
        return ".svg"
    return ".png"


def remove_noise(content: Tag) -> None:
    for selector in [
        "svg",
        "script",
        "style",
        ".hljs-button",
        ".hide-preCode-box",
        ".pre-numbering",
        ".toolbar",
        ".copy-code-btn",
    ]:
        for node in content.select(selector):
            node.decompose()
    for tag in content.find_all(True):
        for attr in list(tag.attrs):
            if attr not in {"href", "src", "alt", "title"}:
                del tag.attrs[attr]


def find_title(soup: BeautifulSoup) -> str:
    title = soup.select_one("h1.title-article")
    if title:
        return clean_text(title.get_text(" ", strip=True))
    if soup.title:
        return clean_text(soup.title.get_text(" ", strip=True).replace("_CSDN博客", ""))
    return "CSDN Blog Note"


def find_metadata(soup: BeautifulSoup) -> dict[str, str]:
    ld = soup.find("script", {"type": "application/ld+json"})
    if ld and ld.string:
        try:
            data = json.loads(ld.string)
            return {
                "author": data.get("author", [{}])[0].get("name", ""),
                "datePublished": data.get("datePublished", ""),
                "dateModified": data.get("dateModified", ""),
            }
        except Exception:
            pass
    return {"author": "", "datePublished": "", "dateModified": ""}


def download_images(content: Tag, url: str, tmp_dir: Path) -> dict[str, Path]:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    downloaded: dict[str, Path] = {}
    for idx, img in enumerate(content.select("img"), 1):
        src = img.get("src") or img.get("data-src")
        if not src:
            continue
        img_url = urllib.parse.urljoin(url, src.split("#", 1)[0])
        try:
            req = urllib.request.Request(img_url, headers={**HEADERS, "Referer": url})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                ext = safe_ext(img_url, resp.headers.get("Content-Type"))
            local = tmp_dir / f"image-{idx:02d}{ext}"
            local.write_bytes(data)
            img["src"] = f"__LOCAL_IMAGE_{idx:02d}__"
            downloaded[f"{idx:02d}"] = local
        except Exception:
            img["src"] = img_url
    return downloaded


def convert_or_copy_image(source: Path, target: Path, fmt: str, quality: int) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if fmt == "original":
        shutil.copy2(source, target)
        return
    if Image is None:
        shutil.copy2(source, target.with_suffix(source.suffix))
        return
    with Image.open(source) as image:
        if image.mode not in {"RGB", "RGBA"}:
            image = image.convert("RGB")
        save_kwargs = {}
        if fmt in {"webp", "jpg", "jpeg"}:
            save_kwargs["quality"] = quality
        if fmt in {"jpg", "jpeg"} and image.mode == "RGBA":
            image = image.convert("RGB")
        image.save(target, fmt.upper() if fmt != "jpg" else "JPEG", **save_kwargs)


def classify_code(body: str) -> str:
    stripped = body.strip()
    if not stripped:
        return ""
    if stripped.startswith("{") and stripped.endswith("}"):
        return "json"
    if stripped.startswith('"command":') or stripped.startswith('"args":'):
        return "json"
    if stripped.startswith("[") and stripped.endswith("]"):
        return "json"
    if re.search(r"(^|\n)\s*(from \S+ import|import \S+|def |async def |@\w)", stripped):
        return "python"
    shell_hits = ("pip install", "conda activate", "npm ", "npx ", "uv ", "uvx ", "python ")
    if any(hit in stripped for hit in shell_hits):
        return "bash"
    return ""


def fix_code_fences(markdown: str) -> tuple[str, list[str]]:
    fence = "`" * 3
    parts = markdown.split(fence)
    out = [parts[0]]
    langs: list[str] = []
    for i in range(1, len(parts), 2):
        block = parts[i]
        tail = parts[i + 1] if i + 1 < len(parts) else ""
        if "\n" not in block:
            token = block.strip()
            out[-1] += f"`{token}`"
            out.append(tail)
            continue
        first, body = block.split("\n", 1)
        first = first.strip()
        if first:
            langs.append(first)
            out[-1] += fence + block + fence
            out.append(tail)
            continue
        lang = classify_code(body)
        langs.append(lang or "<blank>")
        out[-1] += f"{fence}{lang}\n{body}{fence}" if lang else fence + block + fence
        out.append(tail)
    return "".join(out), langs


def replace_image_placeholders(
    markdown: str,
    downloaded: dict[str, Path],
    target_note: Path,
    attachment_dir: Path,
    image_prefix: str,
    fmt: str,
    quality: int,
) -> tuple[str, list[Path]]:
    created: list[Path] = []
    suffix = "" if fmt == "original" else f".{fmt}"

    def repl(match: re.Match[str]) -> str:
        alt = match.group(1)
        idx = match.group(2)
        source = downloaded[idx]
        target_name = f"{image_prefix}-{idx}{source.suffix if fmt == 'original' else suffix}"
        target = attachment_dir / target_name
        convert_or_copy_image(source, target, fmt, quality)
        created.append(target)
        rel = target.relative_to(target_note.parent).as_posix()
        if not rel.startswith("."):
            rel = "./" + rel
        return f"![{alt}]({rel})"

    updated = re.sub(r"!\[([^\]]*)\]\(__LOCAL_IMAGE_(\d{2})__\)", repl, markdown)
    return updated, created


def build_markdown(url: str, html: str, tmp_dir: Path) -> tuple[str, dict[str, object]]:
    soup = BeautifulSoup(html, "html.parser")
    content = soup.select_one("#content_views")
    if content is None:
        raise RuntimeError("Cannot find CSDN #content_views article body")
    title = find_title(soup)
    metadata = find_metadata(soup)
    downloaded = download_images(content, url, tmp_dir)
    remove_noise(content)
    body = clean_text(markdownify(str(content), heading_style="ATX"))
    note = clean_text(
        f"# {title}\n\n"
        f"> 原文链接：{url}\n"
        f"> 作者：{metadata.get('author', '')}\n"
        f"> 发布时间：{metadata.get('datePublished', '')}\n"
        f"> 更新时间：{metadata.get('dateModified', '')}\n\n"
        f"{body}"
    )
    return note, {
        "title": title,
        "metadata": metadata,
        "downloaded": downloaded,
        "image_count": len(downloaded),
    }


def infer_attachment_dir(target: Path, explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    return target.parent / "images"


def write_target(target: Path, markdown: str, mode: str, marker_id: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.read_text(encoding="utf-8") if target.exists() else ""
    start = f"<!-- csdn2note:{marker_id}:start -->"
    end = f"<!-- csdn2note:{marker_id}:end -->"
    block = f"{start}\n\n{markdown.rstrip()}\n\n{end}"
    if mode == "replace":
        updated = markdown.rstrip() + "\n"
    elif mode == "append":
        updated = existing.rstrip() + "\n\n" + block + "\n"
    else:
        if start in existing and end in existing:
            pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.DOTALL)
            updated = pattern.sub(block, existing)
        else:
            updated = existing.rstrip() + "\n\n" + block + "\n"
    target.write_text(updated.rstrip() + "\n", encoding="utf-8")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert a CSDN blog article to an Obsidian note.")
    parser.add_argument("--url", required=True)
    parser.add_argument("--target", required=True, help="Target Obsidian note path")
    parser.add_argument("--attachment-dir", default=None)
    parser.add_argument("--image-prefix", default=None)
    parser.add_argument("--format", choices=["webp", "png", "jpg", "original"], default="webp")
    parser.add_argument("--quality", type=int, default=75)
    parser.add_argument("--mode", choices=["replace-block", "append", "replace"], default="replace-block")
    parser.add_argument("--marker-id", default="csdn-blog")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    target = Path(args.target)
    attachment_dir = infer_attachment_dir(target, args.attachment_dir)
    image_prefix = args.image_prefix or target.stem
    with tempfile.TemporaryDirectory(prefix="csdn2obsidian-") as td:
        html = read_url(args.url)
        markdown, info = build_markdown(args.url, html, Path(td))
        markdown, image_paths = replace_image_placeholders(
            markdown,
            info["downloaded"],
            target,
            attachment_dir,
            image_prefix,
            args.format,
            args.quality,
        )
        markdown, langs = fix_code_fences(markdown)
        write_target(target, markdown, args.mode, args.marker_id)

    print(f"target={target}")
    print(f"attachment_dir={attachment_dir}")
    print(f"images={len(image_paths)}")
    print(f"image_refs={markdown.count('![')}")
    print(f"code_blocks={len(langs)}")
    print("code_langs=" + ",".join(langs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
