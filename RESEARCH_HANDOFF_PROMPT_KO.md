다음 프로젝트를 확인하고 별도 clone에서 독립 조사를 진행해 주세요.

https://github.com/sh323259/PES-Web-Compatibility

목표는 Phase 4.24에서 첫 스냅샷 복원 후 나타난 overlayChanged: true의 원인을 확인하는 것입니다. 저장 직전과 새 브라우저 프로필에서 복원 직후의 가상 파일 쓰기 목록과 파일 내용을 비교해 주세요. 단순 해시 차이와 실제 파일 손실을 구분해 주세요.

진행 지침입니다.

1. 새롭고 분리된 폴더에 저장소를 clone하고 시작 커밋 ID를 기록해 주세요. 기존 프로젝트 작업 폴더를 재사용하거나 편집하지 마세요.
2. AGENTS.md, HANDOFF.md, NEXT_TASK.md, CURRENT_STATUS.md, README.md, docs/PHASE4_24.md, SETUP.md, KNOWN_ISSUES.md와 RESEARCH_HANDOFF.md를 읽어 주세요.
3. 합성 파일과 프로젝트 자체 제작 테스트만 사용해 주세요. 실제 PES 2013, 패치 파일, 사용자 프로필과 실제 설치 위치에는 접근하지 마세요.
4. 필요하다면 SETUP.md를 따라 새 임시 BottleShip checkout을 만드세요. 기존 BottleShip checkout이나 기존 누적 패치를 변경하지 마세요.
5. 이 조사 과정에서는 원격 저장소에 push하거나 PR을 만들지 마세요.
6. 코드 변경이 필요하면 새 clone 안에서만 작업하고, 우선 재현 테스트와 근거를 작성해 주세요. 원래 프로젝트의 코드와 NEXT_TASK.md는 수정하지 마세요.
7. 격리 clone 안에 research/phase4.25-overlay-findings.md 보고서를 작성해 주세요. 재현 명령, 시작 커밋, OS·브라우저·도구 버전, 관찰한 목록과 결과, 성공·실패·미확인 구분, SHA-256과 한계를 포함해 주세요.
8. git diff --check를 실행하고 변경 파일 목록을 보고해 주세요. 확인하지 않은 원인을 사실로 단정하지 마세요.
9. 변경이 있으면 격리 clone 안에서만 커밋하고, 원래 프로젝트에는 자동 복사·병합하지 마세요. 증분 diff도 별도로 제공해 주세요.

최종 결과에 격리 clone 경로, 시작 및 결과 커밋 ID, 보고서 경로, 변경 파일, 테스트 결과와 간단한 결론을 포함해 주세요. 제안된 개선은 별도 diff로 제시하고 자동 적용하지 마세요.
