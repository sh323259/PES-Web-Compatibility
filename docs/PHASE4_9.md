# Phase 4.9 · 시작 단계 자동 진단

BottleShip v0.8.0 개발 서버의 전용 Playwright 워커에서만 __startup49를 켠다. 일반 실행에서는 추적 메시지를 보내지 않는다. 원본 파일 경로, 메모리 덤프와 콘솔 전문은 저장하지 않는다. 워커의 추가 이벤트는 처음 128건까지 보내고 초과 시 truncated를 한 번 기록한다.

| 자체 예제 | 관찰 결과 | 판정 |
|---|---|---|
| exit-49 | GetProcessIoCounters 미구현, absent49.dll 조회 실패 후 코드 0 | 정상 종료 |
| fault-49 | 게스트의 의도적인 잘못된 주소 쓰기, crashed=true, 0xC0000005 | 충돌 |
| wait-49 | Sleep 반복, 렌더 통계 요청에 응답, 첫 화면 없음 | 대기 |
| init48 | probehelper 매핑과 DllMain 대기열 등록 후 first_present | 첫 프레임 제출 |

두 번 연속 네 시나리오의 결과와 이벤트가 일치했다. Phase 4.7과 4.8 각 10개, Bun 112개, Python 19개와 타입 검사도 통과했다.

## 재현

[4.8 준비 절차](PHASE4_8.md)를 따른다. 새 v0.8.0에는 최신 runtime/apply_graphics.py를 한 번 적용한다. 4.8 적용본에는 대신 BottleShip-phase4.8-to-4.9.patch만 git apply로 적용한다. 로컬 Vite 서버를 5174 포트에서 재시작한다. 프로젝트 루트에서 실행한다.

```powershell
./probes/build_services.ps1 -Init
./probes/build_diag49.ps1
node probes/check_diag49.cjs ../lab
python probes/report_diag49.py
```

build/diag49.json에 결과를 자동 기록한다. 기존 파일이 있으면 시나리오별 직전 판정과 이벤트 순서 및 필드를 비교해 changed에 표시한다. 시각과 응답 횟수는 제외한다. 이전 파일은 교체된다. 마지막 명령으로 build/diag49.html을 생성한다.

## 해석 범위

- 경과 시간은 호스트에서 페이지 준비부터 잰다. 400ms마다 통계를 요청한다. PE 로드 후 8.5초 이상 첫 화면과 종료가 없고 최근 1.2초 안에 응답하면 대기로 본다. 로드 요청 후 13초 관찰 한도에서 최근 응답이 없으면 no_reply로 둔다. 호스트 호출 지연으로 실제 시간은 길어질 수 있다.
- 대기는 무한 루프나 교착의 증명이 아니다. 첫 제출에서 관측을 종료한다. 화면 표시 성공은 별도 --init 픽셀 검사로 확인한다.
- TLS 테이블 주소 존재와 DLL 초기화 대기열 등록은 호출 완료를 보장하지 않는다. 미구현 경고는 Logger.unimplemented에 도달한 호출만, DLL 누락은 LoadLibrary 계열 notFound 분기만 기록한다. 상세 내부 원인은 추가 확인이 필요하다.
- 실제 게임 및 Android 검증은 수행하지 않았다.
