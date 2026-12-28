from pathlib import Path
from shutil import rmtree, copytree, copy
from html import escape
import yaml
import markdown
from collections import defaultdict

from common import BuildError, _DIR_IN, _DIR_OUT, _DIR_STATIC, _DIR_TEMPLATES
from wall import is_on_wall, preprocess_wall_post, generate_wall, excerpt
from tags import generate_tags, style_tag
from projects import generate_projects
from rss import update_feeds

root = Path(_DIR_IN)
output = Path(_DIR_OUT)

_written = {}

def read_template(name: str):
    if not name.endswith(".html"):
        name += ".html"
    try:
        content = Path(_DIR_TEMPLATES, name).read_text()
    except FileNotFoundError:
        raise BuildError(f"template '{name}' file missing")

    first_line, _, rest = content.partition("\n")
    if first_line.startswith("<!-- extends:") and first_line.endswith("-->"):
        parent_name = first_line.removeprefix("<!-- extends:").removesuffix("-->").strip()
        return read_template(parent_name).replace("%content%", rest)
    return content


def apply_embed(html: str, which: str):
    return html.replace("%embed%", read_template("embed/" + which))

def write_page(path: str, html: str, meta: dict, src: str | None = None):
    html = read_template(meta['template']).replace("%content%", html)
    html = apply_embed(html, "small" if meta.get("template") == "note" else "full")

    tag_html = " ".join(style_tag(t, meta.get('template') == 'note') for t in meta['tags'].split(", ")) if meta.get("tags") else ""
    html = html.replace("%tags%", tag_html)

    for k, v in meta.items():
        html = html.replace(f"%{k}%", str(v))

    out = output / "index.html" if path == "index" else output / path / "index.html"

    if src:
        if out in _written:
            raise BuildError(f"{src}: path /{path} is already taken by {_written[out]}")
        _written[out] = src

    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

def copy_misc(p: Path, meta: dict):
    out = output if meta["path"] == "index" else output / str(meta['path'])
    for f in p.parent.iterdir():
        if f.is_file() and f.suffix != ".md" and not f.name.startswith("."):
            copy(f, out / f.name)

def process_file(p: Path):
    content = p.read_text(encoding="utf-8")
    try:
        _, header, body = content.split("---\n", 2)
    except ValueError:
        if content.endswith("---"): raise BuildError(f"{p}: content is empty")
        else: raise BuildError(f"{p}: file header broken")
    
    meta: dict = yaml.safe_load(header)
    if 'path' not in meta and p.name == "index.md":
        meta['path'] = "index"
    
    if is_on_wall(p):
        preprocess_wall_post(p, meta)

    html = markdown.markdown(body, extensions=["tables"])
    meta['_html'] = html

    if "template" not in meta:
        raise BuildError(f"{p}: must specify 'template' in header")
    if "path" not in meta:
        raise BuildError(f"{p}: must specify 'path' in header")

    page = dict(meta)
    page['description'] = escape(excerpt(meta["_html"])[0])
    if not page.get('title'):
        page['title'] = excerpt(meta['_html'], 40)[0]
    page['title'] = escape(str(page['title']))
    
    write_page(str(meta["path"]), html, page, p)
    copy_misc(p, meta)
    return meta

if output.exists():
    rmtree(output)

copytree(_DIR_STATIC, output, dirs_exist_ok=True)

wall_bucket = []
for p in root.rglob("*.md"):
    if p.is_symlink() or p.is_dir():
        continue
    meta = process_file(p)
    if is_on_wall(p):
        wall_bucket.append(meta)

wall_bucket.sort(key=lambda n: n["date"], reverse=True)

tag_buckets = defaultdict(list)
for meta in wall_bucket:
    if meta.get('tags'):
        for t in meta['tags'].split(", "):
            tag_buckets[t].append(meta)

write_page("w", generate_wall(wall_bucket), {"title": "wall", "description": "complete post wall", "template": "base"}, "wall page")
update_feeds(wall_bucket)

for sorting in ["", "/born", "/updated", "/status", "/none"]:
    write_page(f"p{sorting}", generate_projects(sorting=sorting), {"title": "projects", "description": "check out some of my works!", "template": "base-wide"}, f"projects {sorting}")

write_page("t", generate_tags(tag_buckets.keys()), {"title": "tags", "description": "tag list", "template": "base"}, "tag page")
for t in tag_buckets:
    write_page(f"t/{t}", generate_wall(tag_buckets[t], header=f'#{t}') + '<br><a href="/w/">[back]</a>', {"title": t, "description": f"all posts tagged {t}", "template": "base"}, f"tag {t}")