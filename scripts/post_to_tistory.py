import os
import sys
import xml.etree.ElementTree as ET
import markdown
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.expanduser("~/Documents/Orca/개발일지/.tistory_profile")
BLOG_NAME = "plenacosmos"
NEWPOST_URL = f"https://{BLOG_NAME}.tistory.com/manage/newpost"
DEFAULT_TAGS = ["플레나코스모스", "PlenaCosmos", "인디게임개발", "게임기획", "1인개발"]

def md_to_tistory_html(md_text: str) -> str:
    """Markdown을 티스토리 웹/모바일 뷰에 최적화된 HTML로 변환"""
    lines = md_text.splitlines()
    processed = [("    - " + line[4:] if line.startswith("  - ") else line) for line in lines]
    norm_md = "\n".join(processed)

    raw_html = markdown.markdown(norm_md, extensions=['extra', 'sane_lists'])
    xml_doc = f'<div class="tistory-content-wrapper">{raw_html}</div>'
    
    try:
        tree = ET.fromstring(xml_doc)
    except Exception:
        return (
            raw_html.replace('<h3>', '<h3 data-ke-size="size23">')
            .replace('<h2>', '<h2 data-ke-size="size26">')
            .replace('<ul>', '<ul data-ke-list-type="disc">')
        )

    def style_elem(elem, parent=None, grandparent=None):
        if elem.tag == 'h3':
            elem.attrib['data-ke-size'] = 'size23'
            elem.attrib['style'] = 'margin-top: 26px; margin-bottom: 12px; font-weight: 700; color: #111;'
        elif elem.tag == 'h2':
            elem.attrib['data-ke-size'] = 'size26'
            elem.attrib['style'] = 'margin-top: 32px; margin-bottom: 16px; font-weight: 700; color: #111;'
        elif elem.tag == 'blockquote':
            elem.attrib['data-ke-style'] = 'style1'
            elem.attrib['style'] = 'background: #f8f9fa; border-left: 4px solid #3b82f6; padding: 12px 18px; margin: 12px 0 20px 0; border-radius: 0 4px 4px 0;'
        elif elem.tag == 'hr':
            elem.attrib['data-ke-style'] = 'style1'
            elem.attrib['style'] = 'border: none; border-top: 1px solid #eee; margin: 24px 0;'
        elif elem.tag == 'p':
            elem.attrib['data-ke-size'] = 'size16'
            if parent is not None and parent.tag == 'blockquote':
                elem.attrib['style'] = 'line-height: 1.7; margin-bottom: 0; color: #333;'
            else:
                elem.attrib['style'] = 'line-height: 1.75; margin-bottom: 8px; color: #333;'
        elif elem.tag == 'ul':
            if parent is not None and parent.tag == 'li':
                elem.attrib['data-ke-list-type'] = 'circle'
                elem.attrib['style'] = 'margin: 6px 0 6px 0; padding-left: 20px;'
            else:
                elem.attrib['data-ke-list-type'] = 'disc'
                elem.attrib['style'] = 'margin: 10px 0 18px 0; padding-left: 20px;'
        elif elem.tag == 'audio':
            elem.attrib['controls'] = 'controls'
            elem.attrib['style'] = 'width: 100%; max-width: 520px; margin: 12px 0; display: block;'
        elif elem.tag == 'li':
            if grandparent is not None and grandparent.tag == 'li':
                elem.attrib['style'] = 'margin-bottom: 4px; color: #555; font-size: 15px;'
            else:
                elem.attrib['style'] = 'margin-bottom: 10px; font-size: 16px;'

        for child in elem:
            style_elem(child, elem, parent)

    style_elem(tree)
    return ''.join(ET.tostring(child, encoding='unicode') for child in tree)

def upload_local_images(page, image_paths: list[str]):
    """로컬 이미지 파일을 티스토리 에디터에 업로드하여 본문 끝에 삽입"""
    valid_paths = [p for p in image_paths if os.path.exists(p)]
    if not valid_paths:
        return
    print(f"🖼️ 이미지 {len(valid_paths)}개 업로드 중...")
    try:
        page.evaluate("""() => {
            const ed = window.tinymce && window.tinymce.get('editor-tistory');
            if (ed) {
                ed.focus();
                ed.selection.select(ed.getBody(), true);
                ed.selection.collapse(false);
            }
        }""")
        page.wait_for_timeout(300)

        attach_btn = page.locator("#mceu_0-open")
        if attach_btn.count() > 0 and attach_btn.first.is_visible():
            attach_btn.first.click()
            page.wait_for_timeout(500)
            with page.expect_file_chooser(timeout=10000) as fc_info:
                page.locator("#attach-image").click()
            file_chooser = fc_info.value
            file_chooser.set_files(valid_paths)
            page.wait_for_timeout(4000 + len(valid_paths) * 2000)
            print("   이미지 업로드 완료")
            return

        file_input = page.query_selector("input[type='file'][accept*='image'], input[type='file']")
        if file_input:
            file_input.set_input_files(valid_paths)
            page.wait_for_timeout(4000 + len(valid_paths) * 2000)
            print("   이미지 업로드 완료")
        else:
            print("   ⚠️ 이미지 업로드 input을 찾지 못해 건너뜁니다.")
    except Exception as e:
        print(f"   ⚠️ 이미지 업로드 중 오류: {e}")

