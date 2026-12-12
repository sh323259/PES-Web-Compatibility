# Phase 3.5 · D3DX9 그래픽 호환성 개선

2026-12-12 · BottleShip v0.8.0 · Windows · Edge 159.0.4402.55

자체 x86 예제에서 D3DX9 함수 5종을 호출하고 반환 객체와 실제 픽셀을 확인했다. 외부 컴파일러가 없는 환경에서도 제한된 HLSL 식을 실행 중에 컴파일해 화면에 표시했다. 실제 PES 2013 실행 및 패치 호환성은 미검증이다.

## 구현 범위

| 함수 | 지원 범위 |
|---|---|
| D3DXCreateTexture, D3DXCreateCubeTexture, D3DXCreateVolumeTexture | 기존 BottleShip 요구 조건 조정기와 Direct3D 9 생성기를 연결했다. 포맷과 크기 기본값, 밉 레벨은 해당 구현을 따른다. |
| D3DXLoadSurfaceFromMemory, D3DXLoadVolumeFromMemory | 동일 크기 복사, 부분 영역, 행 및 슬라이스 간격, A8R8G8B8·X8R8G8B8·R5G6B5, 색상 키를 지원한다. 목적지 리소스의 기존 Lock/Unlock 경로를 쓴다. |
| D3DXCompileShader | 기존 D3DCompile을 찾지 못한 경우에만 제한된 식을 BottleShip의 기존 셰이더 어셈블러로 전달한다. |

압축 포맷 복사, 확대·축소, sRGB 변환, 디더링은 지원하지 않는다. HLSL 보조 경로는 8 KiB 이하의 단일 float4 반환 함수, 상수 4개로 구성한 벡터, 선택적 입력 하나, 괄호 및 덧셈·뺄셈·곱셈으로 제한된다. vs_3_0의 POSITION과 ps_3_0의 COLOR0 출력만 처리한다. 매크로, include, 비기본 플래그, 상수 테이블 요청, 행렬, 샘플러 및 분기 등에는 별도 컴파일러가 필요하다.

## 재현

[기본 개발 환경](BOTTLESHIP.md)에서 사용한 Git 복제본이 프로젝트 옆의 ../bottleship-v080에 있어야 한다. 새 복제본에서 아래 명령을 한 번 실행한다. 이미 변경 사항을 적용한 개발 폴더에서는 설치를 건너뛴다. WinHTTP 실험은 별개다.

```powershell
python runtime/apply_graphics.py ../bottleship-v080
```

런타임 개발 서버를 다시 시작하고 프로젝트 루트에서 다음을 실행한다. Zig 0.14.1과 Bun 1.4.5를 사용했다. 필요하면 빌드 스크립트에 -Zig 옵션으로 실행 파일 경로를 지정한다.

```powershell
./probes/build_services.ps1 -Textures
node probes/check_services.cjs ../lab --textures
$zigInclude = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -DDRAW_SM3 -DRUNTIME_HLSL -Os -nostdlib -isystem $zigInclude '-Wl,--entry,start' '-Wl,/subsystem:windows' -o ../bottleship-v080/public/hlsl.exe probes/color_input.c -ld3d9 -luser32 -lkernel32 -ld3dx9_43
node probes/check_shader.cjs ../lab --hlsl
```

## 판정 기록

텍스처 화면은 왼쪽부터 아래 10개 검사에 대응한다. 이번 실행에서 모두 초록색이었다.

1. 8×4 텍스처의 크기·포맷과 밉 레벨 4개
2. 전체 표면 전송 후 마지막 픽셀
3. 원본과 대상의 시작 위치가 다른 부분 복사, 행 간격, 외부 픽셀 보존
4. 색상 키에 일치한 픽셀의 알파 제거
5. 대상 범위 초과 및 잘못된 행 간격 거부
6. 큐브 텍스처의 음의 Z 면 조회
7. RGB565에서 ARGB로 변환한 빨강·초록·파랑·흰색
8. 4×4×4 볼륨 생성과 크기 확인
9. 패딩이 포함된 볼륨의 두 슬라이스에서 픽셀 읽기
10. 잘못된 슬라이스 간격 거부

셰이더 예제는 미정의 변수를 거부한 다음 정점 셰이더 1개와 픽셀 셰이더 2개를 소스에서 컴파일했다. Space를 누르고 떼자 화면 중앙이 #2060E0 → #FF8020 → #2060E0으로 바뀌고 배경은 #101820으로 유지됐다. 기존 서비스 예제의 D3DX 텍스처 생성·단색 셰이더 컴파일도 성공했다. TypeScript 형식 검사 통과.

다음 검증 대상은 실제 텍스처 샘플링과 필터링, 원본과 다른 크기의 복사, 상수 테이블을 사용하는 셰이더다. 정적 분석기가 처리 함수를 발견해도 모든 인자와 형식의 동작이 보장되지는 않는다.
