# 웹 포팅 기술 조사 (2026-12-11)

2026-12-12 후속 실험은 [BottleShip v0.8.0 실행 기록](BOTTLESHIP.md)에 정리했다. 아래 내용은 12월 11일 조사 당시의 기록이다.

## 조사 대상과 확인된 사실

| 프로젝트 | 방식 | GPU | 평가 |
|---|---|---|---|
| [OptiJuegos PES 2013 Web](https://pes13.optijuegos.net/pes13) | 개발자 설명상 PC판을 WebAssembly로 재컴파일 | WebGPU/WebGL 2 | 같은 PC판 게임의 웹 구동이 가능함을 보여줌. 공식 소스/일반화 도구를 확인하지 못함. PC 세이브·옵션 파일 가져오기 지원. 임의 데이터 교체 및 Kitserver 지원은 미확인. |
| [retro-port](https://github.com/Dhaiwat10/retro-port) | x86 → C → WebAssembly | D3D8 → WebGPU | AI 에이전트 기반 개발 사례. D3D9는 큰 확장이 필요하다고 명시. |
| [Cricket 07 Browser](https://github.com/Dhaiwat10/cricket07-browser) | 정적 재컴파일 | D3D8 → WebGPU | Windows 스포츠 게임을 브라우저에서 구동한 공개 구현 사례. 원본 게임은 미포함. |
| [recomp-kit](https://github.com/veritr1x/recomp-kit) | 범용 x86 정적 재컴파일 및 Windows API 호환 | D3D9 → WebGPU/Metal/Vulkan | 장기 평가 후보. 브라우저와 네이티브 빌드 도구가 있음. 대상 게임별 설정·호환 작업 필요. |
| [NFS Most Wanted Recomp](https://github.com/veritr1x/nfsmw-recomp) | recomp-kit 사용 | D3D9 | 브라우저에서 제한된 레이스 구동 검증. 알려진 로딩·호환 이슈 있음. Windows용 모드는 그대로 사용하지 않음. |
| [NFS Underground 2 Web](https://github.com/th0mk/nfsu2-web) | x86 → C → WebAssembly | D3D9 → WebGPU | 번역·텍스처 모드 적용 및 게임 구동 사례. 해당 저장소는 2026-11-09 아카이브됨. |
| [BottleShip](https://github.com/jenissimo/bottleship) | v86 기반 x86 실행 및 Win32 HLE, JIT/AOT 캐시 | D3D3–9 → WebGPU | 파일 가져오기, 모바일 조작, 사용자 파일 호환성 초기 평가에 적합. PES 2013 확인 사례 없음. |
| [BoxedWine](https://www.boxedwine.org/) | x86/Linux 커널 에뮬레이션 + Wine | Wine 그래픽 계층 | 브라우저 실행 지원. 모바일 3D 게임 성능 및 호환성 불확실. |

## 대상 프로그램 특성

[PCGamingWiki](https://www.pcgamingwiki.com/wiki/Pro_Evolution_Soccer_2013)에 따르면 PES 2013 PC판은 32비트 x86과 Direct3D 9를 사용하며 Shader Model 3.0을 요구한다. 실제 사용자 설치본의 PE 헤더, imports 및 패치 파일은 아직 확인하지 않았다.

## 패치와 호환성

* [Kitserver 13 소스와 매뉴얼](https://github.com/jesusminano/kitserver): Windows DLL로 구성된 모드 로더. 파일 리디렉션, 유니폼·페이스 등 게임 고유 기능과 실행 파일 버전에 의존한다.
* 정적 변환과 동적 DLL 로딩의 차이를 고려해야 한다. 기존 Windows DLL의 자동 호환을 전제로 해서는 안 된다.
* 한국어 데이터, 옵션 파일, 압축 아카이브, 외부 데이터 리디렉션, 실행 코드 수정은 서로 다른 문제다. 사용자의 설치본에서 실제 파일 구성을 읽기 전용으로 분류할 것.
* 원격 게임 스트리밍은 비교 대상일 수 있으나, 사용자의 목표인 모바일 기기 자체 연산과 동일한 방식은 아니다.

## 미확인 항목

- OptiJuegos가 실제 사용한 바이너리 변환 도구 및 내부 런타임 구조
- 사용자 설치본의 버전, 보호 여부, API·DLL 의존성, 한국어 패치와 최신 시즌 패치 구성
- BottleShip/recomp-kit에서 해당 설치본의 실행 가능성
- 갤럭시 S26 Ultra에서 프레임률, RAM, 발열, 입력 지연

## 권리 및 처리 원칙

각 저장소의 원본 코드 라이선스는 해당 게임의 라이선스와 별개다. 소스 라이선스 및 의존성은 실제 도입 전에 다시 확인한다. 상용 게임/유저 패치 파일을 복제하거나 외부 배포하지 않는다. DRM 처리와 게임 코드·자산 재제작은 범위 밖이다.
