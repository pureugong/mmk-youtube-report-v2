---
name: check-new-videos
description: 한국 증시 유튜브 채널에서 새 영상을 감지하고 자막을 가져와 요약 후 Slack/Notion에 저장
---

# 새 영상 확인 및 요약 파이프라인

이 스킬은 한국 증시 유튜브 채널에서 새 영상을 감지하여 자막 기반 요약을 생성하고, Slack 알림 + Notion DB 저장을 수행합니다.

## 실행 절차

### 1단계: 새 영상 감지 및 필터링

프로젝트 루트에서 아래 명령을 실행하여 관심 콘텐츠와 매칭되는 최신 영상 목록을 가져옵니다:

```bash
python -m src.filter_videos
```

출력은 JSON 배열로, 각 항목에 `video_id`, `title`, `channel`, `label`, `published`, `url` 이 포함됩니다.

### 2단계: 중복 체크 (Notion DB 조회)

`config.yaml`에서 `notion.database_id`를 읽습니다.

Notion MCP 도구를 사용하여 기존 DB에서 이미 처리된 영상인지 확인합니다:
- Notion DB를 조회하여 `Video ID` 속성에 해당 video_id가 이미 있는지 확인
- 이미 존재하는 video_id는 건너뜁니다

### 3단계: 자막 추출

미처리된 각 영상에 대해 자막을 가져옵니다:

```bash
python -m src.get_transcript <video_id>
```

출력은 JSON으로 `transcript_length`와 `preview` 또는 `transcript: null`을 포함합니다.
자막이 없는 영상은 건너뜁니다.

### 4단계: 요약 생성

가져온 자막 전문을 읽고, 아래 형식으로 한국어 요약을 생성합니다:

**요약 형식:**
```
📊 [채널명] 콘텐츠라벨
━━━━━━━━━━━━━━━━━━━

📌 핵심 요약 (3-5개 bullet point)
• 포인트 1
• 포인트 2
• 포인트 3

📈 주요 종목/이슈
• 종목1: 설명
• 종목2: 설명

💡 투자 시사점
• 시사점 1
• 시사점 2

🔗 영상: <youtube_url>
⏰ 게시: <published_date_KST>
```

`published` 값은 UTC(+00:00)로 제공되므로, 표시할 때 KST(+9시간)로 변환합니다.
예: `2026-04-05T21:32:40+00:00` → `2026-04-06 06:32 (KST)`

### 5단계: Slack 알림

`config.yaml`에서 `slack.channel`을 읽고, Slack MCP 도구를 사용하여 위 요약을 전송합니다.

### 6단계: Notion DB 저장

Notion MCP 도구를 사용하여 아래 속성으로 페이지를 생성합니다:
- **Title**: 영상 제목
- **Video ID**: YouTube 영상 ID
- **Channel**: 채널명 (select)
- **Content Label**: 콘텐츠 라벨 (select)
- **Published**: 영상 게시일 (date)
- **URL**: YouTube 영상 링크 (url)
- **Status**: 처리 상태 (select: 완료/실패/스킵)
- **Processed At**: 현재 시각 (date)

**요약 내용은 페이지 본문(body)에 작성합니다** (rich_text 속성은 2000자 제한이 있으므로).
자막을 가져올 수 없는 경우 Status를 "스킵"으로 설정합니다.

### 완료 후

처리 결과를 요약하여 보고합니다:
- 새로 처리한 영상 수
- 건너뛴 영상 수 (중복 또는 자막 없음)
- 오류가 있었다면 해당 내용
