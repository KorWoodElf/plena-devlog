"""주간 개발일지 초안 준비.

- last_published.json 기준으로 각 저장소의 '지난 발행 이후' 커밋 목록을 출력
- drafts/YYYY-MM-DD.md 초안 골격을 생성 (이미 있으면 덮어쓰지 않음)
- 초안 첫 줄에 이번 글이 다루는 커밋 범위(covers)를 기록 → 발행 시 기준점으로 저장됨

사용법:
    python3 scripts/new_draft.py            # 오늘 날짜로 초안 생성
    python3 scripts/new_draft.py --log-only # 커밋 목록만 출력
"""
import datetime
import json
import os
import subprocess
import sys

WORKDIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_PATH = os.path.join(WORKDIR, "last_published.json")
DRAFTS_DIR = os.path.join(WORKDIR, "drafts")
REPOS = {"plena_cosmos": "plena_cosmos_link", "art": "art_link"}
FALLBACK_SINCE = "7 days ago"  # 기준점이 없을 때(첫 발행) 사용

TEMPLATE = """{covers}
# [Plena Cosmos] {start}~{end} 주간 개발 메모

### 🎯 이번 주 잡은 방향
> (핵심 판단이나 버린 것/취한 것 한 줄 정리)

---

### 🛠️ 이번 주 작업 내용
- **핵심 문제 및 판단**
  -
- **작업 방향성**
  -
- **진행/테스트한 내역**
  -

<!-- EN -->

# [Plena Cosmos] {start}~{end} Weekly Dev Notes

### 🎯 Direction This Week
> (one-line summary of the key decision)

---

### 🛠️ What Got Done
- **Key Problem & Decision**
  -
- **Approach**
  -
- **Progress / Tests**
  -
"""


def load_state() -> dict:
    if not os.path.exists(STATE_PATH):
        return {}
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def git(repo_dir: str, *args: str) -> str:
    return subprocess.check_output(["git", "-C", repo_dir, *args], encoding="utf-8").strip()


def main():
    log_only = "--log-only" in sys.argv
    state = load_state()
    repo_state = state.get("repos", {})
    heads = {}

    for key, link in REPOS.items():
        repo_dir = os.path.join(WORKDIR, link)
        head = git(repo_dir, "rev-parse", "HEAD")
        heads[key] = head
        base = repo_state.get(key)
        if base:
            rng = ["--no-merges", f"{base}..{head}"]
            label = f"{base[:8]}..{head[:8]}"
        else:
            rng = ["--no-merges", f"--since={FALLBACK_SINCE}", head]
            label = f"최근 {FALLBACK_SINCE} (기준점 없음)"
        log = git(repo_dir, "log", "--date=short", "--format=%h %ad %s", *rng)
        count = len(log.splitlines()) if log else 0
        print(f"\n===== {key} ({link}) — {label}, {count}개 커밋 =====")
        print(log or "(변경 없음)")

    if log_only:
        return

    today = datetime.date.today()
    last_date = state.get("published_at")
    start = (datetime.date.fromisoformat(last_date) + datetime.timedelta(days=1)) if last_date \
        else today - datetime.timedelta(days=6)
    covers = "<!-- covers: " + " ".join(f"{k}={v}" for k, v in heads.items()) + " -->"

    os.makedirs(DRAFTS_DIR, exist_ok=True)
    path = os.path.join(DRAFTS_DIR, f"{today.isoformat()}.md")
    if os.path.exists(path):
        print(f"\n⚠️ 초안이 이미 있음: {path} (덮어쓰지 않음)")
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(TEMPLATE.format(covers=covers, start=start.strftime("%Y.%m.%d"),
                                end=today.strftime("%m.%d")))
    print(f"\n📝 초안 생성: {path}")


if __name__ == "__main__":
    main()
