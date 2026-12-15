# Windows 게임 웹 호환성 연구 — PES 2013 사례

[Windows Alpha 다운로드](https://github.com/sh323259/PES-Web-Compatibility/releases/tag/v0.6.10.3-alpha.1) · [설치 안내](alpha/README_KO.md) · [제한 사항](alpha/KNOWN_ISSUES.md)

**[Phase 6.11](docs/PHASE6_11.md) · 2026-12-16**　[변경 이력](CHANGELOG.md) · [로드맵](docs/ROADMAP.md) · [진단 재현](docs/PHASE4_9.md)

세션 내 AOT 재사용과 JIT 혼합 실행을 검증했다. 킥오프 대기 캐시 초기화 직후 JIT 제출은 203건에서 14건으로 감소했다. 정상 경기의 지속 성능 개선은 미확인이다.

[워커 분석](docs/PHASE6_10_2.md) · 친선 경기 약 74초 동안 에뮬레이션 워커가 논리 프로세서 하나의 98.2%를 사용했다. 워커 표본 중 71.0%는 생성된 JIT 코드 실행이었다. V8 최적화 컴파일은 다른 스레드에서 관측됐다.

[이전 측정](docs/PHASE6_10_1.md) · 친선 경기 약 95초 동안 평균 9.77 FPS를 기록했다. 시스템 CPU 평균은 29.8%, 최상위 워커는 논리 프로세서 하나 기준 98.7%, Edge 3D 엔진은 3.19%였다. RAM은 최소 9.96 GiB가 남았다.

D3D9 렌더 워커와 명령 버퍼를 교환하는 실험을 추가했다. 중간 복사는 줄었지만 FPS 개선은 미확인이다. 4.88초 지연이 있어 실험 옵션은 기본 꺼짐이다.

[6.7–6.8](docs/PHASE6_7.md) · 전환 요청이 있으면 할당량 재검사를 생략하고 이벤트 대기자 목록 복사를 줄였다. 실제 경기 재개를 확인했다. 대기 중 최장 664ms 지연은 추가 분석이 필요하다.

[6.5.1 x87](docs/PHASE6_5_1.md) · [6.6 메모리](docs/PHASE6_6.md) · x87 로컬은 끔, 연속 PUSH 주소 변환 재사용은 켬을 유지한다. 두 설정을 같은 값으로 다시 요청할 때 불필요한 JIT 재컴파일을 제거했다.

[6.5](docs/PHASE6_5.md) · 직접 연결로 킥오프 대기 중 블록 천 회당 재진입이 156회에서 48회로 줄었다. FPS 변동이 커 직접 연결은 기본 꺼짐을 유지한다. 같은 연결 설정을 다시 요청하면 JIT 캐시를 보존한다.

[6.4](docs/PHASE6_4.md) · SHUFPS 직접 생성을 합성 검증했다. 실제 경기 로딩에서는 관측됐지만 플레이 표본 약 36.9억 명령 중 실행은 0회였다. FPS 개선 근거가 없어 기본 실행 경로를 유지한다.

[6.3](docs/PHASE6_3.md) · 실제 플레이의 워커 CPU 표본 중 동적 JIT 블록이 64.21%, v86 코어 Wasm이 20.87%였다. 같은 flagLocals 설정을 다시 요청할 때 JIT 캐시를 유지하도록 수정했다. 기본 설정은 꺼짐을 유지한다.

[6.2](docs/PHASE6_2.md) · 실제 두 경기에서 프레임 시간의 93.3–93.5%가 v86 실행 구간에 있었다. 당시 JavaScript 분류에 코어 Wasm이 섞였다. 세부 비율은 6.3 재측정을 참고한다.

[6.1](docs/PHASE6_1.md) · 브라질 대 세네갈 전후반 6개 구간에서 D3D9 Present 평균 9.91 FPS, 프레임 시간 p95 138.92ms를 기록했다. 물리 화면 표시율은 미측정이다.

폴란드 대 체코를 4–0으로 완주하고 메인 메뉴 복귀 후 두 번째 경기를 시작했다. 챔피언스리그와 마스터리그 저장을 복원했다. 경기 전 흰 화면의 원인과 음향 품질은 추가 검증이 필요하다. 기본 진단에는 등록 정보가 포함되지 않는다. Android 성능은 미확인이다. 게임 파일과 실행용 번들은 제공하지 않는다.

| 확인하려는 내용 | 시작 문서 |
|---|---|
| 추가 패키지 없이 Python으로 합성 파일 검사 | [기본 검사 명령](#지금-할-수-있는-일) |
| 브라우저 실험 환경 준비 | [BottleShip v0.8.0](docs/BOTTLESHIP.md) · [누적 패치 적용](docs/PHASE4.md) |
| 시작 중 멈춤과 종료 구분 | [Windows 초기화](docs/PHASE4_8.md) · [자동 진단](docs/PHASE4_9.md) |
| 그래픽과 성능 검증 범위 | [단계별 변경 이력](CHANGELOG.md) |

## 다른 AI에서 이어서 개발하기

[인수인계 시작](HANDOFF.md) · [환경 구성](SETUP.md) · [다음 작업](NEXT_TASK.md) · [조사 자료 색인](research/INDEX.md)

## 목표

사용자가 적법하게 보유한 한국어·최신 시즌 패치가 적용된 PC판 PES 2013을 사례로, **로컬 브라우저 기반의 Windows 프로그램 호환 환경**과 기존 오픈소스 포팅 기술의 적용 가능성을 평가한다. 장기 목표는 원격 스트리밍이 아닌 휴대폰 자체에서 처리되는 실행 환경과 편리한 터치 컨트롤을 검토하는 것이다.

현재까지 OptiJuegos의 웹 포트가 공개되어 있지만 재컴파일러 소스와 사용자 임의 패치 지원은 확인되지 않았다. 이를 그대로 복제하지 않고, 독립적인 범용 호환성 기술을 평가한다. 상용 게임의 실행 코드와 자산은 프로젝트에 포함하지 않는다.

## 프로젝트 구조

```
AGENTS.md                      AI가 따라야 할 프로젝트 규칙
docs/RESEARCH.md               조사된 공개 프로젝트와 비교
docs/ROADMAP.md                단계별 목표와 판단 기준
tools/inspect_installation.py  읽기 전용 설치 폴더 검사 CLI
tools/summarize_report.py      기존 JSON에서 전체 또는 개별 파일의 의존성 요약
probes/                        자체 제작한 32비트 Direct3D 9 예제와 화면 검사 도구
runtime/                       BottleShip v0.8.0 누적 패치, 그래픽 모듈과 설치 도구
docs/BOTTLESHIP.md             로컬 실행 조건, 재현 명령, 관찰 결과
tests/test_inspector.py        합성 PE 파일 기반 단위 테스트
tests/test_summary.py          합성 보고서 기반 단위 테스트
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

## 기존 보고서에서 의존성 비교

설치 폴더를 다시 읽지 않고 전체 목록과 본체 하나를 따로 살펴볼 수 있다.

```powershell
python tools/summarize_report.py .\installation-report.json
python tools/summarize_report.py .\installation-report.json --target 'bin\app.exe'
```

`--target`에는 JSON의 설치 폴더 기준 상대 경로를 사용한다. 대소문자와 경로 구분 기호는 무시한다. 파일을 찾지 못하거나 여러 개가 일치하면 오류를 반환한다. 출력에는 경로, 해시, 원본 경고문이 포함되지 않는다.

`static_import_counts`는 모듈별로 정적 참조를 가진 바이너리 수를 집계한다. DLL 이름에 따른 분류이며 동적 호출은 포함하지 않는다. `partial`이 참이면 전체 검사 경고, 후보 수 불일치 또는 선택한 항목의 누락·오류가 있다. `inventory`는 전체 범위, `issues`는 선택 범위의 문제를 나타낸다. 기존 검사 결과의 분류 필드에 빠진 D3DX9도 원본 imports 목록으로 다시 분류한다.

## 함수 단위 호환성 비교

선택 도구인 `tools/compare_imports.py`는 Python의 pefile과 Bun, 별도 BottleShip v0.8.0 소스를 사용한다. 기본 검사기와 요약 도구는 종전대로 표준 라이브러리만 필요하다. [실행 절차와 판정 기준](docs/PHASE3.md)을 참고한다.

## 다음 단계

[60분 연속 실행](docs/PHASE4_12.md)과 브라우저 재시작 후 저장 복구를 확인했다. [부하별 통합 검사](docs/PHASE4_13.md)에서 CPU 연산 추가 시 진행 속도가 가장 크게 낮아졌다. [CPU 비교](docs/PHASE4_14.md)에서 가변 대기와 JIT 설정을 교차 검증했다. [최적화 후 60분 복합 부하 검사](docs/PHASE4_15.md)에서 초당 58.78프레임 진행과 저장 복구를 확인했다. [동기 읽기 버퍼 재사용](docs/PHASE4_16.md)은 초기 지연을 줄였지만 약 64초에 더 긴 지연이 발생해 기본값을 유지했다. [4.17](docs/PHASE4_17.md)에서 대기와 중복 재그리기를 조정해 긴 지연을 완화했다. [다음 과제](NEXT_TASK.md)는 오프라인 친선 경기 로딩과 선수 조작을 확인하는 것이다.

## 외부 구성 요소

`runtime/integration.patch`는 [BottleShip v0.8.0](https://github.com/jenissimo/bottleship/tree/v0.8.0)의 일부 소스 문맥과 이 프로젝트의 변경 사항을 포함한다. 변경 범위는 [변경 이력](CHANGELOG.md)에 정리했다. BottleShip 원본의 [Apache 2.0 라이선스](runtime/BottleShip-LICENSE.txt)와 [외부 구성 요소 고지](https://github.com/jenissimo/bottleship/blob/v0.8.0/THIRD-PARTY-NOTICES.md)를 참고한다.
