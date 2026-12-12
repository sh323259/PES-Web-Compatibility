# Phase 4.4 · CPU와 메모리 최적화

2026-12-12 · Windows, Edge 159.0.4402.55 헤드리스, BottleShip v0.8.0과 로컬 패치. [Phase 4.3](PHASE4_3.md)의 합성 ZIP64와 [Phase 4.2](PHASE4_2.md)의 자체 등대 장면을 사용했다. 실제 게임과 Android 기기의 실행 성능은 미검증이다.

## 파일 인덱스

약 41 GiB, 99,620항목에서 ZIP을 열고 ROM 파일 99,618개를 가상 파일 시스템에 등록했다. 브라우저의 파일 입력과 BlobSource를 사용했다. 측정 구간은 ZipArchive.init부터 mountRom 반환까지다.

| 구간 | 4.3 | 4.4 |
|---|---:|---:|
| ZIP 분석 | 76.20 ms | 77.68 ms |
| ROM 색인 생성 | 24.64 ms | 21.68 ms |
| 가상 파일 시스템 등록 | 93.33 ms | 29.44 ms |
| 전체 경과 시간 | 197.78 ms | 119.42 ms |
| 측정 스레드 CPU 시간 | 190.75 ms | 111.12 ms |
| GC 후 인덱스 보유량 | 22.03 MiB | 21.04 MiB |

전체 준비 시간이 39.6% 줄었다. 효과는 이미 등록한 부모 경로를 재사용한 단계에 집중됐다. 파일 이름과 디렉터리 여부를 위한 보조 배열은 필요한 경우에만 할당한다. ZIP 목록을 한 번만 가져오고 로그용 예시는 30개에서 끊는다. 인접한 DOS 시각 변환 결과와 파일명 버퍼도 재사용하지만 ZIP 분석 단독 시간은 이번 측정에서 소폭 늘었다. ./rom/으로 시작하는 경로의 원래 대소문자가 사라지던 문제도 수정했다.

## 32비트 텍스처 전송

[필터 모듈](../runtime/surface-filter.ts)은 색상 키가 없는 ARGB·XRGB 변환에 행 복사, 반복 행 재사용, 채널 두 개씩의 정수 평균, 가로 보간 계수 사전 계산을 적용한다. 색상 키, RGB565, DXT 및 TRIANGLE은 기존 일반 경로를 유지한다. 아래 수치는 패딩이 있는 ARGB에서 ARGB로 한 번 전송한 시간이다.

| 모드 | 한 변의 길이 | 4.3 | 4.4 |
|---|---:|---:|---:|
| BOX | 2048 → 1024 | 36.23 ms | 4.36 ms |
| POINT | 512 → 1536 | 21.14 ms | 1.59 ms |
| LINEAR | 512 → 1024 | 30.05 ms | 25.18 ms |
| NONE (복사와 빈 영역 채움) | 768 → 1024 | 14.44 ms | 0.20 ms |
| TRIANGLE | 512 → 256 | 7.39 ms | 7.55 ms |

TRIANGLE은 약 2.2% 느리게 관측됐다. 이 차이가 반복되는지는 확인하지 않았다. [측정 스크립트](../probes/check_kernels.cjs)는 실제 모듈을 빈 페이지에 불러와 각 항목을 3회 예열하고 9개 표본의 중앙값을 낸다. 각 표본에서 인덱스는 1회, 필터는 3회 실행 후 시간을 횟수로 나눈다. 열별 중앙값의 합은 전체 중앙값과 다를 수 있다. 스레드 CPU는 CDP threadTicks 기준 TaskDuration 차이다. GC 전후 메모리는 usedSize와 backingStorageSize 합계에서 실행 직전 GC 후 값을 뺀다. uncollected는 회수 전 표본이며 누적 할당량과 다르다. retained는 ZIP과 VFS를 보유한 채 강제 GC 후 잰 값이다.

## 전체 브라우저 시험

등대 예제에서 고정 정점을 한 번만 올리고 두 번의 그리기에 같은 버퍼를 쓴다. 이 개선은 자체 예제에만 적용했다. x86 에뮬레이터 코어는 변경하지 않았다.

| 시험과 지표 | 4.3 | 4.4 |
|---|---:|---:|
| 카메라 이동 60초 · 렌더러 CPU / Present | 1.631 ms | 1.460 ms |
| 같은 구간 · 초당 Present | 179.59 | 178.70 |
| 같은 구간 · 전용 메모리 표본 최댓값 | 2423.7 MiB | 2359.7 MiB |
| 대형 저장 예제 · 5회 이상 Present까지 | 2.721초 | 2.715초 |
| 결과 화면 10초 · 렌더러 CPU / Present | 4.179 ms | 4.189 ms |
| 같은 구간 · 전용 메모리 표본 최댓값 | 2512.6 MiB | 2527.3 MiB |

