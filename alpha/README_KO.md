# PES Web Compatibility v0.6.10.3-alpha.1

Windows에서 본인이 보유하고 설치한 PES 2013을 로컬 Edge로 실행하는 실험용 도구다. 게임, 패치본, 등록 정보, 완성된 실행 엔진은 포함하지 않는다.

## 준비

- Windows 11 x64, Microsoft Edge, [Python 3.12 x64](https://www.python.org/downloads/windows/) (pip와 Tk 포함), [Git](https://git-scm.com/download/win), [Node.js 24](https://nodejs.org/) (npm 포함)를 설치한다. 새 터미널에서 python --version, git --version, node -v, npm -v를 확인한다.
- 정상 설치된 게임 폴더와 Windows 32비트 설치 정보가 일치해야 한다. 별도 게임 폴더에 개인 파일을 넣지 않는다. 신뢰하는 설치본만 사용한다.
- 첫 설치는 인터넷이 필요하다. GitHub, PyPI, npm에서 소스와 실행 도구를 받아 ZIP을 푼 위치의 .alpha에 설치한다. 관리자 권한이 필요하지 않다.

## 시작

1. Releases에서 PES-Web-Launcher.zip을 내려받는다. PowerShell에서 Get-FileHash .\PES-Web-Launcher.zip으로 SHA256SUMS.txt와 대조한다.
2. 게임 설치 폴더 밖의 짧은 새 경로에 압축을 모두 푼다. 예를 들어 D:\PESAlpha를 사용한다.
3. Start.bat을 실행하고 첫 설치가 끝날 때까지 기다린다. pes2013.exe가 있는 폴더를 선택한다.
4. 이번 세션에 한해 Windows의 등록값을 게임에 제공할지 선택한다. 거절하면 등록값 없이 실행하며 설치 오류가 날 수 있다. 취소하면 게임을 시작하지 않는다.
5. Edge 창에서 Enter와 방향키로 메뉴를 조작한다. 경기 재개는 X를 사용한다. 경기 전 흰 화면이 지속되면 Esc를 눌러 본다. 종료할 때는 실행기가 연 Edge 창을 닫는다.

## 데이터와 구성 요소

게임 폴더를 읽기 전용으로 연결한다. 로컬 서버는 127.0.0.1에서만 열리며 게임 파일은 해당 브라우저 세션에서 요청할 때 메모리로 제공한다. 등록값은 설치 키가 일치하는 조회에만 연결한다. 이 도구는 게임 파일, 등록값, 화면을 보고서로 저장하거나 배포 서버에 업로드하지 않는다. 실행 중 생성된 폴더를 다른 사람에게 보내지 않는다.

[패치 대상 BottleShip v0.8.0](https://github.com/jenissimo/bottleship/tree/v0.8.0) · [외부 구성 요소 고지](https://github.com/jenissimo/bottleship/blob/v0.8.0/THIRD-PARTY-NOTICES.md) · [vkd3d-shader WASM 0182fc9c](https://github.com/unknown-gd/vkd3d-wasm/releases/tag/0182fc9c). BottleShip 라이선스는 runtime/BottleShip-LICENSE.txt, 변경 사항은 CHANGELOG.md 및 runtime/integration.patch에 있다. 브라우저 제어에는 Playwright, 이미지 처리에는 Pillow, 의존성 설치에는 Bun을 사용한다.

문제 해결은 KNOWN_ISSUES.md를 확인한다.
