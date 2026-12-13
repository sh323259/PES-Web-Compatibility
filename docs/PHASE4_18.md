# Phase 4.18 · PES 2013 실행 준비와 호환성 격차

2026-12-13 · Windows x86 설치본 · BottleShip v0.8.0과 4.17까지의 누적 패치

**시작 단계의 실패를 구분할 준비가 됐다.** 게임 실행 여부는 아직 확인하지 않았다. 첫 시험에서는 로더가 일반 참조를 연결하고 TLS 초기화를 마치는지부터 관찰한다. 330개 참조 중 300개가 구현으로 분류됐다는 수치는 성공 확률이나 화면 출력 보장이 아니다.

## 설치본에서 확인한 범위

- 읽기 전용 인벤토리에서 99,620개 파일과 44,005,569,473바이트를 확인했다. IMG 44개가 10,826,745,056바이트다. 모두 시작에 필요한지는 알 수 없다.
- x86 바이너리는 메인 EXE 1개, DLL 30개, 보조 EXE 6개다. 메인은 PE32이고 TLS 디렉터리가 있다. CLR 디렉터리는 보조 EXE 1개에서만 확인했다.
- 메인은 일반 DLL 18종과 지연 로드 DLL 1종을 참조한다. 게임 파일을 복제하거나 실행하지 않았다. 현재 설치본과 순정판의 차이는 측정하지 않았다.

## 메인 실행 파일

| 로드 방식 | 참조 | 구현으로 분류 | 고정 반환 | 미구현으로 분류 |
|---|---:|---:|---:|---:|
| 일반 | 297 | 281 | 1 | 15 |
| 지연 | 33 | 19 | 0 | 14 |

기존 단일 파일 검사와 새 일괄 검사의 메인 결과가 일치했다. 일반 참조도 실제 함수 호출 시점은 알 수 없다. 동적 DLL 선택, COM 메서드, 파일 접근과 셰이더 실행은 이 표로 판정할 수 없다.

### 소스와 대조한 결과

| 대상 | 개수 | 확인한 내용과 다음 검사 |
|---|---:|---|
| 일반 API | 12 | 아래 목록은 worker/modules에서 같은 이름의 구현을 찾지 못했다. 첫 호출 시 반환값과 오류 처리를 확인한다. |
| SysAllocString | 1 | 메인은 이름으로 요청한다. oleaut32.ts에서 번호 2의 구현을 찾았다. 이름으로도 해당 구현에 연결되는지 확인한다. |
| GetAdaptersInfo, GetAdaptersAddresses | 2 | iphlpapi.ts에 가상 어댑터 조회 구현이 있다. 필요한 버퍼 크기와 재시도 결과를 검사한다. |
| SetThreadAffinityMask | 1 | kernel32/process/process.ts에서 1을 반환한다. 스레드 배치 효과는 기대하지 않는다. |
| 지연 Winsock | 14 | ws2_32.ts가 소켓 함수를 동적으로 등록한다. wsa-stub-shared.ts와 wsa-network-api.ts에서 14개 처리 경로를 확인했다. 실제 연결 동작은 미검증이다. |

자동 분류상 미구현 29개 중 16개는 처리 코드가 있어 원래 분류를 그대로 보고하되 결함으로 확정하지 않았다. 위 소스 경로는 BottleShip의 src/worker/modules 기준이다.

- 타이머·문자열 주변 기능을 우선 확인한다. 일반 참조 중 CancelWaitableTimer, CryptSetHashParam, SHGetFileInfoW가 남았다.
- 네트워크 관련 9개는 GetBestInterface, GetBestRoute, GetIfEntry, GetIpAddrTable, GetIpForwardTable, GetNetworkParams, SetIpForwardEntry, HttpAddRequestHeadersA, InternetReadFileExA다. 오프라인 시작에서도 호출될 수 있다.

## 패치 DLL과 보조 프로그램

메인에서 로컬 DLL과 이름이 겹치는 항목은 D3DX9_43 하나다. 하위 폴더의 DLL 내보내기 표에 14개 참조가 모두 있다. 실제로 그 DLL을 선택하는지, 런타임 구현이 우선하는지는 미확인이다. 다른 패치 DLL의 자동 로드도 가정하지 않았다.

DLL 30개에서 읽은 참조 2,176개 중 229개가 로컬 후보의 내보내기 표에 있었다. 나머지 1,947개를 중복 제거한 418개 중 구현 382개, 고정 반환 4개, 미구현 30개, 모듈 지원 미확인 2개였다. 마지막 두 항목은 GetUserProfileDirectoryA와 OpenPrinterA다. **DLL 하나의 지연 로드 표가 판독되지 않았다.** 일반 참조 16개는 포함했다. 보조 EXE 참조 1,022개는 별도 집계했다. 이 수치를 메인 실행의 필수 요구 사항에 더하지 않는다.

## 실행 전에 통과할 검사

1. **로더와 초기화** — 합성 x86 프로그램에서 SysAllocString 이름·번호 호출, 문자열 길이와 해제, 타이머 취소를 각각 분리한다. TLS 진입과 완료, DLL 선택 및 첫 실패를 구분한다.
2. **파일 접근** — 4.3에서 확인한 로컬 범위 읽기와 분리된 쓰기 영역을 기준으로 한다. 4.3의 41 GiB 합성 WGB 시험은 설치 폴더 직접 연결을 검증하지 않았다. 원본에 쓰지 않고 경로 대소문자, 임의 위치 읽기, 저장 후 복구를 확인할 수 있어야 한다.
3. **첫 화면** — D3D9·D3DX9 초기화, 첫 Present, 실제 픽셀을 구분한다. DirectInput, XInput, DirectSound 및 경기 진입은 이후 별도 판정한다. 초기에는 4.17의 실험 옵션을 끈다.
4. **중단 기준** — 필수 DLL이나 라이선스 요건을 충족하지 못하면 해당 단계와 오류만 기록한다. 우회하거나 원본을 변경하지 않는다.

## 검증과 재현

Edge 159.0.4402.55에서 4.9의 자체 예제 4개를 다시 실행했다. 정상 종료와 누락 DLL·미구현 호출, 충돌, 응답이 있는 대기, 첫 화면 제출을 모두 예상대로 구분했다. 이 검사는 첫 화면의 픽셀을 판정하지 않는다. 기본 Python 테스트 50개와 CLI 도움말도 통과했다.

Python 3.12, pefile 2024.8.26, Bun과 신뢰하는 BottleShip 소스가 필요하다. 설치 폴더와 런타임 소스 경로를 각각 환경 변수로 지정한다. 결과 파일은 새 경로에만 생성하며 상대 파일명이 들어가므로 로컬에 보관한다.

~~~powershell
./scripts/verify.ps1
New-Item -ItemType Directory -Force build/phase418 | Out-Null
python tools/gap418.py "$env:GAME_ROOT" pes2013.exe "$env:BOTTLESHIP_ROOT" build/phase418/survey.json
python tools/compare_imports.py "$env:GAME_ROOT/pes2013.exe" "$env:BOTTLESHIP_ROOT"
# 누적 패치와 합성 WGB를 준비하고 5174 포트에 로컬 개발 서버를 시작한 뒤 실행
node probes/check_diag49.cjs ../lab
~~~

partial이 참이면 binaries의 unreadable을 확인한다. 메인 표가 판독되지 않으면 분석을 중단한다. localCandidates는 파일명과 내보내기 표만 비교한다. 같은 이름이 여러 개면 ambiguous로 남긴다. 메인은 전체 참조를, 나머지 그룹은 로컬 후보가 없는 참조만 런타임 색인과 비교한다.
