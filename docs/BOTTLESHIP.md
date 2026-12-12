# BottleShip에서 Direct3D 9와 키 입력 확인

2026-12-12 · Windows · Edge 159.0.4402.55 헤드리스 모드

직접 작성한 x86 Windows 프로그램으로 삼각형을 그렸다. 스페이스바를 누르는 동안 삼각형 색이 바뀌고 키를 떼면 원래 색으로 돌아왔다. 렌더링과 입력에 게임 파일은 사용하지 않았다.

| 단계 | 화면 중앙 RGB | 왼쪽 배경 RGB |
| --- | --- | --- |
| 시작 | `#2060E0` | `#101820` |
| Space 누름 | `#FF8020` | `#101820` |
| Space 해제 | `#2060E0` | `#101820` |

960×720 화면에서 (480, 360)과 (240, 360)을 읽었다. 각 상태는 최장 12초 이내에 두 값이 모두 일치하면 통과한다. 시간 제한은 성능 측정치가 아니다.

## 확인한 범위

- [BottleShip v0.8.0](https://github.com/jenissimo/bottleship/releases/tag/v0.8.0) 커밋 `9da2590a0b38e8341c1d6e77ebc8227a4bee4eee`. [본체 라이선스](https://github.com/jenissimo/bottleship/blob/v0.8.0/LICENSE)는 Apache-2.0이며 [외부 구성 요소 고지](https://github.com/jenissimo/bottleship/blob/v0.8.0/THIRD-PARTY-NOTICES.md)가 별도로 있다. 외부 런타임은 이 저장소에 포함하지 않는다.
- [개발 환경](https://github.com/jenissimo/bottleship/blob/v0.8.0/docs/development.md)은 Bun, v86 하위 모듈, WebGPU와 SharedArrayBuffer가 필요하다. 실제 브라우저에서 crossOriginIsolated 및 WebGPU 어댑터 반환을 확인했다. GPU의 하드웨어 가속 여부는 측정하지 않았다.
- [가져오기](https://github.com/jenissimo/bottleship/blob/v0.8.0/docs/bundles.md)에는 폴더와 WGB 등의 경로가 있다. 이번 실험에서는 개발 화면의 loadApp으로 단일 PE만 읽었다.
- 기초 실험에서 Clear와 Present를 확인했다. 셰이더 실험에서는 VS 3.0이 위치를 전달하고 PS 3.0이 상수 색을 출력한다. 프로그램은 DrawPrimitiveUP으로 삼각형 하나를 그린다. 초기 시도는 배경만 표시됐다. 뷰포트를 지정하고 깊이 검사와 뒷면 제거를 끈 조합에서 성공했다. 원인은 개별적으로 분리하지 않았다.
- 입력은 Playwright가 생성한 키 이벤트와 Win32 GetAsyncKeyState를 사용했다. D3DX9, 복잡한 셰이더, DirectInput, XInput, DirectSound, 외부 DLL 로딩, 저장 및 모바일 구동은 이 실험으로 판정할 수 없다.

## 재현 절차

프로젝트 루트에서 PowerShell로 실행한다. Zig 0.14.1, Bun 1.4.5, Node.js 24.22.1, Edge를 사용했다. 아래 명령은 도구를 PATH에서 찾고 Zig 실행 파일 옆에 lib 폴더가 있는 배포판을 가정한다. 실험에서는 Zig와 Bun을 별도 작업 폴더에 설치해 경로를 지정했다.

```powershell
git clone --branch v0.8.0 --depth 1 --recurse-submodules --shallow-submodules https://github.com/jenissimo/bottleship.git ../bottleship-v080
npm.cmd install --prefix ../lab --ignore-scripts playwright-core@1.66.0 pngjs@7.0.0
$zigInclude = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -DDRAW_SM3 -Os -nostdlib -isystem $zigInclude '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/shader_input.exe probes/color_input.c -ld3d9 -luser32 -lkernel32
Set-Location ../bottleship-v080
bun install --frozen-lockfile --ignore-scripts
bun run predev
bun node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort
```

별도 창에서 프로젝트 루트를 열고 실행한다.

```powershell
node probes/check_shader.cjs ../lab
```

검사가 성공하면 build 폴더에 idle.png, press.png, release.png가 생성된다. 실험이 끝나면 서버 창에서 Ctrl+C로 종료한다.
