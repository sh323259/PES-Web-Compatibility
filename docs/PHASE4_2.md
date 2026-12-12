# Phase 4.2 · 3D 등대 장면으로 검증한 D3D9

2026-12-12 · Windows · Edge 159.0.4402.55 헤드리스 · WebGPU 어댑터 보고값 NVIDIA / Blackwell · BottleShip v0.8.0 + Phase 4.1 누적 패치 + vkd3d-wasm 0182fc9c

## 실험 설계

자체 제작한 x86 예제 [coast.c](../probes/coast.c)가 삼각형으로 섬, 등대, 나무, 바위를 만들고 16×16 텍스처 두 장을 생성한다. 외부 게임 데이터나 미리 렌더링한 그림을 사용하지 않는다. 기존 런타임에서 아래 기능을 함께 검증했다. 런타임 코드는 변경하지 않았다.

- HLSL에서 vs_3_0 및 ps_3_0을 실행 중 컴파일한다. 정점 입력은 위치·법선·색·UV다. CTAB에서 카메라 행렬과 조명 제어 벡터를 이름으로 찾아 설정하고 두 샘플러의 인덱스를 검사한다. 런타임 로그에서 정점 명령 16개, 픽셀 명령 34개와 샘플러 0·1을 확인했다.
- 640×480 렌더 타깃에서 원근 투영, 방향광과 주변광, 서로 다른 UV 배율의 두 텍스처, D24S8 깊이 버퍼, 반투명 지면 그림자를 함께 사용한다. 그림자는 직접 배치한 평면 도형이다. 섀도 맵 생성이나 동적 차폐는 검증하지 않았다.
- [검사기](../probes/check_coast.cjs)는 Edge에서 각 키를 누르기 전과 누른 뒤를 비교하고 해제 시 모든 픽셀이 기준 화면으로 돌아오는지 검사한다. 출력 캔버스의 CSS 표시 영역을 캡처한 크기는 713×534였다. 한 채널 이상이 2단계 넘게 바뀐 픽셀을 셌다. 화면 전체에 대한 Windows 원본 렌더러와의 대조는 수행하지 않았다.

| 키 | 비교 조건 | 변화 픽셀 |
|---|---|---:|
| C | 반대쪽 카메라 시점 | 97,839 |
| Z | 깊이 검사 해제 | 45,900 |
| L | 방향광·주변광 효과 생략 | 102,694 |
| G | 첫 번째 텍스처 기여 제거 | 88,932 |
| T | 두 번째 텍스처 기여 제거 | 42,636 |
| A | 그림자를 불투명하게 그리기 | 3,375 |
| S | 그림자 생략 | 3,373 |

Z를 누르면 나중에 그린 수면이 앞쪽 절벽을 가린다. 절벽과 수면의 색 채널 우세 관계가 반전되는지 검사했다. 그림자는 지면과 불투명 그림자 사이의 녹색 채널 차이가 60 이상인 3,047개 픽셀에서 RGB 세 채널을 비교했다. 그림자 48%와 지면 52%의 가중합에 대해 모든 표본이 채널별 오차 3 이내였다.

## 제출 속도 측정

M을 누르면 카메라가 좌우로 왕복한다. 고정 시점과 이동 시점에서 각각 1초를 기다린 뒤 약 1초 간격으로 카운터를 6번 읽었다. 측정 구간에는 스크린샷을 찍지 않았다. 초당 제출 횟수는 고정 179.5회, 이동 180.1회였다. 이 값은 게스트 측에서 Present를 처리한 빈도다. 디스플레이에 실제 표시된 FPS나 게임 성능을 추정하는 데 쓸 수 없다.

이 환경에서는 render_stats의 frames가 계속 0이었다. [D3D9 카운터 증가 지점](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/backends/webgpu/d3d9/d3d9-device.ts#L9269)과 대조해 presents의 차이를 performance.now()로 잰 경과 시간으로 나눴다. raw 카운터는 build/coast.json에 남긴다. 실제 Android 기기, 상용 게임, 장시간 부하 및 대규모 메시 성능은 미검증이다.

## 재현

[Phase 4 설치 절차](PHASE4.md)대로 새 BottleShip v0.8.0에 이 저장소의 누적 패치와 별도 WASM 컴파일러를 설치한다. 기존 Phase 4.1 환경이면 다시 적용할 필요가 없다. ../lab에 playwright-core와 pngjs가 필요하다. 로컬 개발 서버를 127.0.0.1 포트 5174에서 실행한 뒤 이 프로젝트 루트에서 아래 명령을 사용한다.

```powershell
$inc = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -Os -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/coast.exe probes/coast.c -ld3d9 -luser32 -lkernel32 -ld3dx9_43
node probes/check_coast.cjs ../lab
```

## 4.3을 위한 저장 실험 메모

첨부 자료 08에서 제안한 컨테이너 방식과 폴더 직접 읽기를 합성 파일로 비교한다. [v0.8.0 VFS](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/runtime/filesystem/vfs.ts#L336-L339)의 512 KiB 선읽기 단위와 256 KiB 잔여 임계값을 확인했다. 먼저 작은 데이터로 무작위 읽기·경계 횡단·덮어쓰기·재진입 후 바이트 일치를 검사한다. 이후 인덱싱 시간, 실제 읽힌 바이트 수, 중복 요청, 메모리와 추가 저장 공간을 비교한다. 브라우저의 실제 할당량과 남은 디스크 용량을 측정하기 전에는 41 GiB의 저장 가능 여부를 확정하지 않는다.
