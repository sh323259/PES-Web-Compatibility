# Phase 4.3 · 대용량 WGB 부분 읽기와 저장 분리

2026-12-12 · Windows · Edge 159.0.4402.55 헤드리스 · BottleShip v0.8.0 + 로컬 그래픽 패치

**결론** PC에서 우선 시험할 방식은 로컬 WGB 범위 읽기와 별도 쓰기 영역이다. 합성 WGB 44,037,166,307바이트(41.013 GiB) 중 첫 화면과 1.5초 대기까지 관측한 응답 본문은 15,848,675바이트(15.11 MiB, 약 0.036%)였다. 새 페이지에서 이전에 쓴 값을 읽었고 원본 파일의 내용은 유지됐다. 이번 변경은 재현용 데이터 생성기와 검사 도구다. 기존 BottleShip VFS를 그대로 사용했다.

## 확인한 경로

- [로컬 디스크 경로 판정](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/runtime/filesystem/wgb-cache-policy.ts)과 [WGB 로더](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/runtime/filesystem/wgb-loader.ts)를 확인했다. 이번 시험은 로컬 개발 서버의 /__wgb/ 경로를 썼다. 다른 URL이나 파일 가져오기에서는 OPFS에 스테이징할 수 있다.
- [VFS 선읽기](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/runtime/filesystem/vfs.ts#L2363-L2382)의 단위는 512 KiB, 남은 버퍼 임계값은 256 KiB다. 실제 HTTP 응답은 캐시 계층을 거치며 이번 최대 응답은 1 MiB였다.
- [폴더 핸들 재열기](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/handle-store.ts#L96-L108)는 폴더 안의 WGB를 찾는다. 일반 파일로 구성된 설치 폴더를 Windows 프로그램의 드라이브로 직접 마운트하는 기능은 이번에 구현하지 않았다.

## 측정 결과

| 항목 | 소형 대조군 | 대형 시험본 |
|---|---:|---:|
| ZIP64 항목 수 | 99,620 | 99,620 |
| 논리 크기 | 55,547,747 B | 44,037,166,307 B |
| 희소 파일 할당 크기 | 17,956,864 B | 19,136,512 B |
| Edge에서 ZIP 인덱스 초기화 | 101.5 ms | 96.8 ms |
| 인덱스 읽기 | 6,938,929 B | 8,134,321 B |
| 타일 이름 99,574개 조회 | 20.0 ms | 20.9 ms |
| 첫 실행 / 재진입 판정 | 4.364 / 3.510초 | 3.174 / 3.422초 |
| 첫 실행 HTTP 206 응답 | 13건 | 16건 |
| 응답 범위 합계 | 13,604,707 B | 15,848,675 B |
| 각 실행 내 중복 범위 | 0 B | 0 B |
| 첫 실행 / 재진입 검사 | 10/10 · 10/10 | 10/10 · 10/10 |

인덱스 시간은 별도 브라우저 파일 실험에서 BottleShip ZipArchive.init()만 측정했다. 준비 시간은 loadApp 요청부터 250 ms 간격의 화면 검사 두 번이 같은 결과를 반환할 때까지다. 각 수치는 단일 실행 관측값으로 실행 간 순위는 확정할 수 없다. 범위 합계는 선읽기를 포함한 HTTP 응답 헤더의 구간 길이다. 운영체제의 물리 디스크 읽기량은 측정하지 않았다. 재진입은 동일 브라우저 컨텍스트의 새 페이지에서 수행했다. 재진입 때 같은 구간을 다시 요청했다.

대형 시험본의 페이지 메모리 추정치는 519,964,339 B(495.9 MiB, 1회)였다. 최대치나 GPU 전용 메모리는 측정하지 않았다. 최초 navigator.storage.estimate()의 quota는 10 GiB, 실행 후 origin 사용량은 74,886 B였다. 임시 Edge 프로필의 수치로 다른 환경의 할당량을 예측하지 않는다. 보고서 08의 비율만으로 전체 OPFS 복사가 가능하다고 가정하지 않는다.

## 바이트 검증

합성 데이터는 41개 뱅크, 99,574개 소형 파일, 매니페스트·레지스트리·자체 x86 실행 파일·상태 파일·한글 파일로 구성했다. 대형 뱅크는 개당 1 GiB이며 빈 구간은 희소 파일로 만들었다. 두 WGB 모두 Python으로 전체 ZIP CRC를 별도 검사했다. 대형 WGB의 마지막 뱅크 헤더는 42,949,675,092바이트 위치에 있다. 4 GiB를 넘는 아카이브 오프셋을 확인한 실험이며, 단일 4 GiB 초과 파일에 대한 Win32 탐색은 별도 과제다.

[게스트 검사](../probes/storage_checks.h)의 화면 열은 순서대로 대소문자 차이, 512 KiB 경계, 뱅크 끝, 짧은 읽기와 EOF, 첫·마지막 타일, 비순차 접근, 누락 파일, 기존 저장값, 덮어쓰기 후 읽기, 잘라낸 꼬리의 EOF를 나타낸다. 재진입 시 여덟 번째 열의 주황색은 이전 실행의 저장값을 확인했다는 뜻이다. 원본 state.dat는 12바이트였고 가상 파일을 4바이트로 덮어썼다. 별도 페이지에서 원본의 값과 8바이트 꼬리를 다시 확인했다.

[폴더 비교](../probes/check_paths.cjs)는 파일 선택 입력으로 257개 합성 파일을 받았다. 256개 파일을 뒤섞어 읽고 뱅크의 서로 다른 4 KiB 구간 32개, 경계와 EOF를 포함해 각 경로에서 140,302바이트를 대조했다. 대형 시험본에서 일반 폴더와 WGB의 소형 파일 읽기는 각각 159.8 / 227.6 ms, 뱅크 구간 읽기는 18.4 / 17.5 ms였다. WGB에서는 별도로 41개 뱅크 꼬리의 고유 번호와 UTF-8 한글 경로도 검증했다. 일반 폴더 10만 개 전체의 열거 속도와 재허가는 미검증이다.

## 재현

[기본 환경](BOTTLESHIP.md)의 준비를 마치고 서버 시작 전에 프로젝트 루트에서 실행한다. Python 3.12와 NTFS 희소 파일을 사용했다. 생성기는 같은 이름을 덮어쓰지 않는다. 기존 시험본이 있으면 생성 단계를 생략한다. 희소 파일을 지원하지 않는 위치에 복사하면 논리 크기만큼 공간이 필요할 수 있다.

```powershell
New-Item -ItemType Directory -Force build | Out-Null
$inc = Join-Path (Split-Path (Get-Command zig.exe).Source) 'lib/libc/include/any-windows-any'
zig.exe cc -target x86-windows-gnu -Os -DCHECK_STORAGE -nostdlib -isystem $inc '-Wl,--entry,start' '-Wl,/subsystem:windows' -o build/storage.exe probes/services.c -ld3d9 -luser32 -lkernel32
python probes/make_storage.py
python probes/make_storage.py --large
$env:BS_WGB_ROOTS = (Resolve-Path build/io43).Path
Set-Location ../bottleship-v080
bun node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5174 --strictPort
```

두 번째 PowerShell에서 프로젝트 루트를 기준으로 실행한다. 메모리 검사가 필요 없으면 --memory를 생략한다. 마지막 명령은 전체 논리 데이터를 순차 검사하며 브라우저 측정에 포함하지 않는다.

```powershell
node probes/check_storage.cjs ../lab
node probes/check_storage.cjs ../lab --large --memory
node probes/check_paths.cjs ../lab
python -m zipfile -t build/io43/large.wgb
python -m unittest discover -s tests -v
```

## 적용 범위

원본 게임 폴더를 읽거나 복제하지 않았다. 희소 데이터의 빈 구간과 고정 길이 파일은 실제 자산 분포를 대표하지 않는다. 실제 게임 로딩 시간, Android, 브라우저 완전 종료 후 영속성, 실제 설치 폴더의 직접 실행은 검증하지 않았다. 다음 단계에서는 선읽기가 유리한 순차 구간과 작은 무작위 읽기에서의 낭비를 구분하고, 반복 실행 시 메모리 추세를 측정한다.
