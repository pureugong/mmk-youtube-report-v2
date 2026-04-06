# 증시 유튜브 요약 자동화

한국 증시 관련 유튜브 채널에서 특정 콘텐츠의 새 영상을 자동 감지하여, 자막 기반 요약을 생성하고 Slack 알림 + Notion DB에 저장하는 시스템.

## 대상 채널 및 콘텐츠

| 채널 | 콘텐츠 | 키워드 |
|------|--------|--------|
| 한경글로벌마켓 | 빈난새의 개장전요것만 | `개장전요것만` |
| 한경글로벌마켓 | 김현석의 월스트리트나우 | `월스트리트나우` |
| 한국경제TV | 당잠사 | `당잠사` |
| 증시각도기TV | 증시각도기 | `증시각도기`, `곽상준` |

## 프로젝트 구조

- `config.yaml` — 채널/필터/Slack/Notion 설정
- `src/fetch_videos.py` — YouTube RSS 피드에서 최근 영상 목록 가져오기
- `src/filter_videos.py` — 제목 키워드로 관심 콘텐츠 필터링
- `src/get_transcript.py` — yt-dlp로 한국어 자막 추출
- `src/models.py` — VideoInfo 데이터 모델
- `.claude/skills/check-new-videos/SKILL.md` — 새 영상 확인 + 요약 스킬
- `.claude/skills/setup-notion-db/SKILL.md` — Notion DB 초기 설정 스킬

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
1. RSS 피드에서 새 영상 감지
2. Notion DB에서 중복 체크
3. 자막 추출 및 요약 생성
4. Slack 알림 + Notion 저장

## 개발 환경

- Python 3.11+
- 의존성: `pip install -r requirements.txt`
- yt-dlp: 자막 다운로드 시 `--no-check-certificates` 플래그 필요 (cloud 환경)
- yt-dlp는 SessionStart 훅(`.claude/scripts/setup.sh`)으로 원격 환경에서 자동 설치됨

## 주의사항

- YouTube RSS 피드는 채널당 최근 15개 영상만 제공
- yt-dlp를 통한 자막 추출은 영상당 약 10-30초 소요
- 자동 생성 자막(ko)을 사용하므로 일부 오탈자가 있을 수 있음
- 자동 생성 자막은 영상 게시 후 생성까지 30분~2시간 소요. "스킵" 영상은 다음 실행 시 재시도됨
- get_transcript.py는 수동 자막(`--write-sub`)과 자동 자막(`--write-auto-sub`) 모두 시도함
