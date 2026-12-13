"""Decode the synthetic DLL trace and require two comparable runs per case."""
import json
from pathlib import Path

CASES = {
    "refs": "같은 DLL에 대한 두 참조",
    "reload": "마지막 해제 후 재로드",
    "chain": "상위 DLL만 명시적으로 로드",
    "pin": "직접 참조 유지 후 상위부터 해제",
    "reverse": "직접 참조를 먼저 해제",
    "directfail": "직접 로드 대상의 초기화 거부",
    "childfail": "하위 DLL의 초기화 거부",
    "parentfail": "상위 DLL의 초기화 거부",
    "both": "같은 파일명과 다른 절대 경로",
}
STATUS = {
    10: "추가 조건 충족", 78: "두 번째 경로 로드 실패", 79: "하위 핸들 조기 소멸",
    80: "상위 경유 호출 실패", 81: "함수 조회 실패", 82: "거부 후에도 핸들 반환",
    83: "오류 1114 불일치", 84: "상위 모듈 잔류", 85: "하위 모듈 잔류",
    86: "직접 로드 실패", 87: "상위 로드 실패", 88: "공유 데이터 불일치",
    89: "해제 실패 또는 모듈 잔류", 90: "직접 참조 보존 실패", 91: "직접 참조 해제 실패",
    92: "첫 호출 실패", 93: "경로 변환 실패", 94: "같은 핸들 반환",
    95: "두 DLL의 데이터 혼동", 96: "두 번째 해제 후 상태 오류",
    97: "참조 수 불일치", 98: "기존 상태 소실", 99: "재로드 상태 오류",
}


def explain(expected, actual):
    if actual == expected:
        return "일치"
    if actual is None:
        return "정상 종료 코드 없음"
    if actual % 100 == 10:
        return "초기화·해제 순서 불일치"
    return STATUS.get(actual % 100, "기타 불일치")


def compare(runs, case, native):
    pair = [r for r in runs if r["name"] == case + "-421"]
    if sorted(r["trial"] for r in pair) != [1, 2] or len(native) != 2:
        raise ValueError("Expected two trials per platform")
    codes = []
    for r in pair:
        if native != [r["expected"]] * 2:
            raise ValueError("Invalid native reference")
        exits = [e for e in r["events"] if e["stage"] == "process_exit"]
        codes.append(exits[0]["code"] if len(exits) == 1 and r["outcome"] == "nonzero_exit"
                     and not exits[0].get("crashed") else None)
    if codes[0] != codes[1]:
        return codes, "반복 결과 불일치"
    note = explain(native[0], codes[0])
    if note == "일치" and not all(r["pass"] for r in pair):
        note = "진단 이벤트 확인 필요"
    return codes, note


def main():
    root = Path("build/loader421")
    native, browser = [json.loads((root / f"{key}.json").read_text(encoding="utf8"))
                       for key in ("native", "browser")]
    rows = ["| 검사 | Windows | Edge | 판정 |", "|---|---:|---:|---|"]
    for case, title in CASES.items():
        codes, note = compare(browser["runs"], case, native[case])
        shown = " / ".join(map(str, dict.fromkeys(codes)))
        rows.append(f"| {title} | {native[case][0]} | {shown} | {note} |")
    (root / "results.md").write_text("\n".join(rows) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