[부하 측정](../probes/check_load.cjs)은 시험별 전용 브라우저를 띄우고 3초 예열 후 약 5초 간격으로 기록한다. 각 조건당 1회다. CDP의 renderer 프로세스 CPU 시간 합계 증가분을 게스트의 Present 증가량으로 나눴다. GPU 시간이나 디스플레이 FPS는 측정하지 않았다. Windows PrivateMemorySize64는 워커와 네이티브 할당까지 포함한 렌더러 전용 커밋이다. 순간 최대치, 물리 RAM 점유량, 4.3의 페이지 메모리 추정치와 구분한다.

카메라 이동에서 제출당 CPU 시간이 10.5% 줄었고 처리 빈도는 비슷했다. 저장 예제 전체의 시작 시간과 CPU는 개선을 확인하기 어렵다. 10초 표본 최대 메모리는 14.8 MiB 늘었다. 별도 120초 관찰에서는 2488.4 → 2554.6 MiB였고 최저 2410.0, 최고 2563.9 MiB였다. 저장 검사 후 결과를 계속 그리는 조건이다. 반복 파일 읽기 부하와 구분한다.

새 브라우저에서 180초로 늘려 반복하니 2492.4 → 2565.4 MiB였다. 두 실행 모두 30초 무렵 2410 MiB까지 내려갔다가 다시 증가했다. 180초 시험의 마지막 60초는 2557.4~2568.1 MiB 범위였다. 이 구간에서는 지속적인 증가가 관측되지 않았지만, 이전 버전과의 장시간 비교나 메모리 누수 판정에는 추가 실험이 필요하다. 다음 실험은 반복 로딩·종료 뒤 회수량, 워커와 GPU 메모리의 분리 측정이다.

## 정확성 검증

- 인덱스 메타데이터·디렉터리 목록과 필터 출력 5종의 SHA-256이 전후 모두 일치했다. 혼합 대소문자와 한글 경로, 패딩·홀수 크기·미러링 등 300개 필터 비교와 쓰기 실패 반환을 검사했다.
- 기준 등대 PNG의 SHA-256은 양쪽 모두 E5EDDA2A4B56C530D15F027D17729AC28FBB1B50331C744729B6D2C24AA08683이었다. 상태 7개, 그림자 혼합 3,047픽셀, 텍스처·필터 각 10개, 필터 전환과 복귀를 확인했다.
- 대형 저장 최초·재진입 각 10개와 일반 폴더 비교를 통과했다. 각 실행의 HTTP 범위 총합은 15,848,675바이트였고 동일 실행 내 중복은 없었다.
- Python 단위 테스트 10개, CLI 도움말, BottleShip 타입 검사와 파일 시스템·ZIP 테스트 29개를 통과했다.

## 재현

[Phase 4](PHASE4.md)의 새 BottleShip v0.8.0 설치 절차를 따른다. 이 버전의 runtime/apply_graphics.py는 저장 관련 변경까지 포함한다. 외부 WASM 컴파일러는 별도 설치한다. 이미 4.3이 적용된 개발 환경에는 증분 패치만 한 번 적용한다. 누적 패치와 설치 스크립트를 중복 적용하지 않는다.

[4.3](PHASE4_3.md)의 합성 파일을 준비하고 BS_WGB_ROOTS를 해당 시험 폴더로 한정해 서버를 시작한다. [4.2](PHASE4_2.md)의 명령으로 등대 예제를 빌드한다. 두 스크립트는 모두 이 버전을 사용한다. 전후 대조가 필요하면 먼저 프로젝트 커밋 9686654의 런타임과 등대 빌드 옵션 -DSTREAM_GEOMETRY를 사용해 아래 첫 세 명령을 실행한다. 이후 서버를 중지하고 4.4 런타임과 기본 등대 빌드로 교체한 뒤 재시작한다. 4.4만 사용할 때는 첫 세 명령을 건너뛰고 verify 다음의 baseline 인자를 생략한다.

~~~powershell
node probes/check_kernels.cjs ../lab baseline
node probes/check_load.cjs ../lab before coast 60
node probes/check_load.cjs ../lab before storage 10

node probes/check_kernels.cjs ../lab verify baseline
node probes/check_load.cjs ../lab after coast 60
node probes/check_load.cjs ../lab after storage 10
node probes/check_load.cjs ../lab sustained storage 120
node probes/check_load.cjs ../lab repeat storage 180
node probes/check_coast.cjs ../lab
node probes/check_storage.cjs ../lab --large
node probes/check_paths.cjs ../lab
~~~

결과는 build/kernels-*.json과 build/perf-*.json으로 남는다. 시간 제한은 10~1800초이며 5초 단위로 표본을 기록한다. 측정 중에는 다른 부하 시험을 동시에 실행하지 않는다.
