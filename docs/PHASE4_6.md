# Phase 4.6 · x86 CPU 에뮬레이션과 JIT

2026-12-13 · Windows Edge 159.0.4402.55 헤드리스 · BottleShip v0.8.0 + 로컬 패치 · 게스트 RAM 1024 MiB · Zig 0.14.1

## 결정

정수 연산이 많은 자체 예제에서 flagLocals를 선택할 수 있게 했다. 이 옵션은 v86이 산술 명령의 플래그 계산에 필요한 중간 상태를 WASM 지역 변수에 유지하도록 요청한다. 개발 서버의 VITE_BS_CPU46_FLAGS=1에서만 활성화하며 호스트 JIT 모드가 on이고 JIT 비활성화 슬롯이 0일 때만 적용한다. 정식 빌드, 기본 개발 설정, notail과 JIT 비활성화 정책은 유지한다. v86 바이너리나 컴파일 임계값은 바꾸지 않았다.

## 결과

단위는 워커에서 측정한 경과 시간(ms)이다. 1회는 각 작업의 반복 루프 전체를 가리킨다.

| 작업 | 첫 실행 기본 | 첫 실행 flags | 예열 기본 | 예열 flags | 예열 x87 | 예열 둘 다 | 예열 JIT 꺼짐 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 정수 시프트·XOR 60만 회 | 26.075 | 25.130 | 2.305 | 1.215 | 2.360 | 1.245 | 68.870 |
| 정수 조건 선택 40만 회 | 15.340 | 15.490 | 2.095 | 1.550 | 2.180 | 1.555 | 46.130 |
| 64 KiB 배열 초기화와 간접 접근 30만 회 | 15.330 | 16.950 | 1.635 | 1.530 | 1.600 | 1.535 | 37.450 |
| 부동소수점 누적 10만 회 | 16.010 | 16.125 | 0.900 | 0.905 | 0.920 | 0.910 | 13.505 |

flags에서 예열 후 경과 시간은 순서대로 47.3%, 26.0%, 6.4% 감소하고 부동소수점은 0.6% 늘었다. 첫 실행 배열 접근은 10.6% 늘었다. 실행 간 변동이 있고 표본 수가 적다. 작은 차이의 재현성, 게임 FPS와 모바일 성능은 확인하지 않았다. x87Locals를 함께 적용할 이점도 이 시험에서는 뚜렷하지 않았다.

## 측정 및 검증

[자체 제작 PE](../probes/cpu46.c)는 입력 파일을 사용하지 않는다. i686으로 빌드한 실행 파일의 디스어셈블리에서 조건 선택은 cmovs, 부동소수점은 x87 명령을 확인했다. [Edge 검사기](../probes/check_jit.cjs)는 각 작업의 결과를 독립적인 JavaScript 정수·배열·부동소수점 계산으로 검산한다. 각 작업에 한 종류의 고정 입력만 사용했으므로 전체 x86 명령의 동등성 검사는 아니다.

- 각 설정마다 새 페이지와 Worker를 사용했다. 페이지별 게스트 시작 전에만 dbgCall로 설정하고 jitConfig의 읽기값을 실행 전후 대조했다. 기본·flags·x87·둘 다·off의 시작 순서를 한 칸씩 바꿔 다섯 바퀴를 돌렸다. 한 브라우저에서 수행해 브라우저 내부 캐시가 남을 수 있다.
- 페이지에서 작업별 10번씩 계산하며 작업 순서를 순환했다. [집계기](../probes/summarize_jit.py)는 첫 번째 표본과 4~10번째 표본의 중앙값을 나누고 각 값의 페이지 5개 중앙값을 산출한다. 첫 실행에는 컴파일 외의 초기 비용도 들어간다.
- 게스트 QueryPerformanceCounter와 일반 Logger는 가상 시간의 영향을 받는다. 개발 모드에서 CPU46 표식에만 워커 performance.now()를 마이크로초로 기록했다. JSON host는 이 경과 시간, samples는 게스트 타이머다. 로그 처리, 타이머 호출, 스케줄링이 포함되며 순수 CPU 시간과 다르다. 로그 버퍼는 해당 시험 탭에서만 5000개로 늘렸다.
- 25회 실행에서 1000개 계산 결과가 일치했다. footprint의 compiledModules 증가량은 JIT 사용 시 매회 7개, 비활성화 시 0개였다. 프로그램 전체의 수치이며 특정 루프별 컴파일 횟수는 측정하지 않았다.
- 별도 개발 서버에서 시작 시점부터 --flags를 적용했다. 실제 설정을 확인하고 등대 EXE의 기준 PNG 해시 일치, 41 GiB 합성 저장 예제 3회 30개 검사와 이전 저장값 복구 2회를 확인했다. Python 19개, BottleShip 타입 검사 및 관련 Bun 테스트 43개를 통과했다.

## 재현

[Phase 4.5](PHASE4_5.md)의 예제와 build/io45/1024, build/coast-base.png, ../lab 의존성을 준비한다. 새 v0.8.0에는 이 버전의 runtime/apply_graphics.py를 한 번 적용하고 별도 WASM 컴파일러를 준비한다. 이미 4.5가 적용된 경우에는 4.5→4.6 증분 패치만 적용한다. 아래 명령은 프로젝트 루트에서 사용한다. 로컬 포트 5174가 비어 있어야 한다.

~~~powershell
$inc = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -march=i686 -O2 -fno-unroll-loops -fno-vectorize -fno-slp-vectorize -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/cpu46.exe probes/cpu46.c -lkernel32
python probes/run_memory.py --ram 1024 --benchmark
python probes/summarize_jit.py
python probes/run_memory.py --ram 1024 --flags --cycles 3
python -m unittest discover -s tests -v
~~~

결과는 build/jit46.json, build/Phase4.6-data.json과 build/flags-ram-1024.json이다. 정수 옵션으로 개발 서버만 실행하려면 python probes/run_memory.py --ram 1024 --flags --serve 를 사용한다. Ctrl+C로 종료한 뒤 --flags를 생략해 다시 시작하면 기존 설정으로 돌아간다.
