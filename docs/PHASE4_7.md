# Phase 4.7 · Win32 API와 DLL 실행 호환성

자체 제작 x86 프로그램을 Windows용 Edge 159.0.4402.55에서 실행했다. 실제 PES 2013과 Android는 시험하지 않았다. WinHTTP 전송은 항상 연결 실패를 반환하며 외부 통신은 지원하지 않는다.

Phase 3의 기존 테스트는 화면만 표시돼도 통과할 수 있었다. 이제 플랫폼 조회 결과까지 검사한다. 정적 호출을 등록한 뒤에도 LoadLibraryW가 실패해 가상 시스템 DLL 목록에 winhttp를 등록했다. Phase 3에서 임시로 추가했던 인자 수 정보 없이 새 테스트를 통과했다.

| 번호 | 검사 | 수정 전 | 수정 후 |
|---|---|---|---|
| 1 | 자체 DLL 중복 로드·함수 조회·참조 유지 | 통과 | 통과 |
| 2 | WinHTTP 정적 호출과 동적 함수 조회 | 실패 | 통과 |
| 3 | 세션·연결·요청 핸들 구분 | 실패 | 통과 |
| 4 | 잘못된 핸들 유형과 콜백 해제 | 실패 | 통과 |
| 5 | 오프라인 전송 실패와 수신 거부 | 실패 | 통과 |
| 6 | 응답 조회 거부와 버퍼 경계값 보존 | 실패 | 통과 |
| 7 | 중복 해제·하위 핸들 정리·비동기 거부 | 실패 | 통과 |
| 8 | 드라이브 목록 크기와 부족한 버퍼 처리 | 실패 | 통과 |
| 9 | 가상 C·D 드라이브와 문자열 종료 확인 | 실패 | 통과 |
| 10 | 밀리초 시각과 짧은 버퍼 거부 | 실패 | 통과 |

수정 전에는 7번에서 중복 해제까지만 검사했다. 수정 후에는 부모 해제와 비동기 요청 거부까지 추가했다.

## 구현 범위

- WinHTTP 함수 11개에 호출 규약과 동기 처리 경로를 등록했다. WinHttpCheckPlatform의 성공은 모듈을 호출할 수 있다는 뜻이다. DNS, HTTP, TLS, 프록시 처리와 실제 콜백 실행은 구현하지 않았다.
- 유효한 요청의 [WinHttpSendRequest](https://learn.microsoft.com/en-us/windows/win32/api/winhttp/nf-winhttp-winhttpsendrequest)는 12029, 응답 없는 조회는 12019로 실패하도록 정했다. 핸들 유형 오류는 12018, 닫힌 핸들은 6이다. 이 값은 이 환경에서 선택한 동작이며 모든 Windows 버전의 오류 순서를 재현했다고 볼 수 없다.
- [GetLogicalDriveStringsW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getlogicaldrivestringsw)는 가상 드라이브 두 개에 대해 필요 길이 9, 성공 길이 8을 반환한다. 호스트 드라이브를 열거하지 않는다.
- [timeGetSystemTime](https://learn.microsoft.com/en-us/windows/win32/api/timeapi/nf-timeapi-timegetsystemtime)은 게스트 시계를 이용해 TIME_MS를 기록한다.

## 재현

새 BottleShip v0.8.0 개발 체크아웃에는 프로젝트 루트에서 `python runtime/apply_graphics.py ../bottleship-v080`를 한 번 실행한다. [WASM 컴파일러 준비](PHASE4.md)는 별도다. 이미 4.6을 적용한 개발 환경에서는 대신 BottleShip 루트에서 `git apply <증분 패치 경로>`로 BottleShip-phase4.6-to-4.7.patch만 적용한다.

Zig와 Bun을 PATH에 두고 ../lab에 playwright-core와 pngjs를 준비한다. 아래 두 파일을 빌드한 뒤 BottleShip 루트의 별도 터미널에서 `bun node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort`로 서버를 시작한다. 검사 명령은 프로젝트 루트에서 실행한다.

```powershell
./probes/build_services.ps1 -Compat
./probes/build_services.ps1 -WinHttp
# 서버 시작 후
node probes/check_services.cjs ../lab --compat
node probes/check_services.cjs ../lab --winhttp
```

build/compat47.json에 위 표 순서로 화면 판독 결과가 저장된다. 실패 하나라도 있으면 종료 코드가 0이 아니다. 이번 실행에서 기존 텍스처·필터, 키보드·패드, 재실행 후 저장값, 오디오(441.43 Hz) 검사도 통과했다. BottleShip 타입 검사와 DLL 관련 Bun 테스트 73개, 프로젝트 Python 테스트 19개가 통과했다.
