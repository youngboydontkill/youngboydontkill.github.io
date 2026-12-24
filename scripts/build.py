"""
Zero-dependency Python Static Site Generator for Xin Yang (Edison) Digital Garden.
Reads content/profile.json + content/posts/*.md -> outputs SEO-friendly static HTML to dist/.
Runs in < 0.2s in GitHub Actions with Python 3 standard library only!
"""

import html
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
POSTS_DIR = CONTENT_DIR / "posts"
STATIC_DIR = ROOT / "static"
DIST_DIR = ROOT / "dist"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def parse_frontmatter(md_raw: str):
    meta = {"title": "Untitled", "date": "", "tags": [], "summary": ""}
    body = md_raw
    m = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$", md_raw)
    if m:
        fm, body = m.group(1), m.group(2)
        for line in fm.splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k, v = k.strip(), v.strip()
            if k == "tags":
                v = v.strip("[]")
                meta["tags"] = [t.strip().strip('"').strip("'") for t in v.split(",") if t.strip()]
            else:
                meta[k] = v.strip('"').strip("'")
    return meta, body.strip()


def markdown_to_html(md_text: str) -> str:
    code_blocks, inline_codes, math_tokens = [], [], []

    def save_cb(m):
        lang = (m.group(1) or "").strip()
        cls = f' class="language-{lang}"' if lang else ""
        code_blocks.append(f"<pre><code{cls}>{html.escape(m.group(2))}</code></pre>")
        return f"\n\n@@CB_{len(code_blocks)-1}@@\n\n"

    text = re.sub(r"```([a-zA-Z0-9_-]*)\n([\s\S]*?)```", save_cb, md_text)

    def save_ic(m):
        inline_codes.append(m.group(1))
        return f"@@IC_{len(inline_codes)-1}@@"

    text = re.sub(r"`([^`\n]+)`", save_ic, text)

    def save_dm(m):
        math_tokens.append({"tex": m.group(1).strip(), "display": True})
        return f"\n\n@@M_{len(math_tokens)-1}@@\n\n"

    text = re.sub(r"\$\$([\s\S]+?)\$\$", save_dm, text)

    def save_im(m):
        math_tokens.append({"tex": m.group(1).strip(), "display": False})
        return f"@@M_{len(math_tokens)-1}@@"

    text = re.sub(r"(?<!\\)\$(?!\s)([^\n$]+?)(?<!\s)\$", save_im, text)

    def fmt_inline(s: str) -> str:
        def render_img(m):
            alt_raw, src_raw = m.group(1).strip(), m.group(2).strip()
            cap_html = ""
            if alt_raw and not re.search(r"\.(jpg|jpeg|png|webp|gif)$", alt_raw, re.IGNORECASE):
                cap_html = f'<figcaption class="post-figcaption">{html.escape(alt_raw)}</figcaption>'
            return (
                f'<figure class="post-figure photo-frame" data-img="{html.escape(src_raw, quote=True)}" '
                f'data-caption="{html.escape(alt_raw, quote=True)}">'
                f'<img src="{html.escape(src_raw, quote=True)}" alt="{html.escape(alt_raw, quote=True)}" loading="lazy">'
                f'{cap_html}</figure>'
            )

        s = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", render_img, s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", s)
        s = re.sub(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2" target="_blank" rel="noopener">\1</a>', s)
        s = re.sub(r"@@IC_(\d+)@@", lambda m: f"<code>{html.escape(inline_codes[int(m.group(1))])}</code>", s)

        def restore_m(m):
            tok = math_tokens[int(m.group(1))]
            at = html.escape(tok["tex"], quote=True)
            bt = html.escape(tok["tex"], quote=False)
            if tok["display"]:
                return f'<div class="math-display" data-tex="{at}">$${bt}$$</div>'
            return f'<span class="math-inline" data-tex="{at}">${bt}$</span>'

        return re.sub(r"@@M_(\d+)@@", restore_m, s)

    out, toc_items, lines = [], [], text.splitlines()
    i, n = 0, len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if re.fullmatch(r"@@CB_(\d+)@@", s):
            out.append(code_blocks[int(re.fullmatch(r"@@CB_(\d+)@@", s).group(1))])
            i += 1
            continue
        if re.fullmatch(r"@@M_(\d+)@@", s) and math_tokens[int(re.fullmatch(r"@@M_(\d+)@@", s).group(1))]["display"]:
            out.append(fmt_inline(s))
            i += 1
            continue
        if s == "---":
            out.append("<hr>")
            i += 1
            continue
        if s.startswith("> "):
            bq = []
            while i < n and lines[i].strip().startswith("> "):
                bq.append(fmt_inline(lines[i].strip()[2:].strip()))
                i += 1
            out.append("<blockquote><p>" + "<br>".join(bq) + "</p></blockquote>")
            continue
        m_img = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", s)
        if m_img:
            out.append(fmt_inline(s))
            i += 1
            continue
        mh = re.match(r"^(#{1,4})\s+(.+)$", s)
        if mh:
            lvl = len(mh.group(1))
            raw_h = mh.group(2).strip()
            hid = f"sec-{len(toc_items) + 1}"
            if lvl in (2, 3):
                toc_items.append((lvl, hid, re.sub(r"<[^>]+>", "", fmt_inline(raw_h))))
                out.append(f'<h{lvl} id="{hid}">{fmt_inline(raw_h)}</h{lvl}>')
            else:
                out.append(f"<h{lvl}>{fmt_inline(raw_h)}</h{lvl}>")
            i += 1
            continue
        if re.match(r"^-\s+", s):
            items = []
            while i < n and re.match(r"^\s*-\s+", lines[i]):
                indent = len(lines[i]) - len(lines[i].lstrip(" "))
                cls = ' class="sub-item"' if indent >= 2 else ""
                items.append(f"<li{cls}>{fmt_inline(re.sub(r'^\\s*-\\s+', '', lines[i]).strip())}</li>")
                i += 1
            out.append("<ul>\n" + "\n".join(items) + "\n</ul>")
            continue
        if re.match(r"^\d+\.\s+", s):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                items.append(f"<li>{fmt_inline(re.sub(r'^\\s*\\d+\\.\\s+', '', lines[i]).strip())}</li>")
                i += 1
            out.append("<ol>\n" + "\n".join(items) + "\n</ol>")
            continue
        if s.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|?$", lines[i + 1].strip()):
            def split_row(row_str):
                r = row_str.strip().strip("|")
                return [c.strip() for c in r.split("|")]
            headers = split_row(s)
            i += 2
            body_rows = []
            while i < n and lines[i].strip().startswith("|"):
                body_rows.append(split_row(lines[i]))
                i += 1
            thead = "<thead><tr>" + "".join(f"<th>{fmt_inline(h)}</th>" for h in headers) + "</tr></thead>"
            tbody = "<tbody>" + "".join(
                "<tr>" + "".join(f"<td>{fmt_inline(c)}</td>" for c in row) + "</tr>"
                for row in body_rows
            ) + "</tbody>"
            out.append(f'<div class="table-wrap"><table>{thead}{tbody}</table></div>')
            continue
        para = []
        while i < n:
            cur = lines[i].strip()
            if not cur or cur == "---" or cur.startswith("> ") or cur.startswith("|") or re.match(r"^(#{1,4}\s+|-\s+|\d+\.\s+|!\[|@@(CB|M)_\d+@@$)", cur):
                break
            para.append(fmt_inline(cur))
            i += 1
        if para:
            out.append("<p>" + " ".join(para) + "</p>")
    if sum(1 for lvl, _, _ in toc_items if lvl == 2) >= 4:
        toc_links = "".join(
            f'<li class="toc-l{lvl}"><a href="#{hid}">{html.escape(label)}</a></li>'
            for lvl, hid, label in toc_items
        )
        toc_html = f'<nav class="post-toc" aria-label="文章目录"><div class="post-toc-title">📑 文章目录</div><ul>{toc_links}</ul></nav>'
        return toc_html + "\n" + "\n".join(out)
    return "\n".join(out)


def render_shell(title: str, desc: str, body_html: str, base_prefix: str = "", include_math: bool = False) -> str:
    math_links = ""
    math_scripts = ""
    if include_math:
        math_links = (
            '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css" crossorigin="anonymous">\n'
            '  <link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.10.0/build/styles/github-dark.min.css" crossorigin="anonymous">'
        )
        math_scripts = (
            '<script defer src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js" crossorigin="anonymous"></script>\n'
            '  <script defer src="https://cdn.jsdelivr.net/gh/highlightjs/cdn-release@11.10.0/build/highlight.min.js" crossorigin="anonymous"></script>'
        )

    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc)}">
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem('yx-garden-theme');
        var prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
        document.documentElement.setAttribute('data-theme', saved || (prefersDark ? 'dark' : 'light'));
      }} catch (e) {{}}
    }})();
  </script>
  <link rel="stylesheet" href="{base_prefix}assets/style.css">
  {math_links}
