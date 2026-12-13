# 개발 환경 구성

## 기본 검사

루트에서 Python 3.12로 실행한다. 게임 파일이나 브라우저가 필요 없다.

```powershell
python -m unittest discover -s tests -v
python tools/inspect_installation.py --help
```

PowerShell 7.4 이상에서는 `./scripts/verify.ps1`로 두 명령을 실행할 수 있다. 기준은 54개 통과다.

## Phase 4.24 호환성 주의 사항

4.22~4.23의 module-images 형식은 버전 2이고 4.24부터는 버전 3이다. pefile을 준비한 뒤 ./scripts/verify.ps1 -Snapshot424 로 복원 시험을 실행한다. 기존 스냅샷은 별도로 보존한다. 이전 형식과의 호환성은 보장하지 않는다. 새 환경에서 아래 서버를 준비한 후 프로젝트 루트에서 ./scripts/verify.ps1 -Loader422 로 4.21과 4.20의 합성 예제를 검사한다.

## Windows 브라우저 검사

검증 환경은 Windows, PowerShell 7.6, Python 3.12.6, Git, Node.js 24.22.1과 npm, Bun 1.4.5, Zig 0.14.1, Microsoft Edge다. Edge는 로컬에 설치하고 다른 명령은 PATH에 둔다. Zig 실행 파일 옆에 lib/libc/include/any-windows-any가 필요하다. 새 상위 폴더에서 시작한다.

```powershell
git clone https://github.com/sh323259/PES-Web-Compatibility.git
Set-Location PES-Web-Compatibility
./scripts/setup.ps1
```

스크립트는 GitHub와 패키지 레지스트리를 사용한다. 형제 폴더 ../bottleship-v080에 BottleShip과 vendor/v86을 받고 고정 커밋을 확인한다. 누적 패치 적용 후 ../lab에 playwright-core 1.66.0과 pngjs 7.0.0을 설치한다. Bun 잠금 파일로 의존성을 설치하고 predev 및 자체 번들 5개 빌드를 실행한다. 전역 도구와 [선택형 셰이더 컴파일러](docs/PHASE4.md)는 설치하지 않는다.

첫 터미널에서 서버를 실행한다.

```powershell
Set-Location ../bottleship-v080
bun.exe node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort
```

두 번째 터미널에서 프로젝트 루트로 이동해 실행한다.

```powershell
./scripts/verify.ps1 -Browser
```

기본 검사, 타입 검사, Phase 4.7·4.8 화면 검사와 4.9 진단을 실행한다. build/diag49.html과 build/diag49.json을 확인한다. 종료하려면 서버 창에서 Ctrl+C를 누른다. 전체 그래픽·성능·Android 시험은 포함하지 않는다.

## 기존 환경과 오류 처리

- 기존 4.9 환경은 서버를 켜고 검증만 실행한다. 번들이 없다면 [4.9 빌드 명령](docs/PHASE4_9.md)을 사용한다.
- setup은 관리 표시가 없는 기존 lab이나 수정된 외부 소스에서 중지한다. 기존 폴더를 지우지 말고 별도 상위 폴더를 사용한다. 같은 설치에서 재실행하면 패치 해시를 확인하고 생성 파일과 예제 번들을 다시 만든다. 해시 표시는 로컬 편집까지 검사하지 않는다.
- 새 클론에서 서브모듈이 비었다면 `git -C ../bottleship-v080 submodule update --init --recursive` 후 재시도한다. 5174가 사용 중이면 해당 프로세스의 소유자와 실행 위치를 확인한다.
- 빌드·검사 실패 시 첫 오류와 실패 명령을 기록한다. 이전 build 결과의 수정 시각을 확인하고 새 결과로 혼동하지 않는다.

## 선택 검사

[Phase 4.10](docs/PHASE4_10.md)에서 pefile과 -Tls를 사용해 직접 빌드한 x86 예제를 Windows와 Edge에서 비교한다.


[Phase 4.10.1](docs/PHASE4_10_1.md)은 같은 준비 후 `./scripts/verify.ps1 -Threads`로 실행한다. -Tls와 -Browser를 포함한다. 직접 빌드한 스레드, 동기화와 DLL 대조 예제를 Windows에서도 실행한다.


[Phase 4.11](docs/PHASE4_11.md)은 `./scripts/verify.ps1 -Integration`으로 앞 단계까지 실행한 뒤 `python probes/report_integration411.py`로 화면을 포함한 보고서를 만든다.


[Phase 4.12 장시간 검사](docs/PHASE4_12.md)는 선택적으로 실행한다. 기본 검사에는 60분 실행이 포함되지 않는다.


[Phase 4.13](docs/PHASE4_13.md)의 `./scripts/verify.ps1 -Load`는 기본·브라우저 검사 뒤 5개 번들을 빌드하고 11회 측정한다. -Threads와 -Integration은 별도다. 128 MiB 파일과 5개 WGB, 임시 프로필을 위한 디스크 공간이 필요하다.

[Phase 4.14](docs/PHASE4_14.md)의 `./scripts/verify.ps1 -Cpu`는 기본·브라우저 검사 뒤 12개 번들로 23회 측정한다. 기본 JIT 서버에서 실행한다. 디스크에 번들과 23개 브라우저 프로필을 저장할 공간이 필요하다.

[Phase 4.15](docs/PHASE4_15.md)의 `./scripts/verify.ps1 -Endurance`는 4.14 번들을 빌드해 총 81분의 복합 부하를 측정한다. 부팅·재시작 시간은 별도다. 기본 JIT 개발 서버를 사용한다.

[Phase 4.16](docs/PHASE4_16.md)의 `./scripts/verify.ps1 -Startup`은 새 누적 패치를 적용한 BottleShip에서 OPFS 동기 읽기 버퍼와 지연을 비교한다. 기존 패치가 적용된 디렉터리는 보존하고 새 상위 폴더에서 설정한다.

[Phase 4.17](docs/PHASE4_17.md)의 `./scripts/verify.ps1 -Delay`는 4.17 누적 패치가 적용된 개발 서버에서 11회 측정한다. 측정 시간은 26분 20초이며 빌드·재시작 시간이 추가된다.

[4.26](docs/PHASE4_26.md)은 `./scripts/verify.ps1 -Integrity426`으로 실행한다. [4.27](docs/PHASE4_27.md)의 `./scripts/verify.ps1 -Preflight427`은 4.26을 포함한다. 두 명령 모두 패치된 5174 개발 서버와 임시 Edge 프로필을 사용한다. 별도 체크아웃은 `-BottleShip $env:BOTTLESHIP_ROOT`로 지정한다.
