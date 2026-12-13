# Phase 4.19 · 초기화 API 비교와 수정

2026-12-13 · Windows x86 기본 실행과 Edge 159.0.4402.55 · BottleShip v0.8.0

**이름으로 호출한 SysAllocString과 CancelWaitableTimer의 실패를 재현하고 수정했다.** 같은 자체 제작 x86 실행 파일을 먼저 Windows에서 실행하고 WGB에 담아 Edge에서 시험했다. 원본 게임 파일은 사용하지 않았다.

| 독립 실행 예제 | Windows | 수정 전 Edge | 수정 후 Edge |
|---|---|---|---|
| SysAllocString 이름으로 가져오기 | 통과 | 12 · 할당 실패 | 3/3 통과 |
| GetProcAddress로 번호 2 조회 | 통과 | 통과 | 3/3 통과 |
| 대기 타이머 취소와 재설정 | 통과 | 22 · 취소 실패 | 3/3 통과 |
| GetAdaptersInfo | 통과 | 통과 | 3/3 통과 |
| GetAdaptersAddresses | 통과 | 통과 | 3/3 통과 |

## 변경 사항

- **문자열** — oleaut32의 이름 내보내기를 기존 번호 2 구현에 연결했다. 두 예제에서 각각 한글을 포함한 UTF-16 문자열의 길이와 내용, 종료 문자, 해제를 32회 확인했다. 빈 문자열과 NULL도 분리해 검사했다. 메모리 누수 자체는 측정하지 않았다.
- **타이머** — kernel32에 인수 1개를 등록하고 스케줄러의 예약을 취소한다. 이미 신호가 발생한 수동 리셋 이벤트는 상태를 유지한다. 핸들을 닫을 때 예약과 기록을 정리한다. 최초 만료 전 취소, 반복 취소, 재설정, 닫힌 핸들과 NULL의 오류 6, 자동 리셋 타이머의 다음 주기 억제를 검사했다. 복제 핸들과 APC 콜백은 미검증이다.
- **어댑터** — 기존 구현을 유지했다. 두 API 모두 크기 질의, 1바이트 버퍼의 오류 111, 재시도와 결과 구조의 기본 필드, 경계 바로 다음 바이트를 확인했다. Windows에서 안내 크기보다 1바이트 작은 버퍼로도 최신 API가 기대한 오류 조건을 충족하지 않아, 기준 시험부터 1바이트 버퍼를 사용했다. 실제 주소나 어댑터 이름은 기록하지 않는다.

## 판정과 회귀 검사

진단기의 nonzero_exit 중 의도한 완료 코드 119만 성공으로 인정한다. PE 로드 이벤트가 있어야 하며 DLL 누락과 미구현 경고가 없어야 한다. 실패 코드는 probes/api419.c의 CHECK 번호다. 수정 전 12와 22에서 각각 해당 API의 미구현 경고를 관측했다. 수정 후 세 차례 총 15회 모두 통과했다.

기존 4.8 초기화 10항목, 4.9 시작 진단 4개, BottleShip 단위 테스트 29개, 타입 검사와 Python 50개가 통과했다. 4.18의 다른 정적 후보나 실제 게임 시작 여부는 이번 결과로 판정하지 않는다.

## 재현

새 환경은 SETUP.md 절차로 누적 패치를 적용한다. 4.18 적용본은 대신 BottleShip 루트에서 별도 증분 패치에 git apply --check를 먼저 실행한 뒤 git apply로 적용한다. 로컬 Vite 서버를 5174 포트에서 재시작한다.

~~~powershell
# 프로젝트 루트에서 자체 예제 5개를 Windows와 Edge에서 검사
./scripts/verify.ps1 -Api419
# 기존 합성 WGB가 준비된 상태에서 회귀 검사
node probes/check_diag49.cjs ../lab
node probes/check_services.cjs ../lab --init
Push-Location ../bottleship-v080
bun run typecheck
bun test tools/tests/kernel32-waitable-timer.test.ts tools/tests/iphlpapi-topology.test.ts tools/tests/oleaut32-ordinal-150.test.ts tools/tests/savestate-oleaut32.test.ts
Pop-Location
~~~

별도 위치의 체크아웃은 ./probes/build_api419.ps1 -BottleShip 경로 명령으로 빌드한 뒤 node probes/check_api419.cjs ../lab 을 실행한다. 각 실행은 build/api419.json을 교체한다. 어댑터가 없거나 열거 도중 구성이 바뀌면 Windows 기준 시험부터 실패할 수 있다.
