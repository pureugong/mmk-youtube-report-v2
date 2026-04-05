---
name: setup-notion-db
description: 증시 유튜브 요약 저장을 위한 Notion 데이터베이스를 초기 생성
---

# Notion 데이터베이스 초기 설정

이 스킬은 증시 유튜브 요약을 저장할 Notion 데이터베이스를 생성합니다. 최초 1회만 실행하면 됩니다.

## 실행 절차

### 1단계: 설정 확인

`config.yaml`에서 `notion.parent_page_id`를 확인합니다.
- 비어있으면 사용자에게 Notion 상위 페이지 ID를 요청합니다.

### 2단계: 데이터베이스 생성

Notion MCP 도구를 사용하여 아래 스키마로 데이터베이스를 생성합니다:

**데이터베이스 이름**: `증시 유튜브 요약`

**속성 (Properties)**:
| 속성명 | 타입 | 설명 |
|--------|------|------|
| Title | title | 영상 제목 |
| Video ID | rich_text | YouTube 영상 ID (중복 체크 키) |
| Channel | select | 채널명 — 옵션: 한경글로벌마켓, 한국경제TV, 증시각도기TV |
| Content Label | select | 콘텐츠명 — 옵션: 빈난새의 개장전요것만, 김현석의 월스트리트나우, 당잠사, 증시각도기 |
| Published | date | 영상 게시일 |
| URL | url | YouTube 영상 링크 |
| Status | select | 처리 상태 — 옵션: 완료, 실패, 스킵 |
| Processed At | date | 처리 시각 |

**참고**: 요약 내용은 페이지 본문(body)에 작성합니다 (rich_text 속성은 2000자 제한).

### 3단계: config.yaml 업데이트

생성된 데이터베이스 ID를 `config.yaml`의 `notion.database_id`에 저장합니다.

```bash
# config.yaml의 notion.database_id 값을 업데이트
```

### 완료 후

- 생성된 Notion 데이터베이스 URL을 사용자에게 공유합니다
- config.yaml이 업데이트되었는지 확인합니다