</head>
<body data-base="{base_prefix}">
  <header class="navbar">
    <div class="nav-inner">
      <a class="brand" href="{base_prefix}index.html">
        <span class="brand-avatar">YX</span>
        <span>Xin Yang · Edison</span>
      </a>
      <nav class="nav-links" aria-label="主导航">
        <a href="{base_prefix}index.html#education">教育经历</a>
        <a href="{base_prefix}index.html#research">科研与竞赛</a>
        <a href="{base_prefix}index.html#hobbies">个人爱好</a>
        <a href="{base_prefix}index.html#courses">开源与课程</a>
        <a href="{base_prefix}index.html#blog">技术随笔</a>
        <a href="{base_prefix}index.html#philosophy">哲学思考</a>
      </nav>
      <div class="nav-actions">
        <button type="button" class="icon-btn" id="searchTrigger" aria-label="搜索全站">
          <span>⌕ 搜索</span><kbd>/</kbd>
        </button>
        <button type="button" class="icon-btn" id="themeToggle" aria-label="切换深浅色主题">🌙 深色</button>
      </div>
    </div>
  </header>

  {body_html}

  <footer class="footer">
    <p>© 2026 Xin Yang (Edison) · Digital Garden built with Python Static Generator &amp; GitHub Actions</p>
  </footer>

  <!-- Instant Search Modal -->
  <div class="modal-backdrop hidden" id="searchModal" role="dialog" aria-modal="true" aria-label="全站搜索">
    <div class="search-box">
      <div class="search-input-row">
        <span>⌕</span>
        <input type="search" id="searchInput" placeholder="搜索教育、科研竞赛、摄影/音乐/健身、开源课程或随笔..." autocomplete="off">
        <kbd>ESC</kbd>
      </div>
      <div class="search-results" id="searchResults"></div>
    </div>
  </div>

  <!-- Photo Lightbox -->
  <div class="lightbox hidden" id="lightbox" role="dialog" aria-modal="true">
    <div class="lightbox-stage" id="lightboxStage"></div>
    <div class="lightbox-caption" id="lightboxCaption"></div>
    <button type="button" class="icon-btn" id="lightboxClose" style="margin-top:16px;">关闭 ✕</button>
  </div>

  {math_scripts}
  <script defer src="{base_prefix}assets/main.js"></script>
