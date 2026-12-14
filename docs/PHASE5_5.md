# Phase 5.5 · 32비트 설치 경로와 가상 파일 시스템

2026-12-14 · Edge 159.0.4402.55 · [집계 기록](../evidence/phase55.json)

5.5 진단에서 실제 설치 경로를 가상 루트로 연결했다. 두 번 모두 경로 조회와 작업 폴더 변경이 성공했으나 다른 값 조회가 실패하고 설치 오류가 이어졌다.

## 자체 제작 x86 프로그램

각 조건마다 새 브라우저에서 동일한 EXE를 실행했다. HKLM의 실험용 키를 열고 유니코드 문자열을 조회한 뒤 파일 이름을 붙여 CreateFileW와 ReadFile로 4바이트를 비교했다.

| 조건 | 종료 코드 | 관측 |
|---|---|---|
| 키 없음 | 0x550102 | 키 열기 오류 2 |
| C:\ | 0x550000 | 파일 내용 일치 |
| C:\absent55\ | 0x550303 | 경로 오류 3 |

## 실제 설치본

install55.py는 호스트 32비트 뷰의 installdir이 REG_SZ이고 사용자가 선택한 폴더와 동일한 경우에만 실행한다. 게스트 레지스트리에는 이 값 하나를 C:\로 변환해 넣는다. 호스트 경로 문자열을 전달하지 않는다. 원본과 Windows 레지스트리는 읽기 전용이다. 기존 boot50.py의 기본 동작은 유지한다.

20초씩 두 번 관측했다. 5.4에서 실패한 키 열기 두 건은 모두 성공했다. 첫 번째 값 조회(installdir)와 SetCurrentDirectoryW도 성공했다. 두 번째 실행에서 변경 요청이 C:\와 일치함을 추가 확인했다. 두 번 모두 두 번째 값 조회(2659번)가 오류 2를 반환했다. 이름은 분류 목록 외의 other로 처리했고 값은 수집하지 않았다. 2661번 MessageBoxW에서 기존 설치 오류가 3.344초와 3.375초에 표시됐고 첫 Present는 없었다. 시간 순서만으로 두 번째 조회와 오류의 인과관계를 확정할 수 없다.

## 재현

SETUP.md에 따라 서버를 시작한다. 아래 명령은 저장소 루트에서 실행한다. 원시 기록은 build/phase55에만 보관한다.

~~~powershell
./probes/build_install55.ps1
python probes/install55.py --port 5174
python probes/install55.py --port 5174 --root "$env:GAME_ROOT"
python probes/install55.py --port 5174 --root "$env:GAME_ROOT" --record repeat
~~~

검증 범위는 합성 3조건과 로컬 2회다. 전체 회귀 검사는 수행하지 않았다.
