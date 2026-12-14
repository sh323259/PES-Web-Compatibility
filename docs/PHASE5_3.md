# Phase 5.3 · 사용자 프로필과 첫 화면 전 대기

2026-12-14 · Windows / Edge 159.0.4402.55 · [집계 기록](../evidence/phase53.json)

프로필 API 호출 2회가 성공했다. 설치 미인식 오류 대화상자에서 유일한 스레드가 응답을 기다렸고 첫 화면은 관측되지 않았다.

## 관측

수정 전 40초 동안 GetUserProfileDirectoryA 미구현 이벤트가 두 번 발생했다. 마지막 스레드 표본은 MessageBoxW 대기였다. 대화상자 이벤트를 추가해 12초간 다시 관측하니 3.265초에 “Pro Evolution Soccer 2013 has not been installed.”가 표시됐다.

수정 후 40초 동안 A 호출의 버퍼 용량은 각각 12자와 11자였고 두 번 모두 종료 문자를 포함한 11자를 기록했다. 3.328초에 동일한 대화상자가 나타났다. 마지막 6개 표본에서 호출 수가 2655로 유지됐다. 유일한 스레드는 MessageBoxW에서 대기했다. 두 시점의 차이는 성능 측정값으로 사용하지 않는다. 자동 응답은 하지 않았다. 프로필 API 구현만으로는 설치 인식 문제가 해결되지 않았다. 실제 호스트의 설치 상태나 구체적으로 어떤 조회가 실패했는지는 이 메시지로 판정할 수 없다.

## 구현 범위

userenv 모듈과 stdcall 인수 3개의 A/W 함수를 등록했다. 게스트 OpenProcessToken의 단일 토큰만 지원하며 Shell32의 Application Data 위치에 맞춰 가상 프로필을 C:\Windows로 선택했다. 실제 사용자 경로를 노출하지 않는다.

로컬 Windows API를 직접 호출한 결과다. N은 종료 문자 포함 길이다.

| 조건 | ANSI | 유니코드 |
|---|---|---|
| 유효 토큰, NULL 버퍼, 용량 0 | 실패 87, 길이 유지 | 실패 122, N 기록 |
| 유효 토큰, 작은 버퍼 | 실패 122, N 기록 | 실패 122, N 기록 |
| 정확한 크기 또는 충분한 버퍼 | N 반환, N 기록 | 1 반환, N 기록 |
| NULL 토큰, 유효 버퍼 | 실패 6 | 실패 6 |

브라우저 실제 호출은 ANSI 성공 경로만 관측했다. W, 오류 경로 및 전체 회귀 검사는 별도로 실행하지 않았다. 누적 패치는 고정 버전 인덱스에 적용 가능한지 확인했다.

## 재현

SETUP.md대로 로컬 서버를 시작하고 포트와 GAME_ROOT를 지정한다.

~~~powershell
python probes/boot50.py --root "$env:GAME_ROOT" --port 5174 --seconds 40 --record phase53local
~~~

build/phase50/phase53local.json에서 events의 dialog와 details의 sample, profile을 확인한다. timeout은 관측 종료를 뜻한다. 대화상자 본문이 포함될 수 있는 원시 로그는 로컬에만 둔다. 외부 요청과 WebSocket 차단으로 Vite 경고가 발생했다.
