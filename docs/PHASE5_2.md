# Phase 5.2 · DLL 주소 재사용과 페이지 권한

2026-12-14 · DLL 주소 재사용 시 이전 페이지 권한을 새 매핑과 동기화했다. 실제 부팅 3회 모두 기존 접근 위반을 통과했으나 16초 내 첫 화면은 나오지 않았다.

## 원인과 수정

graphic.dll 등록 해제 후 gameplayload.dll이 0x248A0000을 재사용했다. 이전 영역 기록은 제거됐지만 x86 페이지 테이블에는 읽기 전용 페이지 25개가 남았다. 명령 0x248A5254에서 .data 첫 주소 0x248B1000에 쓰면서 보호 예외가 발생했다(오류 비트 3).

PELoader에서 새 DLL 영역 등록 성공 직후, 페이징이 켜져 있고 쓰기 불가능한 페이지가 있을 때만 기존 로더의 새 이미지 기본 권한을 해당 이미지 범위에 반영한다. PageTableManager.setProtection이 TLB와 빠른 쓰기 상태를 갱신한다. 이후 VirtualProtect는 그대로 적용된다. 섹션별 최종 권한을 구현한 단계는 아니다.

## 관측과 재현

[측정 기록](../evidence/phase52.json)에서 수정 전 5.1 런타임 1회는 DLL 13개 매핑 후 충돌했다. 수정 후 3회 모두 같은 주소를 재사용했고 해당 DLL의 쓰기 불가 페이지가 0개로 줄었다. 14번째 DLL 매핑 후 userenv.GetUserProfileDirectoryA 미구현 이벤트가 마지막으로 관측됐다. 대기 원인은 미확인이다.

메인 옆 기존 개발 런타임은 일부 과거 패치가 빠져 주소 재사용이 발생하지 않았다. 해당 예비 관측은 제외했다. 고정 버전에 누적 패치를 적용해 메인 개발 런타임의 차이 파일을 동기화했다. 기존 로컬 그래픽 의존성은 유지했다. 별도 합성 DLL 대조와 전체 회귀 검사는 수행하지 않았다.

SETUP.md에 따라 서버를 시작하고 로컬 설치본을 읽기 전용으로 연결한다. 포트는 서버와 맞춘다.

~~~powershell
python probes/boot50.py --root "$env:GAME_ROOT" --port 5174 --seconds 16
~~~

build/phase50/local.json을 매회 별도로 보관한다. details의 unloaded와 module 주소를 대조한다. blocked는 DLL 매핑 이벤트 시점의 [페이지 RVA, 읽기 가능 여부] 목록이다. null은 페이징 정보 없음이다. 브라우저 외부 요청과 WebSocket 차단에 따른 Vite 경고가 있었다.
