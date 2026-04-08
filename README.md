# mmk-youtube-report-v2

한국 증시 관련 유튜브 채널에서 특정 콘텐츠의 새 영상을 자동 감지하여, 자막 기반 요약을 생성하고 Slack 알림 + Notion DB에 저장하는 시스템.

**Claude Code Web**의 예약 실행(Scheduled Prompt) 기능과 스킬 시스템을 활용하여 완전 자동화됩니다.

## 동작 흐름

```
[YouTube RSS Feed] → 영상 감지 → 키워드 필터링 → Notion 중복 체크
       ↓
[mmk CLI] → 자막 추출 → AI 요약 생성
       ↓
[Slack 알림] + [Notion DB 저장]
```

## 대상 채널 및 콘텐츠

| 채널 | 콘텐츠 | 키워드 |
|------|--------|--------|
| 한경글로벌마켓 | 빈난새의 개장전요것만 | `개장전요것만` |
| 한경글로벌마켓 | 김현석의 월스트리트나우 | `월스트리트나우` |
| 한국경제TV | 당잠사 | `당잠사` |
| 증시각도기TV | 증시각도기 | `증시각도기`, `곽상준`, `한국장전`, `한국시황`, `미국시황` |

## 프로젝트 구조

```
mmk-youtube-report-v2/
├── config.yaml                          # 채널/필터/Slack/Notion 설정
├── requirements.txt                     # Python 의존성 (pyyaml)
├── src/
│   ├── __init__.py
│   ├── models.py                        # VideoInfo 데이터 모델
│   ├── fetch_videos.py                  # YouTube RSS 피드에서 최근 영상 가져오기
│   ├── filter_videos.py                 # 제목 키워드로 관심 콘텐츠 필터링
│   └── get_transcript.py                # mmk CLI로 한국어 자막 추출
├── .claude/
│   ├── settings.json                    # Claude Code 설정 (권한, 훅)
│   ├── scripts/
│   │   └── setup.sh                     # SessionStart 훅 — 원격 환경에서 mmk CLI 자동 설치
│   └── skills/
│       ├── check-new-videos/SKILL.md    # 새 영상 확인 + 요약 스킬
│       └── setup-notion-db/SKILL.md     # Notion DB 초기 설정 스킬
├── CLAUDE.md                            # Claude Code 프로젝트 지침
└── README.md
```

## 설정 방법

### 1. 환경 준비

```bash
# Python 의존성 설치
pip install -r requirements.txt

# mmk CLI 설치 (자막 추출용)
npm install -g @magic-meal-kits/cli
```

### 2. 환경변수

| 변수명 | 설명 |
|--------|------|
| `MMK_SERVER` | mmk CLI 서버 주소 |
| `MMK_TOKEN` | mmk CLI 인증 토큰 |

### 3. config.yaml 설정

```yaml
channels:
  - name: "채널명"
    channel_id: "UC_YOUR_CHANNEL_ID"
    content_filters:
      - keyword: "키워드"
        label: "콘텐츠 라벨"

slack:
  channel_id: "YOUR_SLACK_CHANNEL_ID"

notion:
  database_id: "your_notion_database_id"
  parent_page_id: "your_notion_parent_page_id"
```

### 4. Notion DB 초기 설정 (최초 1회)

Claude Code에서 `/setup-notion-db` 스킬을 실행하면 아래 스키마로 DB가 생성됩니다:

| 속성명 | 타입 | 설명 |
|--------|------|------|
| Title | title | 영상 제목 |
| Video ID | rich_text | YouTube 영상 ID (중복 체크 키) |
| Channel | select | 채널명 |
| Content Label | select | 콘텐츠 라벨 |
| Published | date | 영상 게시일 |
| URL | url | YouTube 영상 링크 |
| Status | select | 처리 상태 (완료/실패/스킵) |
| Processed At | date | 처리 시각 |

## 사용법

