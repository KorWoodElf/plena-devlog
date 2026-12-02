import glob
import json
import os
import re
import subprocess
import markdown

WORKDIR = "/Users/mac/Documents/Orca/개발일지"
DOCS_DIR = os.path.join(WORKDIR, "docs")
ASSETS_DIR = os.path.join(DOCS_DIR, "assets")


def parse_post(md_path: str) -> dict:
    with open(md_path, "r", encoding="utf-8") as f:
        raw = f.read().strip()

    filename = os.path.basename(md_path)
    date_slug = filename.replace(".md", "")

    # <!-- EN --> 구분자로 한글 / 영어 분리
    if "<!-- EN -->" in raw:
        ko_raw, en_raw = raw.split("<!-- EN -->", 1)
    else:
        ko_raw, en_raw = raw, ""

    def extract_title_and_html(text: str):
        lines = text.strip().splitlines()
        title = date_slug
        body_lines = lines
        if lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
            body_lines = lines[1:]
        body_md = "\n".join(body_lines).strip()
        # 2칸 들여쓰기 리스트 -> 4칸 정규화
        norm_lines = [("    - " + l[4:] if l.startswith("  - ") else l) for l in body_md.splitlines()]
        html = markdown.markdown("\n".join(norm_lines), extensions=["extra", "sane_lists"])
        return title, html

    ko_title, ko_html = extract_title_and_html(ko_raw)
    en_title, en_html = extract_title_and_html(en_raw) if en_raw.strip() else ("", "")

    return {
        "id": date_slug,
        "date": date_slug,
        "ko_title": ko_title,
        "ko_html": ko_html,
        "en_title": en_title,
        "en_html": en_html,
    }


def build_site():
    os.makedirs(DOCS_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)

    md_files = sorted(glob.glob(os.path.join(WORKDIR, "20??-??", "*.md")), reverse=True)
    posts = [parse_post(p) for p in md_files]

    posts_json = json.dumps(posts, ensure_ascii=False)

    index_html = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Plena Cosmos — 개발일지 (Devlog)</title>
<style>
  :root {{
    --bg: #0d1117;
    --card: #161b22;
    --border: #30363d;
    --text: #e6edf3;
    --muted: #8b949e;
    --accent: #58a6ff;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Noto Sans KR", sans-serif;
    line-height: 1.7;
  }}
  header {{
    border-bottom: 1px solid var(--border);
    background: rgba(22, 27, 34, 0.85);
    backdrop-filter: blur(8px);
    position: sticky;
    top: 0;
    z-index: 10;
  }}
  .header-inner {{
    max-width: 820px;
    margin: 0 auto;
    padding: 16px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
  }}
  .brand {{
    font-size: 18px;
    font-weight: 700;
    letter-spacing: -0.3px;
  }}
  .brand span {{ color: var(--accent); }}
  .lang-switch {{
    display: inline-flex;
    background: var(--bg);
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
  }}
  .lang-btn {{
    background: transparent;
    color: var(--muted);
    border: none;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
  }}
  .lang-btn.active {{
    background: var(--accent);
    color: #0d1117;
  }}
  main {{
    max-width: 820px;
    margin: 28px auto 64px;
    padding: 0 20px;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }}
  article {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 24px 28px;
  }}
  .post-date {{
    font-size: 12px;
    color: var(--muted);
    margin-bottom: 6px;
  }}
  article h2 {{
    margin: 0 0 16px;
    font-size: 21px;
    line-height: 1.35;
  }}
  article h3 {{
    margin: 22px 0 10px;
    font-size: 16px;
    color: var(--accent);
  }}
  article blockquote {{
    margin: 12px 0 18px;
    padding: 10px 16px;
    border-left: 3px solid var(--accent);
    background: rgba(88, 166, 255, 0.08);
    border-radius: 0 6px 6px 0;
  }}
  article blockquote p {{ margin: 0; }}
  article hr {{
    border: none;
    border-top: 1px solid var(--border);
    margin: 18px 0;
  }}
  article ul {{ padding-left: 20px; margin: 8px 0; }}
  article li {{ margin-bottom: 6px; }}
  article a {{ color: var(--accent); text-decoration: none; }}
  article a:hover {{ text-decoration: underline; }}
  article img {{ max-width: 100%; border-radius: 8px; margin: 12px 0; }}
  article audio {{ width: 100%; margin: 12px 0; }}
  @media (max-width: 600px) {{
    article {{ padding: 18px; }}
  }}
</style>
</head>
<body>
<header>
  <div class="header-inner">
    <div class="brand"><span>Plena Cosmos</span> Devlog</div>
    <div class="lang-switch">
      <button class="lang-btn active" id="btn-ko" onclick="setLang('ko')">한국어</button>
      <button class="lang-btn" id="btn-en" onclick="setLang('en')">English</button>
    </div>
  </div>
</header>
<main id="posts"></main>
<script>
const POSTS = {posts_json};
let currentLang = 'ko';

function render() {{
  const root = document.getElementById('posts');
  root.innerHTML = POSTS.map(p => {{
    const useEn = currentLang === 'en' && p.en_html;
    const title = useEn ? p.en_title : p.ko_title;
    const html = useEn ? p.en_html : p.ko_html;
    const badge = (currentLang === 'en' && !p.en_html) ? ' (KO only)' : '';
    return `
      <article id="${{p.id}}">
        <div class="post-date">${{p.date}}${{badge}}</div>
        <h2>${{title}}</h2>
        <div class="post-body">${{html}}</div>
      </article>
    `;
  }}).join('');
}}

function setLang(lang) {{
  currentLang = lang;
  document.getElementById('btn-ko').classList.toggle('active', lang === 'ko');
  document.getElementById('btn-en').classList.toggle('active', lang === 'en');
  render();
}}

render();
</script>
</body>
</html>
"""
    with open(os.path.join(DOCS_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_html)
    print(f"✅ 사이트 빌드 완료: {len(posts)}개 포스트 -> docs/index.html")


def git_push():
    subprocess.run(["git", "-C", WORKDIR, "add", "."], check=True)
    status = subprocess.check_output(["git", "-C", WORKDIR, "status", "--porcelain"], encoding="utf-8").strip()
    if not status:
        print("변경사항이 없어 푸시를 건너뜁니다.")
        return
    subprocess.run(["git", "-C", WORKDIR, "commit", "-m", "Update devlog"], check=True)
    subprocess.run(["git", "-C", WORKDIR, "push", "-u", "origin", "main"], check=True)
    print("🚀 GitHub Pages 푸시 완료: https://korwoodelf.github.io/plena-devlog/")


if __name__ == "__main__":
    build_site()
    git_push()
