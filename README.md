# Odds AI V17 Stable Live

## 방향
지금까지 대화에서 나온 문제를 반영해서 Playwright를 제거하고 Render에서 안정적인 구조로 다시 설계한 버전입니다.

## 핵심 변경
- Playwright 제거
- requests Session 기반 수집
- 숨겨진 JSON 데이터 추출
- HTML 내 API/XHR URL 자동 탐색
- API/JSON 우선, 실패 시 HTML 파싱
- 축구는 Liveman 보조 수집 추가
- BMBets 종목별 URL 유지
- 실시간 수집 실패 시 백업 모델 자동 표시

## 종목별 URL
- 축구: https://www.bmbets.com/matches/football/
- 야구: https://www.bmbets.com/matches/baseball
- 농구: https://www.bmbets.com/matches/basketball
- 배구: https://www.bmbets.com/matches/volleyball
- 하키: https://www.bmbets.com/matches/ice-hockey
- 미식축구: https://www.bmbets.com/matches/american-football/

## 유지 기능
- 2폴더 6개 조합
- 안전형 2개 / 평균형 2개 / 도전형 2개
- 같은 경기 중복 제거
- 국가/국기 표시
- 경기 시간 표시
- 최고배당 ⭐
- 60초 자동 갱신
- MLB/KBO/NPB/NBA/NHL 백업 모델

## Render 설정
Build Command:
pip install -r requirements.txt

Start Command:
gunicorn app:app

## 환경변수
AUTO_REFRESH_SECONDS=60
BEBET_ENABLED=1
LIVEMAN_ENABLED=1
