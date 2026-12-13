# Phase 4.24 handoff package for an isolated AI checkout

이 문서는 다른 AI가 별도 체크아웃에서 독립적으로 작업할 때 사용한다. 현재 원격 저장소와 기본 브랜치는 건드리지 않는다.

## 시작 단계

1. 전용 새 폴더에 저장소를 clone하고 main의 현재 커밋을 기록한다. 기존 작업 폴더는 재사용하지 않는다.
2. AGENTS.md, HANDOFF.md, NEXT_TASK.md, CURRENT_STATUS.md, README.md, docs/PHASE4_24.md, SETUP.md, KNOWN_ISSUES.md를 읽는다.
3. Python 기본 검증을 실행한다. python -m unittest discover -s tests -v. 환경 요건이 갖춰진 경우에만 ./scripts/verify.ps1 -Snapshot424를 실행한다. 기대 결과와 제한은 최신 CURRENT_STATUS.md에서 확인한다.
4. SETUP.md를 따라 새 임시 런타임 checkout을 구성한다. 기존 BottleShip checkout은 재사용하지 않는다.
5. 조사 목표는 Phase 4.24 첫 복원에서 나타난 overlayChanged 경고의 출처와 실제 파일 무결성을 합성 파일로 재현하는 것이다.

## 격리 규칙

- 새 clone에서만 작업한다. 원격 main으로 직접 push하지 말고 PR도 만들지 않는다.
- PES, 패치, 사용자 프로필 파일은 열거나 복사하지 않는다. 기존 설치 폴더와 기존 브라우저 프로필에 접근하지 않는다.
- 수정한 파일의 경로, 패치 목록, git diff --check 결과를 기록한다. 게임 파일, API 비밀, 토큰, 임시 프로필은 결과에 넣지 않는다.
- 성공, 실패, 미확인을 구분한다. 재현 명령과 도구 버전을 기록한다.
- 외부 하위 모듈을 수정할 경우 새 임시 checkout 안에서만 작업한다.

## 결과 제출

- 격리 저장소 안에 research/phase4.25-overlay-findings.md를 작성한다.
- 원래 프로젝트 코드, NEXT_TASK.md, 원격 브랜치는 수정하지 않는다.
- 보고서, 격리 clone 경로, 기준 커밋, 결과 커밋, 변경 파일 목록, 테스트 결과와 증분 diff를 사용자에게 보고한다.
- 결과를 원래 프로젝트에 자동 반영하거나 병합하지 않는다.
