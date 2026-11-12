# Bootstrap 소스 복구 및 재패키징

2026-11-10 성공 실행 후 남아 있던 infrastructure_root에서 실행 진입점 __main__.py를 복구했다.
당시 참조 manifest 1,312개 항목의 SHA-256이 모두 일치함을 확인했다.
기존 원본 제작 스크립트를 발견한 것은 아니며, build_package.py는 새로 작성한 재패키징 도구다.

## 패키지 생성

```cmd
py -3.12 scenario-bootstrap\build_package.py --reference-root "검증된_기존_패키지_압축해제_폴더"
```

참조 폴더는 package_manifest.json, bas/, phishing-web/, calendar_api/를 포함해야 한다.
TEMP 폴더는 영구 저장소가 아니므로 원본 패키지와 제작 입력은 담당자가 별도로 보관해야 한다.
참조 manifest의 모든 파일 크기와 해시를 먼저 확인한다.
다른 담당자의 코드와 의존성은 검증된 참조 파일을 유지한다.
문다슬 담당 6개 파일만 cheiron-procedures/runtime/의 현재 파일로 교체한다.
진입점은 scenario-bootstrap/__main__.py를 사용한다.
다른 담당자 소스 변경까지 자동 반영하는 전체 신규 빌더는 아니다.

결과: dist/scenario_bootstrap_v0.3.pyz 및 .pyz.sha256.
manifest를 재생성하고 ZIP CRC, 전체 항목 해시 및 Python 진입점/실행 코드 문법을 검사한다.
이 명령은 서버를 켜거나 BAS를 실행하지 않는다.
CALENDAR_API_TOKEN은 빌드 인자가 아니며 실제 실행 시 전달한다.
결과 파일은 기본적으로 Git에서 제외하고, 검증 후 배포 방식을 팀에서 정한다.

## 재검증

기존 v0.2 파일이나 CHEIRON 첨부물을 자동 교체하지 않는다.
새 v0.3은 별도 테스트 Inspection에 등록해 Bootstrap부터 최종 검증까지 실행한다.
새 전체 패키지 SHA-256이 필요하면 생성된 .sha256 값을 사용한다.
웹사이트 배포 ZIP의 해시와 Bootstrap 전체 패키지 해시는 서로 다르다.

기존 패키지와 현재 runtime의 zip_validate_extract.py는 scenario_started.json 갱신 정책이 다르다.
기존 패키지는 해당 파일이 없을 때만 생성했고 현재 runtime은 다운로드 시각으로 갱신한다.
재패키징은 이 차이를 숨기지 않고 현재 canonical runtime을 반영한다.
따라서 새 패키지의 CHEIRON 전체 실행 성공을 빌드 성공만으로 주장하지 않는다.
