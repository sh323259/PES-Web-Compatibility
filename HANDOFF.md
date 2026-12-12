# AI 개발 인수인계

이 저장소는 Windows x86 프로그램의 브라우저 호환성 연구를 위한 코드와 실험 기록을 담는다. 이전 채팅이나 별도 조사 폴더 없이 아래 순서로 진행할 수 있다.

1. [작업 지침](AGENTS.md), [현재 상태](CURRENT_STATUS.md), [다음 과제](NEXT_TASK.md)를 읽는다. 사용자가 별도 목표를 주면 그 목표를 우선한다.
2. `git status -sb`와 `git log -3 --oneline`으로 로컬 변경과 기준점을 확인한다. 다른 작업자의 수정 사항은 보존한다.
3. [환경 구성](SETUP.md)에 따라 기본 검사와 브라우저 기준 검사를 실행한다. [알려진 문제](KNOWN_ISSUES.md)를 먼저 확인한다.
4. [기술 결정](DECISIONS.md)과 [근거 검토](research/VERIFIED_FINDINGS.md)를 확인한다. 처음에는 한 가지 가설만 합성 예제로 재현한다.
5. 변경 전후 결과, 도구 버전, 남은 한계를 문서에 남긴다. 다음 인수인계 시 CURRENT_STATUS와 NEXT_TASK도 갱신한다.

## 다른 하네스에 전달할 문장

```text
https://github.com/sh323259/PES-Web-Compatibility 의 main을 새 폴더에 클론하거나 기존 체크아웃을 확인해.
AGENTS.md와 HANDOFF.md를 읽고 SETUP.md에 따라 기준 검사를 재현해.
NEXT_TASK.md의 첫 번째 실험을 진행하고 관찰 결과와 미확인 사항을 구분해서 보고해.
게임 파일과 개인 설정은 사용하지 말고 기존 변경을 보존해. 원격 업로드는 요청이 있을 때만 해.
```

## 변경 사항을 남길 위치

- 분석기와 테스트는 tools/, tests/, 합성 예제와 판독기는 probes/에 둔다.
- 옆 폴더 BottleShip의 수정은 이 저장소에 자동 반영되지 않는다. 기존 누적 패치와 runtime/*.ts를 적용한 상태에서 작업 전후 차이만 추출한다. 사전 생성된 인덱스·개인 설정·번들은 제외한다.
- 새 변경은 runtime/integration.patch에 반영한다. apply_graphics.py가 별도 복사하는 네 모듈은 runtime/의 원본을 수정한다. 새 v0.8.0에서 설치와 검증을 반복한다.
- build/의 로그와 브라우저 상태, 외부 조사 원문, 선택형 컴파일러는 로컬에만 둔다. 공개 자료에는 개인 경로와 원본 데이터를 넣지 않는다.
