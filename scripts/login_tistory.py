import os
import sys
import time
from playwright.sync_api import sync_playwright

USER_DATA_DIR = os.path.expanduser("~/Documents/Orca/개발일지/.tistory_profile")
BLOG_URL = "https://plenacosmos.tistory.com"
LOGIN_URL = f"{BLOG_URL}/manage/newpost"

def main():
    os.makedirs(USER_DATA_DIR, exist_ok=True)
    print("=" * 60)
    print("브라우저 창을 실행합니다. 카카오/티스토리 로그인을 완료해 주세요.")
    print("로그인이 완료되면 세션이 영구 저장되며, 자동으로 감지하여 종료됩니다.")
    print("=" * 60)

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            headless=False,
            channel="chrome" if os.path.exists("/Applications/Google Chrome.app") else None,
            args=[
                "--no-first-run",
                "--no-default-browser-check",
                "--disable-blink-features=AutomationControlled"
            ],
            viewport={"width": 1280, "height": 800}
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(LOGIN_URL)

        # Wait until user logs in and reaches manage/newpost or manage page
        logged_in = False
        start_time = time.time()
        # Wait up to 5 minutes for login
        while time.time() - start_time < 300:
            current_url = page.url
            # If we are on manage/newpost or manage page and not on kakao login
            if "tistory.com/manage" in current_url and "kakao" not in current_url and "login" not in current_url:
                logged_in = True
                break
            time.sleep(2)

        if logged_in:
            print("\n✅ 티스토리 로그인이 성공적으로 확인되었습니다!")
            print(f"세션이 {USER_DATA_DIR} 에 안전하게 저장되었습니다.")
            time.sleep(3)
        else:
            print("\n⚠️ 로그인 제한 시간(5분)이 초과되었거나 창이 닫혔습니다.")

        context.close()

if __name__ == "__main__":
    main()
