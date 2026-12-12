# Phase 3 · Windows 프로그램 호환성 평가

2026-12-12 · BottleShip v0.8.0 · Edge 159.0.4402.55 · Windows x86 예제

**판정은 조건부 진행이다.** 브라우저에서 입력과 소리, 외부 DLL 호출, 저장이 동작했다. WinHTTP 참조가 있는 프로그램은 기본 설정에서 첫 화면에 도달하지 못했다. 인자 정보 추가로 로딩이 가능해졌지만 WinHTTP 기능 자체는 여전히 동작하지 않았다. 상용 게임이나 패치 파일을 실행하거나 브라우저에 넣지 않았다.

## 판단 근거

| 관찰 대상 | 결과 | 해석 범위 |
|---|---|---|
| DirectInput 8 | 스페이스바 누름과 해제 확인 | 키보드 상태 조회 |
| XInput 1.3 | 미연결 → 연결 → A 버튼 → 해제 확인 | 브라우저 Gamepad API에 표준 매핑을 모의 입력했다. 실제 컨트롤러와 진동은 미검증 |
| DirectSound 8 | 441 Hz 시험 신호의 Web Audio 최대 주파수 441.43 Hz | 오디오 출력 직전까지 확인. 스피커와 캡처 장치는 미검증 |
| DLL | 자체 DLL의 ProbeValue(19)가 64 반환 | LoadLibraryA와 GetProcAddress를 거친 단일 호출. 패치 로더와 플러그인 호환 여부는 미확인 |
| 파일 | 첫 시작 시 없음 → 4바이트 쓰기 및 다시 읽기 → 페이지를 나갔다가 같은 브라우저 컨텍스트에서 다시 열어 복구 | 같은 가상 설치 경로에 한정. 브라우저 종료 후 복구 및 실제 세이브 형식은 미검증 |
| Direct3D 9 | 8×8 관리 텍스처 생성 성공 | 동일 조건으로 D3DXCreateTexture를 호출하면 유효한 텍스처를 받지 못함 |
| HLSL | D3DXCompileShader 호출 실패. d3dcompiler_43.dll 로드 실패 | 런타임의 [컴파일 경로](https://github.com/jenissimo/bottleship/blob/v0.8.0/src/worker/modules/d3dx9/compile-shader.ts)가 별도 컴파일러를 요구한다. Phase 2 예제는 미리 준비한 셰이더를 썼다 |
| WinHTTP | WinHttpCheckPlatform 참조에서 로더 중단 → 인자 수 11개 등록 후 첫 화면 도달 | 플랫폼 조회 결과는 실패. HTTP 요청은 보내지 않았다 |

## 설치본 대조 방법

프로젝트 루트에서 수행한다. 공식 [BottleShip v0.8.0](https://github.com/jenissimo/bottleship/tree/v0.8.0)의 준비는 [Phase 2](BOTTLESHIP.md)와 같다. 기본 대조는 WinHTTP 인자 정보를 추가하기 전에 수행한다.

```powershell
python -m pip install --target ../lab/pe pefile==2024.8.26
$env:PYTHONPATH = (Resolve-Path ../lab/pe).Path
python tools/compare_imports.py 'D:\Example\app.exe' ../bottleship-v080 | Set-Content -Encoding utf8 phase3-api.json
```

실험에서는 uv pip install로 같은 버전을 별도 폴더에 설치했다. 실제 경로와 상세 출력은 로컬에만 보관한다. Python이 지정한 파일에서 일반 및 지연 참조를 읽고 로컬 Bun 프로세스에 DLL 이름과 함수 이름 또는 번호, 지연 여부만 보낸다. Bun에서 [BottleShip의 정적 분류기](https://github.com/jenissimo/bottleship/blob/v0.8.0/src/worker/tools/import-census.ts)를 실행한다. 신뢰하는 소스 트리를 지정한다.

각 항목의 entries는 참조 수, distinct는 별칭을 정리한 고유 항목 수다. implemented는 처리 함수가 있다는 뜻이다. silent-stub은 동작을 생략하는 처리, unimplemented는 미구현, abi-gap은 호출 규약 정보 부족, no-hle는 대응 모듈 부재를 나타낸다. review에 추가 확인할 항목을 기록한다. 함께 배포된 DLL, 실제 호출 빈도, COM 메서드, 동적 조회는 대조 대상에서 빠진다. 분류만으로 게임 실행 여부를 판정할 수 없다.

## 독립 예제 재현

Windows PowerShell에서 Zig 0.14.1과 Bun 1.4.5가 PATH에 있고 Phase 2와 같은 폴더 구성을 쓴다고 가정한다. 개발 서버는 127.0.0.1의 5174 포트에서 실행한다. 각 빌드는 별도 폴더에서 생성한 services.exe와 probehelper.dll만 WGB에 넣는다.

```powershell
./probes/build_services.ps1
./probes/build_services.ps1 -WinHttp
node probes/check_services.cjs ../lab
node probes/check_services.cjs ../lab --winhttp
```

일반 모드는 두 입력을 따로 눌러 상태를 비교하고 오디오 주파수와 저장값을 검사한다. build/services.json과 PNG를 생성한다. 왼쪽부터 키보드, 패드, 소리, DLL, 즉시 읽기, 이전 저장값, D3DX 텍스처, HLSL, D3D 텍스처, 컴파일러 순이다. 초록은 성공, 주황은 입력 중, 회색은 없음, 빨강은 실패, 보라는 D3DX 라이브러리 부재다.

WinHTTP 모드의 마지막 칸은 플랫폼 조회다. 원본 런타임에서는 먼저 PE load failed 오류가 예상된다. 다음 명령은 별도 실험용 v0.8.0 복제본에만 적용한다. 32비트 Zig/MinGW winhttp.def의 각 장식 이름에서 스택 바이트 수를 4로 나눠 인자 수를 구했다. 런타임 생성기로 다시 생성하고 같은 WGB를 실행한다.

```powershell
$ref = '../bottleship-v080/tools/reference/win32/winhttp'
New-Item -ItemType Directory -Path $ref -ErrorAction Stop
Copy-Item probes/winhttp.sig.json -Destination $ref
Push-Location ../bottleship-v080
try { bun tools/generate-reference-argcounts.ts } finally { Pop-Location }
node probes/check_services.cjs ../lab --winhttp
```

이 모드의 성공 기준은 로더가 첫 화면에 도달하고 D3D 텍스처 대조군이 정상인 것이다. 플랫폼 호출 결과는 별도로 출력한다. 두 모드 모두 그래픽 보조 함수의 실패를 관찰값으로 남긴다.

## 후속 작업

1. 자체 예제에서 D3DXCreateTexture가 반환한 객체의 크기와 픽셀까지 검증할 수 있도록 런타임 지원을 검토한다. 이후 표면 복사와 큐브·볼륨 텍스처로 확장한다.
2. 실행 중 컴파일이 필요한 경로와 미리 컴파일된 셰이더 경로를 분리한다. WinHTTP는 인자만 등록한 상태에서 실제 전송 지원으로 간주하지 않는다.
3. 별도 예제로 여러 DLL의 상호 의존, 저장 경로, 브라우저 재시작 후 복구를 확인한 뒤 모바일 입력과 메모리를 측정한다.
