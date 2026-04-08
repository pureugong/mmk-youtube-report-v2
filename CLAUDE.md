# 증시 유튜브 요약 자동화

한국 증시 관련 유튜브 채널에서 특정 콘텐츠의 새 영상을 자동 감지하여, 자막 기반 요약을 생성하고 Slack 알림 + Notion DB에 저장하는 시스템.

## 대상 채널 및 콘텐츠

| 채널 | 콘텐츠 | 키워드 |
|------|--------|--------|
| 한경글로벌마켓 | 빈난새의 개장전요것만 | `개장전요것만` |
| 한경글로벌마켓 | 김현석의 월스트리트나우 | `월스트리트나우` |
| 한국경제TV | 당잠사 | `당잠사` |
| 증시각도기TV | 증시각도기 | `증시각도기`, `곽상준`, `한국장전`, `한국시황`, `미국시황` |

## 프로젝트 구조

```
config.yaml                          — 채널/필터/Slack/Notion 설정
requirements.txt                     — Python 의존성 (pyyaml)
src/
  __init__.py
  models.py                          — VideoInfo 데이터 모델
  fetch_videos.py                    — YouTube RSS 피드에서 최근 영상 가져오기
  filter_videos.py                   — 제목 키워드로 관심 콘텐츠 필터링
  get_transcript.py                  — mmk CLI로 한국어 자막 추출
.claude/
  settings.json                      — Claude Code 설정 (권한, SessionStart 훅)
  scripts/setup.sh                   — 원격 환경에서 mmk CLI 자동 설치
  skills/check-new-videos/SKILL.md   — 새 영상 확인 + 요약 스킬
  skills/setup-notion-db/SKILL.md    — Notion DB 초기 설정 스킬
```

## 스킬 사용법

### 초기 설정 (최초 1회)
```
/setup-notion-db
```
Notion 데이터베이스를 생성하고 config.yaml에 DB ID를 저장합니다.

### 새 영상 확인 및 요약
```
/check-new-videos
```
1. RSS 피드에서 새 영상 감지 + 키워드 필터링
2. Notion DB에서 중복 체크 (완료 건너뛰기, 스킵/실패 재시도)
3. mmk CLI로 자막 추출 (실패 시 30초 간격 최대 3회 시도)
4. 자막 기반 한국어 요약 생성
5. Slack 알림 + Notion 저장

### 예약 실행 (Claude Code Web Scheduled Prompt)

Claude Code Web에서 예약 프롬프트를 등록하여 자동 실행합니다. 예약 프롬프트 예시:

```
config.yaml을 읽고, 아래 순서로 증시 유튜브 새 영상을 확인하고 요약해줘:

1. python -m src.filter_videos 실행하여 관심 콘텐츠 매칭 영상 목록 가져오기
2. Notion DB(database_id: <config.yaml의 notion.database_id>)를 조회하여 각 Video ID의 Status 확인:
   - Status "완료"인 영상은 건너뛰기
   - Status "스킵"/"실패"인 영상은 자막 재시도 대상으로 포함
3. 미처리 영상 + 재시도 대상에 대해 python -m src.get_transcript <video_id>로 자막 추출
   - 자막이 없으면 30초 후 재시도 (최대 2회 재시도, 총 3회 시도)
   - 3회 시도 후에도 없으면 Status "스킵"으로 처리
4. 자막을 한국어로 요약 (핵심요약 3-5개, 주요종목/이슈, 투자시사점)
5. Slack 채널 <config.yaml의 slack.channel_id>에 요약 전송
6. Notion DB에 페이지 생성(신규) 또는 업데이트(재시도 성공 시):
   속성: Title, Video ID, Channel, Content Label, Published, URL, Status, Processed At
   요약은 페이지 본문에 작성
7. 새 영상이 없으면 "새 영상 없음"으로 간단히 보고
```

## 개발 환경

- Python 3.11+
- 의존성: `pip install -r requirements.txt`
- mmk CLI: 자막 추출에 사용 (`npm install -g @magic-meal-kits/cli`)
- mmk CLI는 SessionStart 훅(`.claude/scripts/setup.sh`)으로 원격 환경에서 자동 설치됨
- 환경변수 필요: `MMK_SERVER`, `MMK_TOKEN`

## mmk CLI 사용 범위

- mmk CLI는 **YouTube 자막 추출 전용**으로만 사용 (`python -m src.get_transcript <video_id>`)
- Notion 연동은 Notion MCP 도구를 사용 (mmk notion 명령어 사용 금지)
- Slack 연동은 Slack MCP 도구를 사용

## 주의사항

- YouTube RSS 피드는 채널당 최근 15개 영상만 제공
- mmk CLI를 통한 자막 추출은 영상당 약 5-15초 소요
- 자동 생성 자막(ko)을 사용하므로 일부 오탈자가 있을 수 있음
- 자동 생성 자막은 영상 게시 후 생성까지 30분~2시간 소요. "스킵" 영상은 다음 실행 시 재시도됨
- 증시각도기TV 채널은 LIVE, 복습용 키워드가 포함된 영상을 제외 (exclude_keywords)
