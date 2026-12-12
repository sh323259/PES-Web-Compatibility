# Phase 4.1 · DXT 압축 텍스처와 필터링

2026-12-12 · BottleShip v0.8.0 · Windows PC · Edge 159.0.4402.55

**결과** 독립 제작한 x86 프로그램으로 새 검사 10개 그룹을 통과했다. 별도 렌더링 예제에서 POINT → LINEAR → POINT 3개 상태에 걸쳐 화면의 24개 RGB 값을 대조했다. 실제 PES 2013과 Android 기기에서의 동작은 확인하지 않았다.

## 바뀐 동작

- D3DXLoadSurfaceFromMemory에 [BottleShip의 기존 DXT 디코더](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/backends/webgpu/shared/dxt.ts)를 연결했다. DXT1·3·5의 행 간격은 4×4 블록 한 줄의 바이트 수로 처리한다. 원본의 일부만 잘라 읽을 수 있으며, 풀어 쓴 RGBA 임시 버퍼는 네 줄 크기다. 압축 포맷이 같은 경우에는 크기와 블록 경계 조건이 맞으면 원본 블록을 복사한다.
- 일반 출력 포맷은 ARGB8888, XRGB8888, RGB565다. 색상 키는 압축을 푼 뒤 보간 전에 ARGB 전체 값을 비교해 일치하는 픽셀의 알파를 지운다. 첨부 조사에서 언급된 32비트 환경의 키 무시 동작은 독립 검증하지 못해 적용하지 않았다.
- NONE은 크기를 유지하고 남는 영역에 투명 검정을 채운다. POINT는 가장 가까운 값, LINEAR는 인접 네 값, BOX는 절반 축소 시 2×2 평균을 사용한다. TRIANGLE은 축소 비율에 맞춰 폭을 넓힌 삼각 가중치로 근사한다. 기본 경계는 반복이며 MIRROR_U/V로 반사를 선택한다. RGB565 출력에는 4×4 순서 디더링을 적용할 수 있다.
- 명시적인 D3DXFilterTexture 호출은 비압축 2D 텍스처의 시작 레벨과 필터를 반영한다. D3DX_DEFAULT 시작 레벨은 0이다. 기본 필터는 BOX이며 가로 또는 세로가 2의 거듭제곱이 아니면 DITHER도 켠다. 홀수 크기에서 BOX는 완전한 2×2 묶음만 평균한다. 기존 이미지 로더 내부의 밉 생성 경로는 유지했다.
- [Microsoft D3DX_FILTER](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dx-filter) 및 [D3DXLoadSurfaceFromMemory](https://learn.microsoft.com/en-us/windows/win32/direct3d9/d3dxloadsurfacefrommemory)의 필터와 행 간격 규칙을 참고했다. Windows 원본 D3DX와 픽셀 단위로 대조한 결과는 아니다.

## 검증 항목

| 열 | x86 예제의 통과 조건 |
|---|---|
| 1 | DXT1의 RGB565 두 끝점, 보간색 2개와 투명 인덱스 |
| 2 | DXT3의 4비트 알파 0·4·8·15 |
| 3 | DXT5의 알파 끝점과 보간값 180·30 |
| 4 | DXT5의 네 블록에 걸친 부분 영역, 52바이트 행 간격, 16픽셀과 색상 키 |
| 5 | NONE의 여백과 POINT의 2×2 → 4×4 확대 |
| 6 | LINEAR의 반복·반사 경계와 기본 필터의 모서리 |
| 7 | BOX·TRIANGLE 축소와 RGB565 디더링 |
| 8 | 짧은 행 간격, 잘못된 BOX 배율, 필터 0, sRGB 거부 및 기존 픽셀 유지 |
| 9 | 4×4 → 2×2 → 1×1 밉 생성, 레벨 1부터 POINT로 재생성, 범위·필터 오류 |
| 10 | DXT1 원본 블록을 같은 형식으로 복사한 뒤 8바이트와 행 간격 대조 |

별도 화면 예제는 네 DXT1 블록 가운데 2×2를 잘라 두 방식으로 8×8로 확대했다. GPU 샘플러를 POINT로 고정해 업로드 과정의 차이를 드러냈다. Space를 누르면 LINEAR와 반사 경계를 적용한 결과가 표시된다. 키를 놓으면 원래 색으로 돌아간다.

| 상태 | 좌상 | 우상 | 좌하 | 우하 | 외부 4점 |
|---|---|---|---|---|---|
| POINT | 2182FF | 00FF84 | FF4142 | FFD300 | 101820 |
| LINEAR | 398AD9 | 23EA82 | E35B50 | E0C71A | 101820 |
| 복원 | 2182FF | 00FF84 | FF4142 | FFD300 | 101820 |

기존 텍스처 10개 검사, 17개 입력 상태, 셰이더 삼각형, 서비스 예제, TypeScript 검사와 Python 단위 테스트 7개도 통과했다.

## 재현

[Phase 4 환경](PHASE4.md)에 따라 새 BottleShip v0.8.0 복제본에 현재 버전의 runtime/apply_graphics.py를 한 번 적용한다. 이 패치는 누적본이다. 예전 패치와 중복 적용하지 않는다. 화면 예제는 별도로 설치하는 vkd3d-wasm을 사용한다. Zig 0.14.1, Bun 1.4.5, Node 24와 Edge를 준비하고 개발 서버를 127.0.0.1 포트 5174에서 실행한다.

```powershell
./probes/build_services.ps1 -Filters
node probes/check_services.cjs ../lab --filters
$inc = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -DDRAW_SM3 -DSAMPLE_TEXTURE -DSAMPLE_FILTERS -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/sampling.exe probes/color_input.c -ld3d9 -luser32 -lkernel32 -ld3dx9_43
node probes/check_sample.cjs ../lab --filters
```

## 제한

DXT2·4, DXT 재압축, 압축 대상의 비정렬 수정, sRGB, 오차 확산 디더링, 압축·큐브·볼륨 밉 생성은 지원하지 않는다. 볼륨 전송은 기존 동일 크기 비압축 복사 범위다. 표면 전송은 한 축 16,384텍셀까지로 제한했다. 모든 배율과 포맷 조합의 정확도 및 대용량 자산 처리 성능은 추가 검증이 필요하다.