### 수동 실행 (Claude Code 스킬)

```
/check-new-videos
```

### 자동 실행 (Claude Code Web 예약 프롬프트)

Claude Code Web의 **Scheduled Prompt** 기능을 사용하여 정기적으로 실행합니다.

**설정 방법:**
1. [claude.ai/code](https://claude.ai/code)에서 프로젝트를 열기
2. 예약 프롬프트(Scheduled Prompt) 설정으로 이동
3. 실행 주기 설정 (예: 매일 오전 8시, 매일 오후 6시 등)
4. 아래 프롬프트를 등록

**예약 프롬프트:**

```
config.yaml을 읽고, 아래 순서로 증시 유튜브 새 영상을 확인하고 요약해줘:

1. python -m src.filter_videos 실행하여 관심 콘텐츠 매칭 영상 목록 가져오기
2. Notion DB(database_id: your_notion_database_id)를 조회하여 각 Video ID의 Status 확인:
   - Status "완료"인 영상은 건너뛰기
   - Status "스킵"/"실패"인 영상은 자막 재시도 대상으로 포함
3. 미처리 영상 + 재시도 대상에 대해 python -m src.get_transcript <video_id>로 자막 추출
   - 자막이 없으면 30초 후 재시도 (최대 2회 재시도, 총 3회 시도)
   - 3회 시도 후에도 없으면 Status "스킵"으로 처리
4. 자막을 한국어로 요약 (핵심요약 3-5개, 주요종목/이슈, 투자시사점)
5. Slack 채널 YOUR_SLACK_CHANNEL_ID에 요약 전송
6. Notion DB에 페이지 생성(신규) 또는 업데이트(재시도 성공 시):
   속성: Title, Video ID, Channel, Content Label, Published, URL, Status, Processed At
   요약은 페이지 본문에 작성
7. 새 영상이 없으면 "새 영상 없음"으로 간단히 보고
```

> **참고:** 실제 사용 시 `your_notion_database_id`와 `YOUR_SLACK_CHANNEL_ID`를 본인의 값으로 교체하세요. 이 프롬프트는 `config.yaml`을 먼저 읽으므로 설정 파일에 올바른 ID가 있으면 됩니다.

## 핵심 모듈 설명

### `src/fetch_videos.py`
YouTube RSS 피드(`https://www.youtube.com/feeds/videos.xml?channel_id=...`)에서 채널별 최근 15개 영상을 가져옵니다.

### `src/filter_videos.py`
`config.yaml`의 `content_filters` 키워드와 영상 제목을 매칭하여 관심 콘텐츠만 필터링합니다. `exclude_keywords`로 LIVE, 복습용 등 제외 가능.

### `src/get_transcript.py`
mmk CLI를 통해 YouTube 영상의 한국어 자동 생성 자막을 텍스트로 추출합니다.

### `src/models.py`
`VideoInfo` dataclass — 영상 메타데이터(video_id, title, channel_name, content_label, published, url, transcript)를 담는 모델.

## MCP 도구 연동

이 프로젝트는 Claude Code의 MCP(Model Context Protocol) 서버를 통해 외부 서비스와 연동합니다:

| 서비스 | 용도 | MCP 서버 |
|--------|------|----------|
| Notion | DB 조회/저장 | Notion MCP |
| Slack | 요약 알림 전송 | Slack MCP |

> mmk CLI는 YouTube 자막 추출 전용입니다. Notion/Slack 연동에 mmk를 사용하지 않습니다.

## 주의사항

- YouTube RSS 피드는 채널당 최근 15개 영상만 제공
- mmk CLI를 통한 자막 추출은 영상당 약 5-15초 소요
- 자동 생성 자막(ko)을 사용하므로 일부 오탈자가 있을 수 있음
- 자동 생성 자막은 영상 게시 후 생성까지 30분~2시간 소요
- "스킵" 상태 영상은 다음 실행 시 자막 재시도됨
