# Phase 4.8 · Windows 초기화 검사

Windows Edge 159.0.4402.55에서 자체 제작 x86 예제를 실행했다. GetFullPathNameA/W가 공유 경로에 현재 드라이브를 붙이는 오류를 수정했다. 두 함수가 경로 처리 코드를 공유하며 상위 폴더로 이동해도 서버와 공유 이름을 보존한다.

| 번호 | 검사 | 수정 전 | 수정 후 |
|---|---|---|---|
| 1 | HKCU DWORD 쓰기와 대소문자 구분 없는 조회 | 통과 | 통과 |
| 2 | 한글 REG_SZ와 부족한 버퍼 재조회 | 통과 | 통과 |
| 3 | 없는 레지스트리 값과 키 닫기 | 통과 | 통과 |
| 4 | Windows·시스템 디렉터리 버퍼 크기 | 통과 | 통과 |
| 5 | 현재 폴더 기준 한글 상대 경로 | 통과 | 통과 |
| 6 | 드라이브 절대 경로와 파일명 위치 | 통과 | 통과 |
| 7 | UNC 공유 루트 보존과 ANSI·UTF-16 파일명 위치 | 실패 | 통과 |
| 8 | 페이지 크기·할당 단위·CPU 수 | 통과 | 통과 |
| 9 | 자체 DLL 초기화 1회 후 함수 호출과 해제 | 통과 | 통과 |
| 10 | 오프라인 전송 실패 후 핸들 정리와 화면 표시 | 통과 | 통과 |

경로 문자열만 검사했다. 네트워크 공유 접근, 특수 장치 경로, 복잡한 DLL 의존성 순서, 실제 게임과 Android는 검증하지 않았다. 예제는 오프라인 오류 12029를 받으면 한 번에 종료 처리하고 화면을 표시한다. 다른 앱의 재시도 루프에는 개입하지 않는다.

Phase 4.7 검사 10개, 기존 입력·오디오·저장 검사, Bun 테스트 47개, Python 테스트 19개 및 타입 검사 통과.

## 재현

[Phase 4.7](PHASE4_7.md)의 개발 환경을 사용한다. 새 BottleShip v0.8.0에는 최신 runtime/apply_graphics.py를 한 번 적용한다. 이미 4.7이 적용된 경우 BottleShip 루트에서 BottleShip-phase4.7-to-4.8.patch만 git apply로 적용한다. 로컬 개발 서버를 5174 포트에서 다시 시작하고 프로젝트 루트에서 실행한다.

```powershell
./probes/build_services.ps1 -Init
node probes/check_services.cjs ../lab --init
./probes/build_services.ps1 -Compat
node probes/check_services.cjs ../lab --compat
```

probes/init48.h의 열 가지 결과는 화면 왼쪽부터 위 표 순서로 표시한다. build/init48.json과 build/services-init48.png에서 판독 결과와 화면을 확인한다.
