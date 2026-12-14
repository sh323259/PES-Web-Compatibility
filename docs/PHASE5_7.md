# Phase 5.7 · 설치 메타데이터 비교

2026-12-14 · [집계 기록](../evidence/phase57.json)

32비트 Windows에 있는 version 값이 게스트에는 없었다. 실패한 요청은 별도 항목이었으며 첫 화면에 도달하지 못했다.

| 항목 | Windows 32비트 뷰 | 게스트 | 실제 요청 |
|---|---|---|---|
| installdir | REG_SZ | REG_SZ | 성공 |
| version | REG_SZ | 없음 | 관측된 두 요청에 해당하지 않음 |
| 별도 항목 | 미확인 | 조회 오류 2 | 두 번째 요청 |

호스트 비교기는 두 항목의 형식만 질의한다. 게스트에서는 키가 열릴 때마다 병합된 레지스트리의 두 항목을 대조하고, 바로 다음 일반 디스패처 호출이 RegQueryValueExW일 때만 연결한다. 두 번째 항목의 이름과 내용을 집계하지 않았다. 경로 연결은 5.5와 동일하다.

Edge에서 20초씩 두 번 관측했다. 두 번째 요청은 1회차에서 unknown이었다. 이름에 코드·키·식별자 관련 표현이 있는 경우까지 보호 분류를 넓힌 2회차에서는 restricted였다. 이는 기록 제외 기준이며 인증 실패를 입증하지 않는다. 분류 규칙만 달라졌다. 각 실행의 대화상자는 3.343초와 3.391초에 나타났다. version을 추가하면 해결된다는 근거는 없다.

## 재현

SETUP.md의 서버를 시작한다. 현재 규칙으로 재실행하면 두 기록 모두 확장된 분류를 사용한다. 호스트 자료형은 집계 시점에 읽는다.

~~~powershell
python probes/install55.py --port 5174 --root "$env:GAME_ROOT" --record phase57
python probes/install55.py --port 5174 --root "$env:GAME_ROOT" --record phase57repeat
python probes/metadata57.py build/phase55/phase57.json build/phase55/phase57repeat.json
~~~

이번 범위는 설치 정보 비교와 로컬 부팅 관측이다. 전체 회귀 검사는 실행하지 않았다.
