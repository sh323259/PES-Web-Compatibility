# Phase 5.4 · 설치 환경 조회 진단

2026-12-14 · [집계 기록](../evidence/phase54.json)

호스트의 32비트 설치 경로는 일치했지만 게스트는 설치 레지스트리 키를 두 번 찾지 못했다. 설치 오류 대화상자에서 첫 화면 전 대기가 이어졌다.

## 근거

Windows에서 HKLM\SOFTWARE\KONAMI\PES2013의 32비트 뷰를 읽었다. installdir(REG_SZ)은 지정된 게임 폴더와 같은 디렉터리였다. 64비트 뷰의 동일 조회는 오류 2였다. 게스트는 probes/folder50.py에서 파일을 rom 아래에 연결하지만 registry.json에는 HKLM\Software와 빈 값 목록만 제공한다. BottleShip의 Registry.open은 등록된 키, 기본 키 및 하위 키 존재 여부를 검사한다.

Edge에서 12초씩 두 번 관측했다. 매회 계측 대상 호출 74개 중 설치 키를 여는 RegOpenKeyExW는 2611번과 2654번에서 모두 오류 2를 반환했다. 두 번째 실행에서 경로에는 명시적 WOW6432Node가 없었고 뷰 플래그도 0이었다. 이어진 2655번 호출은 MessageBoxW였다. 두 실행 모두 3.343초에 설치 오류가 표시됐다. 첫 실행에는 대화상자 순번과 뷰 플래그 계측이 없었다.

두 번째 실행에서 모듈 경로 조회 18회와 현재 디렉터리 조회 및 변경 4회는 성공했다. 파일 열기 9회 중 2회, 속성 조회 41회 중 27회가 실패했다. 선택적 파일 탐색일 수 있다. 조회 성공만으로 반환 경로가 올바르다고 판정할 수 없다. 설치 키를 열지 못해 어떤 값을 필요로 하는지도 미확인이다. 호스트와 게스트를 변경하지 않고 관측했으므로 설치 정보 누락은 유력한 원인 후보로 남는다.

## 재현

SETUP.md의 서버를 실행하고 로컬에서 다음 명령을 사용한다. 계측은 개발 서버 응답의 일반 디스패처 경로에 한정된다. 비동기 파일 실패는 다른 스레드의 오류를 잘못 읽지 않도록 상태 코드를 비워 둔다. 원시 부팅 로그에는 로컬 대화상자 내용이 포함될 수 있다. 공유할 때는 집계본만 사용한다.

~~~powershell
python probes/boot50.py --root "$env:GAME_ROOT" --port 5174 --seconds 12 --lookup-trace --record phase54local
python probes/install54.py --root "$env:GAME_ROOT" build/phase50/phase54local.json
~~~
