# 조사 결과와 증거 수준

| 조사 | 확인한 범위 | 판단의 한계 |
|---|---|---|
| R14·R26 | [자체 실행 로그](../docs/PHASE4_9.md)에서 미구현 API와 누락 DLL 이후 코드 0 종료를 확인했다. | 경고만으로 충돌 판정 불가 |
| R17 | [고정 버전 PE 로더](https://github.com/jenissimo/bottleship/blob/9da2590a0b38e8341c1d6e77ebc8227a4bee4eee/src/worker/core/pe-loader.ts)의 processTlsDirectory에서 콜백 주소를 읽는다. | [4.10](../docs/PHASE4_10.md) 정적 검사에서 누락 재현 및 수정. [4.10.1](../docs/PHASE4_10_1.md)에서 스레드 정상 반환도 대조했다. 동적 로딩은 미확인 |
| P18 | [검사 소스](../probes/compat47.h)에서 여러 항목이 핸들을 공유한다. | 독립적인 Windows 호환성 시험 10종으로 해석할 수 없다. |
| P03 | [운영자 설명](https://pes13.optijuegos.net/pes13)과 당시 [공개 워커](https://pes13.optijuegos.net/assets/worker-DBuE8yY4.js)에서 AOT 관련 이름을 관찰했다. | 배포 파일명은 바뀔 수 있다. 전체 정적 변환, 사용 도구, 경기 FPS는 미확인이다. |
| P05·P22 | [로컬 JIT 실험](../docs/PHASE4_6.md)은 예열 전후를 분리한다. | 실제 경기나 모바일 성능을 산출할 수 없다. |

원문 보고서 전체를 독립 검증하지 않았다. 새 주장에는 재현 조건과 원본 출처를 기록한다.