def post_file(file_path: str, visibility: str = "public", force: bool = False, images: list[str] = None) -> str:
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    with open(file_path, "r", encoding="utf-8") as f:
        raw_content = f.read().strip()

    lines = raw_content.splitlines()
    title = f"[{BLOG_NAME}] 개발 메모"
    body_lines = lines
    if lines and lines[0].startswith("# "):
        title = lines[0].replace("# ", "").strip()
        body_lines = lines[1:]

    html_content = md_to_tistory_html("\n".join(body_lines).strip())
    print(f"📌 발행 대상: {title}")
    print(f"📄 마크다운 파일: {file_path}")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=True,
            channel="chrome" if os.path.exists("/Applications/Google Chrome.app") else None,
            args=[
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled"
            ],
            viewport={"width": 1280, "height": 900}
        )
        page = context.new_page()

        print("1. 관리자 세션 접속 및 검증 중...")
        page.goto("https://plenacosmos.tistory.com/manage/posts", timeout=30000)
        page.wait_for_timeout(3000)

        # 자동 로그인 복원
        if "login" in page.url or "accounts.kakao.com" in page.url:
            print("   저장된 카카오 간편로그인 세션 복원 중...")
            kakao_btn = page.query_selector(".btn_login.link_kakao_id, a.btn_login")
            if kakao_btn:
                kakao_btn.click()
                page.wait_for_timeout(3000)
            profile_btn = page.query_selector("a.wrap_profile, .list_easy li a")
            if profile_btn:
                profile_btn.click()
                page.wait_for_timeout(5000)

            if "manage/posts" not in page.url:
                page.goto("https://plenacosmos.tistory.com/manage/posts")
                page.wait_for_timeout(4000)

        # 중복 발행 방지 체크
        if not force:
            print("2. 중복 발행 여부 확인 중...")
            check_data = page.evaluate("""async () => {
                try {
                    const res = await fetch('/manage/posts.json?category=-3&page=1&searchKeyword=&searchType=title&visibility=all');
                    return await res.json();
                } catch (e) {
                    return null;
                }
            }""")
            if check_data and "items" in check_data:
                for item in check_data["items"]:
                    existing_title = item.get("title", "").strip()
                    if title == existing_title:
                        post_id = item.get("id")
                        print(f"⚠️ 이미 동일한 제목의 글이 발행되어 있습니다. (글 번호: {post_id})")
                        context.close()
                        return f"https://{BLOG_NAME}.tistory.com/{post_id}"

        # 글쓰기 페이지 진입
        print("3. 글쓰기 페이지 진입...")
        page.goto(NEWPOST_URL, timeout=30000)
        page.wait_for_timeout(3000)

        if "manage/newpost" not in page.url:
            raise RuntimeError(f"글쓰기 페이지 진입 실패: 현재 URL={page.url}")

        print("4. 제목 입력 중...")
        page.wait_for_selector("#post-title-inp", timeout=10000)
        page.fill("#post-title-inp", title)
        page.wait_for_timeout(500)

        print("5. 본문 동기화 중...")
        frame = page.frame_locator("#editor-tistory_ifr")
        body = frame.locator("body#tinymce")
        body.click()
        page.wait_for_timeout(500)

        page.evaluate("""(html) => {
            const ed = window.tinymce.get('editor-tistory');
            if (ed) {
                ed.focus();
                ed.setContent(html);
                ed.fire('change');
                ed.fire('input');
                ed.fire('keyup');
                ed.setDirty(true);
                ed.save();
            }
        }""", html_content)
        page.wait_for_timeout(1000)

        if images:
            upload_local_images(page, images)

        # 태그 자동 입력
        print("6. 태그 자동 입력 중...")
        try:
            tag_input = page.query_selector("#tagText")
            if tag_input:
                for t in DEFAULT_TAGS:
                    tag_input.fill(t)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(200)
                print(f"   태그 등록 완료: {', '.join(DEFAULT_TAGS)}")
        except Exception as e:
            print(f"   태그 입력 건너뜀: {e}")

        # 발행 레이어 열기
        print("7. 발행 레이어 열기...")
        page.click("#publish-layer-btn")
        page.wait_for_timeout(1500)

        if visibility == "public":
            print("8. 공개 발행 설정...")
            page.evaluate("""() => {
                const r = document.getElementById('open20');
                if (r) r.click();
            }""")
            page.wait_for_timeout(800)

        print("9. 최종 발행 버튼 클릭...")
        page.evaluate("() => document.querySelector('#publish-btn').click()")
        print("10. 발행 처리 대기 중...")
        page.wait_for_timeout(6000)

        published_url = page.url
        print(f"🎉 성공적으로 발행되었습니다! 최종 URL: {published_url}")
        context.close()
        return published_url

if __name__ == "__main__":
    import datetime
    today = datetime.date.today()
    default_target = os.path.expanduser(f"~/Documents/Orca/개발일지/{today.strftime('%Y-%m')}/{today.strftime('%Y-%m-%d')}.md")
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    target_file = args[0] if len(args) > 0 else default_target
    visibility_mode = args[1] if len(args) > 1 else "public"
    force_flag = "--force" in sys.argv
    image_list = []
    for i, a in enumerate(sys.argv):
        if a == "--images" and i + 1 < len(sys.argv):
            image_list = [p.strip() for p in sys.argv[i + 1].split(",") if p.strip()]
    post_file(target_file, visibility_mode, force=force_flag, images=image_list)
