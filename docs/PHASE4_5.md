# Phase 4.5 · 게스트 RAM 설정과 반복 실행 안정성

2026-12-13 · Windows, Edge 159.0.4402.55 헤드리스, BottleShip v0.8.0 + Phase 4.4 누적 패치. 실험 대상은 자체 제작 등대 장면과 99,620항목의 약 41 GiB 희소 ZIP64 저장 예제다. 게임 설치본은 열지 않았다.

## 결론

합성 예제를 반복 개발할 때는 1024 MiB 프로필을 선택할 수 있다. 기본 1536 MiB는 유지했다. 768 MiB는 하한 시험용이다. v0.8.0에서는 표면 메모리 시작점이 704 MiB이고 상위 힙 시작점은 1024 MiB다. 낮은 설정에서 추가 할당이 많은 프로그램까지 동작한다는 보장은 없다.

| 게스트 RAM | 저장 실행 횟수 | WASM 선형 메모리 | 실행 중 커밋 | 탭 종료 후 커밋 | 절감량 |
|---:|---:|---:|---:|---:|---:|
| 1536 | 3 | 1610.6 | 2509.3 | 34.9 | 0.0 |
| 1024 | 10 | 1098.6 | 1994.4 | 34.9 | 514.8 |
| 768 | 3 | 842.6 | 1737.0 | 34.9 | 772.3 |

메모리 단위는 MiB다. 프로필별 저장 시험의 처음 세 번을 비교했다. 저장 검사 160건과 이전 값 복구 13회(160건에 포함)를 확인했다. 등대 3회 모두 기준 화면과 일치했다.


## 설정 경로 검증

기본 개발 서버에서 ?game=dev 진입 뒤 window.loadApp으로 1024 MiB 매니페스트를 열자 footprint().wasm.guestRamMB는 1536이었다. 이 순서에서는 v86이 시작된 다음에 번들이 도착할 수 있다. [초기화 코드](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/emulator.worker.ts#L2468-L2504)는 pendingBundle이 있는 경우에 매니페스트를 읽는다. [설정 검증](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/core/emulator-config-manager.ts#L823-L848)은 이 경로의 하한을 768 MiB로 정한다.

[실행기](../probes/run_memory.py)는 프로필마다 별도의 로컬 개발 서버를 띄운다. VITE_BS_RAM_MB와 저장 예제 매니페스트의 바이트 수를 맞추고 모든 시험에서 런타임이 보고한 값과 대조한다. 환경 설정은 해당 자식 프로세스에만 적용하고 종료 시 실행기가 띄운 서버만 정리한다. 정식 빌드의 기본값과 외부 런타임 소스는 그대로다.

## 화면 비교 조건

초기 등대 WGB 실험의 캡처는 660×495였고 기존 EXE 기준 캡처는 713×534였다. WGB에서 두 캡처 방식의 해시가 서로 같았지만 크기가 다른 EXE와 픽셀 동등성은 판정하지 않았다. 최종 등대 비교에는 동일 EXE와 캡처 영역을 사용했다.

## 시험 방법

- 각 프로필에서 새 Edge를 열고 빈 탭 하나를 유지했다. 등대 EXE를 먼저 실행하고 [4.4](PHASE4_4.md) 기준 PNG의 SHA-256과 대조했다. 이후 동일 컨텍스트에서 매회 새 탭으로 저장 예제를 열고 닫았다. JSON은 비교 편의를 위해 등대 표본을 마지막에 배치한다.
- 저장 예제에서 첫 실행은 10개 성공, 이후에는 8번째 표시가 이전 저장값을 인식하고 나머지 9개가 성공해야 한다. Range 없는 전체 GET을 차단하고 206 응답, 아카이브 끝 위치, 읽기량, Present 증가 여부를 검사했다.
- 결과 화면 확인 약 2초 뒤와 시험 탭 종료 약 1.2초 뒤에 전용 브라우저의 전체 렌더러 PrivateMemorySize64 합계를 기록했다. 첫 세 번의 중앙값으로 비교하고 1024 MiB의 나머지 실행도 무결성 검사에 포함했다.
- footprint의 MB 필드는 1024² 바이트 단위다. 게스트 RAM은 WASM 선형 메모리 안에 있다. 프로세스 전용 커밋, 게스트 변경 페이지 추정치, GPU 자원 추정값은 서로 더하지 않는다. 페이지 메모리 추정치와 직접 비교하지 않는다.
- 탭 종료는 Worker와 렌더러의 수명도 끝낼 수 있다. 같은 Worker에서 반복 로딩했을 때의 회수, 강제 종료 후 영속성, 장기 누수, 물리 메모리 최대치, Android 실기기는 별도 검증 대상이다.

## 재현

[Phase 4](PHASE4.md)와 [4.4](PHASE4_4.md) 환경이 필요하다. [4.2](PHASE4_2.md) 절차로 coast.exe와 build/coast-base.png를 만들고 [4.3](PHASE4_3.md) 절차로 build/storage.exe를 빌드한다. 기존 서버를 종료하고 프로젝트 루트에서 실행한다. 희소 파일을 지원하는 NTFS에서 시험했다. 생성기는 기존 파일을 덮어쓰지 않는다. 이미 같은 시험본이 있으면 첫 명령을 생략한다.

~~~powershell
python probes/make_memory.py
python probes/run_memory.py --ram 768 1536 --cycles 3
python probes/run_memory.py --ram 1024 --cycles 10
python probes/summarize_memory.py
python -m unittest discover -s tests -v
~~~

결과는 build/ram-*.json과 build/Phase4.5-data.json에 생성된다. 합성 시험용 개발 서버만 유지하려면 아래 명령을 사용한다. Ctrl+C로 종료한다.

~~~powershell
python probes/run_memory.py --ram 1024 --serve
~~~
