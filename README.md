# Windows 게임 웹 호환성 연구 — PES 2013 사례

> 상태: Phase 0 준비 완료 / 실제 게임 구동 및 패치 호환성 미검증
>
> 작성일: 2026-12-11

## 목표

사용자가 적법하게 보유한 한국어·최신 시즌 패치가 적용된 PC판 PES 2013을 사례로, **로컬 브라우저 기반의 Windows 프로그램 호환 환경**과 기존 오픈소스 포팅 기술의 적용 가능성을 평가한다. 장기 목표는 원격 스트리밍이 아닌 휴대폰 자체에서 처리되는 실행 환경과 편리한 터치 컨트롤을 검토하는 것이다.

현재까지 OptiJuegos의 웹 포트가 공개되어 있지만 재컴파일러 소스와 사용자 임의 패치 지원은 확인되지 않았다. 이를 그대로 복제하지 않고, 독립적인 범용 호환성 기술을 평가한다. 상용 게임의 실행 코드와 자산은 프로젝트에 포함하지 않는다.

## 프로젝트 구조

```
AGENTS.md                      Codex가 따라야 할 프로젝트 규칙
docs/RESEARCH.md               조사된 공개 프로젝트와 비교
docs/ROADMAP.md                단계별 목표와 판단 기준
tools/inspect_installation.py  읽기 전용 설치 폴더 검사 CLI
tests/test_inspector.py        합성 PE 파일 기반 단위 테스트
```

## 지금 할 수 있는 일

Python 3.10 이상(추가 패키지 없음)에서 다음 명령을 실행한다.

```powershell
python -m unittest discover -s tests -v
python tools/inspect_installation.py --help
```

사용자가 실제 설치 경로를 알려준 경우에만 다음처럼 검사한다. 이 명령은 폴더 내용을 실행하거나 수정하지 않으며, 바이너리의 전체 복제본이나 게임 자산을 만들지 않는다. 결과는 표준 출력 또는 지정한 새 JSON 파일에 기록한다.

```powershell
python tools/inspect_installation.py 'D:\Games\Example' --output .\installation-report.json
```

보고서에는 파일 확장자별 수량·크기, PE 헤더에서 확인된 아키텍처 및 import DLL 이름, 모딩 폴더/데이터 형식의 존재 여부가 들어간다. 경로는 절대 경로 대신 설치 폴더 기준 상대 경로로 기록한다. SHA-256은 `--hash`로 선택적으로 활성화할 수 있다.

주의: import 목록만으로 모든 런타임 의존성, 암호화/DRM, 런타임 동적 로딩, 패치 호환성 또는 실행 가능 여부를 확정할 수 없다.

## Codex에서 이어가기

`AGENTS.md`와 `docs/ROADMAP.md`를 최초 컨텍스트로 사용한다. 사용자의 설치 경로가 필요하며, 해당 경로를 제공받기 전에는 임의로 드라이브 전체를 검색하지 않는다. 합성 테스트가 통과한 후 설치본 진단 → 범용 런타임의 비상용 테스트 → 지원 범위 비교 순으로 나아간다.
