# APT41 TOUGHPROGRESS 모의 메일 화면

## 개요

APT41 TOUGHPROGRESS 사례를 참고한 CHEIRON BAS 프로젝트의 초기 접근 단계에서 사용하는 모의 메일 화면이다. 기존 프로젝트 문서에서는 이 단계를 MITRE ATT&CK T1566.002(Spearphishing Link)와 연결하였다.

HTML과 CSS로 발신자, 수신자, 제목, 본문을 표시하고, 첨부 파일과 연결된 다운로드 UI를 제공한다. 실제 이메일 발송 기능은 포함하지 않는다.

## 파일 구성

| 파일 | 역할 |
| --- | --- |
| `index.html` | 모의 메일 화면과 다운로드 UI |
| `style.css` | 메일 화면의 스타일 |
| `files/출경세관신고목록.zip` | 화면에 연결된 실습용 첨부 파일 |

시나리오의 검증 범위와 로그 해석 기준은 [프로젝트 개요](../../docs/project-overview.md)에 정리하였다.
