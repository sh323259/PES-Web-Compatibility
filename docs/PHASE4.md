# Phase 4 · 모바일 입력과 셰이더 1차 검증

2026-12-12 · Windows PC · Edge 159.0.4402.55 · BottleShip v0.8.0 · 자체 제작 Win32 x86 예제

**판정** 17개 화면 상태에서 각각 8개 지점의 RGB 값이 일치했다. PC 브라우저에서 터치 이벤트와 기기 화면 크기를 모의했다. 실제 Android GPU, 물리 컨트롤러, 장시간 부하, PES 2013은 미검증이다.

## 구현

- D3DXCompileShader는 기존 DLL 경로를 우선한다. DLL이 없으면 로컬에 설치된 선택형 vkd3d-wasm을 사용한다. 둘 다 없을 때는 [3.5단계의 단순 식 처리기](GRAPHICS.md)를 유지한다.
- [컴파일러 릴리스](https://github.com/unknown-gd/vkd3d-wasm/releases/tag/0182fc9c)의 [vkw_job 프로토콜](https://github.com/unknown-gd/vkd3d-wasm/blob/d5efff77347331692a7e62a5a3a80b8b84425b56/test/job.mjs)을 사용한다. Vite가 로컬 WASM을 인라인으로 포함한다. 컴파일러에는 파일 및 환경 변수 접근을 제공하지 않는다. 소스 ZIP과 패치에는 외부 WASM이 들어 있지 않다. 로컬에서 빌드한 번들을 배포하기 전에는 해당 버전의 LICENSE와 NOTICE 및 소스 제공 조건을 확인한다.
- 보조 경로는 1 MiB 이하의 vs_3_0 및 ps_3_0, 플래그 0, 매크로와 include 콜백이 없는 요청을 처리한다. 생성된 바이트코드를 기존 BottleShip 상수 테이블(CTAB) 처리기로 넘긴다. 컴파일러는 워커에서 동기 실행된다. 신뢰할 수 있는 실험용 소스만 사용한다.
- 예제는 잘못된 변수의 컴파일 실패와 오류 버퍼를 확인한 뒤 두 셰이더를 컴파일한다. 이름으로 scale, tiles, tint를 조회하고 SetMatrix로 사각형을 화면 가로·세로의 75%로 줄인다. 직접 생성한 2×2 ARGB 텍스처를 tex2D로 샘플링하며 가장 가까운 픽셀을 선택한다. SetVector로 입력에 따라 색을 바꾼다.

## 검사 결과

| 환경 | 확인한 상태 | 결과 |
|---|---|---|
| PC 960×720 | 기본, Space 누름, 해제 | 3/3 |
| 가상 게임패드 900×540 | 기본, A, A+B 동시 터치, 해제 | 4/4 |
| 터치 900×540 | 기본, 누름, 해제, 다시 누름, 취소 | 5/5 |
| 같은 페이지를 540×900으로 변경 | 기본, 누름, 해제, 다시 누름, 취소 | 5/5 |

터치 검사는 Edge의 모바일 모의 모드와 화면 배율 2를 사용했다. 개발 화면에서 BottleShip 기본 D-pad 또는 Gamepad 프리셋을 선택하고 브라우저 터치 이벤트를 전송했다. 프로그램은 GetAsyncKeyState 및 XInputGetState를 읽는다. 기본 RGB는 좌상단부터 2080E0, 20D080, F06040, E0C040이다. Space 또는 A를 누르면 RGB가 절반이 되고 B를 함께 누르면 빨강 채널도 0이 된다. 네 방향 바깥쪽은 101820으로 유지된다.

가상 게임패드 해제 직후 performance.measureUserAgentSpecificMemory()가 보고한 페이지 메모리 추정치는 435,395,006바이트(415.2 MiB, 1회)였다. 최대 사용량이나 GPU 메모리 측정치는 아니다. 기존 단색 삼각형, 텍스처 10개, 입력·저장·오디오·DLL 예제와 Python 단위 테스트 7개, 런타임 형식 검사를 통과했다.

## 재현 절차

[기본 환경](BOTTLESHIP.md)을 구성하고 새 v0.8.0 복제본에 적용한다. 3.5 패치를 이미 적용한 복제본에는 중복 적용하지 않는다. 컴파일러 설치 도구가 SHA-256을 확인하며 기존 파일을 덮어쓰지 않는다. 서버 시작 전에 설치한다.

```powershell
python runtime/apply_graphics.py ../bottleship-v080
New-Item -ItemType Directory -Force build | Out-Null
curl.exe -fL https://github.com/unknown-gd/vkd3d-wasm/releases/download/0182fc9c/vkd3d-shader.wasm -o build/vkd3d-shader.wasm
python runtime/install_compiler.py ../bottleship-v080 build/vkd3d-shader.wasm
$inc = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -DDRAW_SM3 -DSAMPLE_TEXTURE -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/sample.exe probes/color_input.c -ld3d9 -luser32 -lkernel32 -ld3dx9_43
```

기본 환경 문서대로 127.0.0.1 포트 5174에서 개발 서버를 실행한다. 별도 PowerShell에서 프로젝트 루트를 기준으로 실행한다. ../lab에는 playwright-core와 pngjs가 필요하다.

```powershell
node probes/check_sample.cjs ../lab --memory
```

메모리 측정을 생략하려면 --memory를 뺀다. 결과 화면은 build/sample-*.png로 저장한다.

## 남은 검증

Android 실기기에서 WebGPU 가용성, 화면 전환 뒤 입력 해제, 반복 실행 중 메모리 추세와 프레임 시간을 확인한다. DXT 압축, 리사이즈 필터와 복잡한 셰이더의 호환성은 별도 과제다.