</body>
</html>
"""


def build():
    profile = json.loads((CONTENT_DIR / "profile.json").read_text(encoding="utf-8"))
    site = profile["site"]

    # Clean & prepare dist/
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    (DIST_DIR / "posts").mkdir(parents=True, exist_ok=True)
    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, DIST_DIR, dirs_exist_ok=True)
    (DIST_DIR / ".nojekyll").write_text("", encoding="utf-8")

    # 1. Compile all Markdown blog posts in content/posts/
    posts = []
    search_index = []
    for md_file in sorted(POSTS_DIR.glob("*.md"), reverse=True):
        meta, md_body = parse_frontmatter(md_file.read_text(encoding="utf-8"))
        slug = md_file.stem
        is_phil = meta.get("category", "").lower() == "philosophy"
        html_content = markdown_to_html(md_body)
        posts.append({**meta, "slug": slug, "url": f"posts/{slug}.html", "is_phil": is_phil})

        back_href = "../index.html#philosophy" if is_phil else "../index.html#blog"
        back_label = "← 返回哲学思考" if is_phil else "← 返回首页随笔列表"
        tags_html = "".join(f'<span class="pill">{esc(t)}</span>' for t in meta["tags"])
        post_page_body = f"""
  <main class="container">
    <div class="article-wrap">
      <div style="margin-bottom:16px;">
        <a class="btn btn-secondary" href="{back_href}">{back_label}</a>
      </div>
      <article class="glass-card article-card">
        <div class="post-date">{esc(meta["date"])}</div>
        <h1>{esc(meta["title"])}</h1>
        <div class="tag-cloud" style="margin-bottom:0;">{tags_html}</div>
        <div class="article-prose">{html_content}</div>
      </article>
    </div>
  </main>"""
        full_post_html = render_shell(
            title=f"{meta['title']} · {site['name']}",
            desc=meta["summary"] or meta["title"],
            body_html=post_page_body,
            base_prefix="../",
            include_math=True,
        )
        (DIST_DIR / "posts" / f"{slug}.html").write_text(full_post_html, encoding="utf-8")

        search_index.append({
            "type": "哲学思考" if is_phil else "技术随笔",
            "title": meta["title"],
            "desc": meta["summary"],
            "tags": " ".join(meta["tags"]),
            "url": f"posts/{slug}.html",
        })

    # 2. Render Home Sections
    focus_pills = "".join(f'<span class="pill">{esc(t)}</span>' for t in site["focusTags"])

    # Section 1: Education
    edu_cards = []
    for ed in profile["education"]:
        bullets = "".join(f"<li>{esc(h)}</li>" for h in ed["highlights"])
        tags = "".join(f'<span class="pill">{esc(t)}</span>' for t in ed["tags"])
        edu_cards.append(f"""
        <article class="glass-card hoverable timeline-item">
          <span class="timeline-dot"></span>
          <div class="timeline-head">
            <h3>{esc(ed["school"])}</h3>
            <span class="period-badge">{esc(ed["period"])}</span>
          </div>
          <div class="timeline-sub">{esc(ed["degree"])} · {esc(ed["location"])}</div>
          <ul class="timeline-list">{bullets}</ul>
          <div class="tag-cloud" style="margin-bottom:0;">{tags}</div>
        </article>""")
        search_index.append({
            "type": "教育经历",
            "title": f"{ed['school']} · {ed['degree']}",
            "desc": ed["period"],
            "tags": "教育 " + " ".join(ed["tags"]),
            "url": "index.html#education",
        })

    # Section 2: Research & Competitions
    exp_cards = []
    for exp in profile["research_and_competitions"]:
        metrics = "".join(f'<span class="pill">{esc(m)}</span>' for m in exp["metrics"])
        link_html = (
            f'<a href="{esc(exp["link"])}" target="_blank" rel="noopener" style="font-weight:700;font-size:0.86rem;">{esc(exp["linkText"])}</a>'
            if exp.get("link")
            else ""
        )
        # Competition / Research photo strip (clickable lightbox!)
        exp_photos = exp.get("photos", None)
        photos_html = ""
        if exp_photos:
            thumbs = "".join(
                f'<div class="exp-photo-thumb photo-frame" data-img="{esc(ph["src"])}" data-caption="{esc(ph["caption"])}">'
                f'<img src="{esc(ph["src"])}" alt="{esc(ph["caption"])}" loading="lazy">'
                f'</div>'
                for ph in exp_photos
            )
            photos_html = f'<div class="exp-photo-strip">{thumbs}</div>'
        elif exp["category"] == "competition":
            photos_html = '<div class="exp-photo-placeholder">📷 竞赛照片预留位（放入 static/photos/ 即可展示）</div>'

        exp_cards.append(f"""
        <article class="glass-card hoverable exp-card" data-exp-cat="{esc(exp["category"])}">
          <div>
            <div class="exp-top">
              <span class="cat-badge {esc(exp["category"])}">{esc(exp["categoryLabel"])}</span>
              <span class="post-date">{esc(exp["period"])}</span>
            </div>
            <h3 style="margin-top:10px;">{esc(exp["title"])}</h3>
            <div class="exp-meta" style="margin:6px 0 10px;">{esc(exp["org"])} · {esc(exp["role"])}</div>
            <p class="exp-summary">{esc(exp["summary"])}</p>
            {photos_html}
          </div>
          <div>
            <div class="tag-cloud" style="margin-bottom:10px;">{metrics}</div>
            {link_html}
          </div>
        </article>""")
        search_index.append({
            "type": exp["categoryLabel"],
            "title": exp["title"],
            "desc": exp["summary"],
            "tags": "科研 竞赛 " + " ".join(exp["metrics"]),
            "url": "index.html#research",
        })

    # Awards strip (rendered cleanly below Research & Competitions)
    awards_list = profile.get("awards", [])
    awards_html = ""
    if awards_list:
        award_items = "".join(
            f'<div class="split-box" style="display:flex;justify-content:space-between;align-items:center;gap:10px;">'
            f'<div><strong style="color:var(--text);margin-bottom:2px;">🏆 {esc(a["title"])}</strong>'
            f'<span>{esc(a["date"])}</span></div>'
            f'<span class="period-badge" style="flex-shrink:0;">{esc(a["level"])}</span></div>'
            for a in awards_list
        )
        awards_html = f"""
      <div class="glass-card" style="padding:20px 24px;margin-top:20px;">
        <div style="font-size:0.85rem;font-weight:800;color:var(--accent);letter-spacing:0.06em;margin-bottom:12px;">HONORS &amp; AWARDS · 荣誉奖项</div>
        <div class="cards-2" style="gap:12px;">{award_items}</div>
      </div>"""
        for a in awards_list:
            search_index.append({
                "type": "荣誉奖项",
                "title": f"{a['title']} · {a['level']}",
                "desc": a["date"],
                "tags": "奖项 荣誉 竞赛",
                "url": "index.html#research",
            })

    # Dynamic Bento Stats from profile.json
    bento_stats_html = "".join(
        f'<div class="stat-box"><strong>{esc(st["value"])}</strong><span>{esc(st["label"])}</span></div>'
        for st in site.get("stats", [])
    )

    # Section 3: Personal Hobbies (Photography / Music / Fitness)
    hobbies = profile["hobbies"]
    photo = hobbies["photography"]
    photo_gear = "".join(f'<span class="pill">📷 {esc(g)}</span>' for g in photo["gear"])
    photo_cards = []
    for ph in photo["photos"]:
        c1, c2, c3 = ph["palette"]
        grad = f"linear-gradient(135deg, {c1}, {c2}, {c3})"
        img_tag = f'<img src="{esc(ph["image"])}" alt="{esc(ph["title"])}" loading="lazy">' if ph.get("image") else ""
        cap = f"{ph['title']} — {ph['location']} ({ph['exif']})"
        photo_cards.append(f"""
          <article class="glass-card hoverable photo-card">
            <div class="photo-frame" style="background:{grad};" data-img="{esc(ph.get("image", ""))}" data-caption="{esc(cap)}">
              {img_tag}
              <span class="photo-exif">{esc(ph["exif"])}</span>
            </div>
            <div class="photo-body">
              <h3>{esc(ph["title"])}</h3>
              <small>📍 {esc(ph["location"])}</small>
              <p>{esc(ph["story"])}</p>
            </div>
          </article>""")

    music = hobbies["music"]
    np_info = music["nowPlaying"]
    music_cards = "".join(
        f"""
          <article class="glass-card hoverable music-card" style="border-top-color:{esc(m["accent"])};">
            <span class="pill">{esc(m["genre"])}</span>
            <h3>{esc(m["album"])}</h3>
            <small style="color:var(--text-muted);">{esc(m["artist"])}</small>
            <p>{esc(m["note"])}</p>
          </article>"""
        for m in music["shelves"]
    )

    music_videos = "".join(
        f'<figure class="music-video"><video controls preload="metadata" playsinline src="{esc(v["src"])}"></video><figcaption>🎬 {esc(v["title"])} · {esc(v["caption"])}</figcaption></figure>'
        for v in music.get("videos", [])
    )

    fit = hobbies["fitness"]
    fit_stats = "".join(
        f"""
          <div class="glass-card fitness-stat">
            <span class="pill">{esc(st["label"])}</span>
            <div class="fitness-val">{esc(st["value"])}</div>
            <div class="progress-bar-track"><div class="progress-bar-fill" style="width:{int(st["pct"])}%"></div></div>
            <small style="color:var(--text-muted);">{esc(st["target"])}</small>
          </div>"""
        for st in fit["stats"]
    )
    fit_logs = "".join(
        f'<div class="split-box"><strong>{esc(lg["day"])}</strong><span>{esc(lg["focus"])}</span></div>'
        for lg in fit["logs"]
    )

    search_index.extend([
        {"type": "个人爱好", "title": "摄影画廊 · Photography", "desc": photo["intro"], "tags": "摄影 镜头 照片 爱好", "url": "index.html#hobbies"},
        {"type": "个人爱好", "title": "音乐唱片架 · Music", "desc": music["intro"], "tags": "音乐 歌单 专辑 爱好", "url": "index.html#hobbies"},
        {"type": "个人爱好", "title": "健身与训练日志 · Fitness", "desc": fit["intro"], "tags": "健身 力量训练 跑步 PR 爱好", "url": "index.html#hobbies"},
    ])

    # Section 4: Open-Source Courses & Repos
    course_cards = []
    for c in profile["courses_and_repos"]:
        ctags = "".join(f'<span class="pill">{esc(t)}</span>' for t in c["tags"])
        course_cards.append(f"""
        <article class="glass-card hoverable course-card accent-{esc(c["accent"])}">
          <div>
            <span class="period-badge">{esc(c["badge"])}</span>
            <h3>{esc(c["name"])}</h3>
            <p>{esc(c["description"])}</p>
          </div>
          <div>
            <div class="tag-cloud" style="margin-bottom:12px;">{ctags}</div>
            <div class="course-links">
              <a class="course-btn primary" href="{esc(c["siteUrl"])}" target="_blank" rel="noopener">🌐 在线阅读学习 ↗</a>
              <a class="course-btn" href="{esc(c["repoUrl"])}" target="_blank" rel="noopener">GitHub 仓库</a>
            </div>
          </div>
        </article>""")
        search_index.append({
            "type": "开源课程",
            "title": c["name"],
            "desc": c["description"],
            "tags": "开源 课程 " + " ".join(c["tags"]),
            "url": "index.html#courses",
        })

    # Section 4b: GitHub Starred Repositories Directory (categories on homepage -> detail pages under stars/)
    stars_path = CONTENT_DIR / "stars.json"
    stars_data = json.loads(stars_path.read_text(encoding="utf-8")) if stars_path.exists() else {"categories": []}
    star_cats = stars_data.get("categories", [])
    total_stars = sum(len(cat.get("repos", [])) for cat in star_cats)
    github_user = stars_data.get("githubUser", "youngboydontkill")

    star_dir_cards = []
    for cat in star_cats:
        c_repos = cat.get("repos", [])
        h_pills = "".join(f'<span class="pill">{esc(t)}</span>' for t in cat.get("highlights", []))
        cat_url = f"stars/{cat['slug']}.html"
        star_dir_cards.append(f"""
        <article class="glass-card hoverable course-card accent-{esc(cat.get("accent", "sky"))}">
          <div>
            <span class="period-badge">{esc(cat.get("icon", "📁"))} {len(c_repos)} 个仓库</span>
            <h3><a href="{esc(cat_url)}" style="color:var(--text);">{esc(cat["title"])}</a></h3>
            <small style="display:block;color:var(--text-muted);font-size:0.78rem;margin-bottom:8px;">{esc(cat.get("enTitle", ""))}</small>
            <p>{esc(cat["summary"])}</p>
          </div>
          <div>
            <div class="tag-cloud" style="margin-bottom:12px;">{h_pills}</div>
            <div class="course-links">
              <a class="course-btn primary" href="{esc(cat_url)}">进入目录查看 ({len(c_repos)}) →</a>
            </div>
          </div>
        </article>""")
        search_index.append({
            "type": "Star 目录",
            "title": f"{cat.get('icon', '')} {cat['title']}",
            "desc": cat["summary"],
            "tags": "github star 开源 目录 " + cat.get("enTitle", "") + " " + " ".join(cat.get("highlights", [])),
            "url": cat_url,
        })
        for r in c_repos:
            search_index.append({
                "type": "Star 仓库",
                "title": r["name"],
                "desc": f"[{cat['title']}] {r.get('desc', '')}",
                "tags": f"github star {r.get('lang', '')} {cat['title']} {cat.get('enTitle', '')}",
                "url": cat_url,
            })

    star_dir_section = ""
    if star_cats:
        star_dir_section = f"""
      <div class="star-dir-header">
        <div>
          <h3>⭐ GitHub Star 开源仓库分类目录</h3>
          <p>整理自 GitHub 账户 <code>{esc(github_user)}</code> 的 {total_stars} 个 Star 仓库，按 {len(star_cats)} 大研究与工程领域归档，点击任意目录查看完整仓库清单。</p>
        </div>
        <a class="course-btn" href="stars/index.html">查看全部 {total_stars} 个仓库 →</a>
      </div>
      <div class="cards-3">{"".join(star_dir_cards)}</div>"""

    # Section 5: Blog Posts Grid & External Notes (e.g., Feishu Wiki)
    ext_note_cards = []
    for n in profile.get("external_notes", []):
        ntags = "".join(f'<span class="pill">{esc(t)}</span>' for t in n.get("tags", []))
        ext_note_cards.append(f"""
        <article class="glass-card hoverable course-card accent-{esc(n.get("accent", "sky"))}">
          <div>
            <span class="period-badge">{esc(n.get("badge", "外部笔记"))}</span>
            <h3>{esc(n["name"])}</h3>
            <p>{esc(n["description"])}</p>
          </div>
          <div>
            <div class="tag-cloud" style="margin-bottom:12px;">{ntags}</div>
            <div class="course-links">
              <a class="course-btn primary" href="{esc(n["siteUrl"])}" target="_blank" rel="noopener">📄 打开飞书文档阅读 ↗</a>
            </div>
          </div>
        </article>""")
        search_index.append({
            "type": "外部笔记",
            "title": n["name"],
            "desc": n["description"],
            "tags": "笔记 飞书 " + " ".join(n.get("tags", [])),
            "url": "index.html#blog",
        })

    def render_post_cards(post_list):
        return "".join(
            f"""
        <article class="glass-card hoverable post-card">
          <div>
            <div class="post-date">{esc(p["date"])}</div>
            <h3 style="margin-top:6px;"><a href="{esc(p["url"])}" style="color:var(--text);">{esc(p["title"])}</a></h3>
            <p style="margin-top:8px;">{esc(p["summary"])}</p>
          </div>
          <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-top:8px;">
            <div class="tag-cloud" style="margin-bottom:0;">{"".join(f'<span class="pill">{esc(t)}</span>' for t in p["tags"])}</div>
            <a href="{esc(p["url"])}" style="font-size:0.86rem;font-weight:700;">阅读全文 →</a>
          </div>
        </article>"""
            for p in post_list
        )

    post_cards = render_post_cards([p for p in posts if not p["is_phil"]])
    philosophy_cards = render_post_cards([p for p in posts if p["is_phil"]])

    home_body = f"""
  <main class="container">
    <!-- Hero Bento -->
    <section class="hero-grid">
      <div class="glass-card hero-main">
        <div class="status-pill"><span class="status-dot"></span>{esc(site["statusText"])}</div>
        <h1>Hi, I'm <span class="gradient-text">Xin Yang (Edison)</span></h1>
        <p class="hero-tagline">{esc(site["tagline"])}</p>
        <div class="tag-cloud">{focus_pills}</div>
        <div class="hero-cta-row">
          <a class="btn btn-primary" href="#courses">🚀 探索三大开源课程</a>
          <a class="btn btn-secondary" href="#hobbies">✨ 摄影 · 音乐 · 健身</a>
          <a class="btn btn-secondary" href="#blog">📝 阅读技术随笔</a>
        </div>
      </div>

      <aside class="glass-card hero-side">
        {f'<div class="hero-portrait-wrap photo-frame" data-img="{esc(site["avatarImage"])}" data-caption="{esc(site["name"])}"><img src="{esc(site["avatarImage"])}" alt="{esc(site["name"])}" loading="eager"></div>' if site.get("avatarImage") else ''}
        <div class="profile-mini">
          <div class="avatar-lg">{esc(site["avatarInitials"])}</div>
          <div>
            <h2>{esc(site["name"])}</h2>
            <small>{esc(site["handle"])} · {esc(site["location"])}</small>
          </div>
        </div>
        <div class="bento-stats">
          {bento_stats_html}
        </div>
        <div class="social-row">
          <a class="social-chip" href="{esc(site["github"])}" target="_blank" rel="noopener">GitHub ↗</a>
          {f'<a class="social-chip" href="mailto:{esc(site["email"])}">Email ✉</a>' if site.get("email") else '<a class="social-chip" href="#courses">开源课程 ↗</a>'}
        </div>
      </aside>
    </section>

    <!-- 1. Education -->
    <section class="section" id="education">
      <div class="section-header">
        <div>
          <span class="section-kicker">01 · Education</span>
          <h2>教育经历</h2>
          <p class="section-desc">学术训练背景与核心课程基石（后续可在 content/profile.json 随时完善细节）。</p>
        </div>
      </div>
      <div class="timeline">{"".join(edu_cards)}</div>
    </section>

    <!-- 2. Research & Competitions -->
    <section class="section" id="research">
      <div class="section-header">
        <div>
          <span class="section-kicker">02 · Research &amp; Competitions</span>
          <h2>科研与竞赛经历</h2>
          <p class="section-desc">具身智能、人形机器人控制研究课题与机器人/AI 赛事实践。</p>
        </div>
        <div class="filter-tabs" role="tablist" aria-label="筛选科研与竞赛">
          <button type="button" class="tab-btn active" data-exp-filter="all">全部</button>
          <button type="button" class="tab-btn" data-exp-filter="research">科研经历</button>
          <button type="button" class="tab-btn" data-exp-filter="competition">竞赛经历</button>
        </div>
      </div>
      <div class="cards-3">{"".join(exp_cards)}</div>
      {awards_html}
    </section>

    <!-- 3. Personal Hobbies (Photography / Music / Fitness) -->
    <section class="section" id="hobbies">
      <div class="section-header">
        <div>
          <span class="section-kicker">03 · Life &amp; Passions</span>
          <h2>个人爱好</h2>
          <p class="section-desc">代码与公式之外的能量来源：用镜头定格光影、用音乐调节频率、用力量训练打磨体能。</p>
        </div>
        <div class="filter-tabs" role="tablist" aria-label="切换个人爱好分类">
          <button type="button" class="tab-btn active" data-hobby-tab="photography">📷 摄影</button>
          <button type="button" class="tab-btn" data-hobby-tab="music">🎵 音乐</button>
          <button type="button" class="tab-btn" data-hobby-tab="fitness">🏋️ 健身</button>
        </div>
      </div>

      <!-- 3a. Photography -->
      <div class="glass-card hobby-panel" data-hobby-panel="photography">
        <p class="hobby-intro">{esc(photo["intro"])}</p>
        <div class="tag-cloud">{photo_gear}</div>
        <div class="cards-3">{"".join(photo_cards)}</div>
      </div>

      <!-- 3b. Music -->
      <div class="glass-card hobby-panel hidden" data-hobby-panel="music">
        <p class="hobby-intro">{esc(music["intro"])}</p>
        <div class="now-playing">
          <div class="vinyl" aria-hidden="true"></div>
          <div>
            <span class="pill" style="margin-bottom:4px;">Now Playing · 近期单曲循环</span>
            <div style="font-weight:700;font-size:1.02rem;">{esc(np_info["title"])} — {esc(np_info["artist"])}</div>
            <small style="color:var(--text-muted);">{esc(np_info["mood"])}</small>
          </div>
        </div>
        <p style="margin:14px 0;"><a class="btn btn-primary" href="music-videos.html">🎬 我的视频展示 →</a></p>
        <div class="cards-3">{music_cards}</div>
      </div>

      <!-- 3c. Fitness -->
      <div class="glass-card hobby-panel hidden" data-hobby-panel="fitness">
        <p class="hobby-intro">{esc(fit["intro"])}</p>
        <div class="pill" style="margin-bottom:16px;">🔥 {esc(fit["split"])}</div>
        <div class="cards-3">{fit_stats}</div>
        <div class="split-grid">{fit_logs}</div>
      </div>
    </section>

    <!-- 4. Open-Source Repos & Courses -->
    <section class="section" id="courses">
      <div class="section-header">
        <div>
          <span class="section-kicker">04 · Open-Source &amp; Courses</span>
          <h2>开源仓库与在线课程</h2>
          <p class="section-desc">系统整理并持续维护的 Robotics、Diffusion 与 LLM 互动学习站点与白盒代码库。</p>
        </div>
      </div>
      <div class="cards-3">{"".join(course_cards)}</div>
      {star_dir_section}
    </section>

    <!-- 5. Blog / Digital Garden Notes -->
    <section class="section" id="blog">
      <div class="section-header">
        <div>
          <span class="section-kicker">05 · Digital Garden Notes</span>
          <h2>技术随笔与笔记</h2>
          <p class="section-desc">往 content/posts/ 放入 Markdown 文件，推送后由 GitHub Actions 自动编译上线（支持 KaTeX 公式与代码高亮）。</p>
        </div>
      </div>
      <div class="cards-2">{"".join(ext_note_cards)}{post_cards}</div>
    </section>

    <!-- 6. Philosophy & Reflections -->
    <section class="section" id="philosophy">
      <div class="section-header">
        <div>
          <span class="section-kicker">06 · Philosophy &amp; Reflections</span>
          <h2>哲学思考</h2>
          <p class="section-desc">在算法、力学与代码之外，追问意识、感知、身体与世界的底层结构（Markdown 文件头添加 category: philosophy 即可自动归入本栏）。</p>
        </div>
      </div>
      <div class="cards-2">{philosophy_cards}</div>
    </section>
  </main>"""

    home_html = render_shell(
        title=site["title"],
        desc=site["tagline"],
        body_html=home_body,
        base_prefix="",
        include_math=False,
    )
    videos_body = f"""<main class="container" style="padding-top:96px;padding-bottom:64px;">
      <p><a href="index.html#hobbies">← 返回主页</a></p>
      <h1>🎬 视频展示</h1>
      <div class="music-video-strip">{music_videos}</div>
    </main>"""
    (DIST_DIR / "music-videos.html").write_text(
        render_shell(title=f"视频展示 · {site['name']}", desc="我的视频展示", body_html=videos_body),
        encoding="utf-8",
    )
    if star_cats:
        stars_out = DIST_DIR / "stars"
        stars_out.mkdir(parents=True, exist_ok=True)

        def build_star_nav(active_slug: str) -> str:
            all_cls = "star-nav-pill active" if active_slug == "all" else "star-nav-pill"
            pills = [f'<a class="{all_cls}" href="index.html">全部 ({total_stars})</a>']
            for sc in star_cats:
                cls = "star-nav-pill active" if active_slug == sc["slug"] else "star-nav-pill"
                pills.append(
                    f'<a class="{cls}" href="{esc(sc["slug"])}.html">{esc(sc.get("icon", "📁"))} {esc(sc["title"])} ({len(sc.get("repos", []))})</a>'
                )
            return f'<nav class="star-nav" aria-label="Star 仓库分类导航">{"".join(pills)}</nav>'

        def render_repo_card(r: dict) -> str:
            meta_bits = []
            st_cnt = r.get("stars", 0)
            if isinstance(st_cnt, int):
                meta_bits.append(f'<span class="pill">★ {st_cnt:,}</span>')
            elif st_cnt:
                meta_bits.append(f'<span class="pill">★ {esc(st_cnt)}</span>')
            lang = (r.get("lang") or "").strip()
            if lang and lang != "—":
                meta_bits.append(f'<span class="pill">{esc(lang)}</span>')
            return f"""
          <article class="glass-card hoverable star-repo-card">
            <div>
              <div class="star-repo-head">
                <h3 class="star-repo-name"><a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["name"])}</a></h3>
                <div class="star-meta">{"".join(meta_bits)}</div>
              </div>
              <p style="margin:0;font-size:0.88rem;color:var(--text-muted);line-height:1.58;">{esc(r.get("desc", ""))}</p>
            </div>
            <div class="course-links">
              <a class="course-btn primary" href="{esc(r["url"])}" target="_blank" rel="noopener">前往 GitHub 仓库 ↗</a>
            </div>
          </article>"""

        all_sections_html = []
        for sc in star_cats:
            repo_cards_html = "".join(render_repo_card(r) for r in sc.get("repos", []))
            cat_body = f"""
  <main class="container" style="padding-top:96px;padding-bottom:72px;">
    <p style="margin-bottom:14px;"><a href="../index.html#courses">← 返回主页 · 开源仓库与在线课程</a></p>
    <div class="glass-card" style="padding:28px 30px;margin-bottom:22px;">
      <span class="period-badge">{esc(sc.get("icon", "📁"))} {len(sc.get("repos", []))} 个 Star 仓库 · 更新于 {esc(stars_data.get("updatedAt", ""))}</span>
      <h1 style="margin:10px 0 6px;font-size:clamp(1.6rem,3vw,2.1rem);">{esc(sc.get("icon", ""))} {esc(sc["title"])}</h1>
      <div style="color:var(--text-muted);font-size:0.9rem;margin-bottom:10px;">{esc(sc.get("enTitle", ""))}</div>
      <p style="margin:0;color:var(--text-muted);">{esc(sc["summary"])}</p>
    </div>
    {build_star_nav(sc["slug"])}
    <div class="cards-2">{repo_cards_html}</div>
  </main>"""
            (stars_out / f"{sc['slug']}.html").write_text(
                render_shell(
                    title=f"{sc['title']} · GitHub Stars · {site['name']}",
                    desc=sc["summary"],
                    body_html=cat_body,
                    base_prefix="../",
                    include_math=False,
                ),
                encoding="utf-8",
            )
            all_sections_html.append(f"""
    <section id="{esc(sc["slug"])}" style="margin-top:34px;">
      <div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;margin-bottom:14px;">
        <h2 style="margin:0;font-size:1.32rem;">{esc(sc.get("icon", ""))} {esc(sc["title"])} <small style="color:var(--text-muted);font-weight:600;">({len(sc.get("repos", []))})</small></h2>
        <a href="{esc(sc["slug"])}.html" style="font-size:0.86rem;font-weight:700;">单独查看此目录 →</a>
      </div>
      <div class="cards-2">{repo_cards_html}</div>
    </section>""")

        all_stars_body = f"""
  <main class="container" style="padding-top:96px;padding-bottom:72px;">
    <p style="margin-bottom:14px;"><a href="../index.html#courses">← 返回主页 · 开源仓库与在线课程</a></p>
    <div class="glass-card" style="padding:28px 30px;margin-bottom:22px;">
      <span class="period-badge">⭐ GitHub Stars · 共 {total_stars} 个仓库 · {len(star_cats)} 大分类</span>
      <h1 style="margin:10px 0 6px;font-size:clamp(1.6rem,3vw,2.1rem);">GitHub Star 开源仓库总览</h1>
      <p style="margin:0;color:var(--text-muted);">整理自 <a href="https://github.com/{esc(github_user)}?tab=stars" target="_blank" rel="noopener">github.com/{esc(github_user)}</a>（更新于 {esc(stars_data.get("updatedAt", ""))}），涵盖人形运控、感知跑酷、仿真与 VLA、SLAM、AI Agent、科研 Skills 与效率工具。</p>
    </div>
    {build_star_nav("all")}
    {"".join(all_sections_html)}
  </main>"""
        (stars_out / "index.html").write_text(
            render_shell(
                title=f"GitHub Star 仓库总览 · {site['name']}",
                desc=f"整理自 {github_user} 的 {total_stars} 个 GitHub Star 开源仓库分类导航。",
                body_html=all_stars_body,
                base_prefix="../",
                include_math=False,
            ),
            encoding="utf-8",
        )

    (DIST_DIR / "index.html").write_text(home_html, encoding="utf-8")
    (DIST_DIR / "assets" / "search-index.json").write_text(
        json.dumps(search_index, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"[OK] Built Digital Garden site to {DIST_DIR} ({len(posts)} posts, {len(search_index)} search entries)")


if __name__ == "__main__":
    build()
