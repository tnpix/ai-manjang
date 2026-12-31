# AI 만장일치

AI마다 추천이 다를 때, 모두가 똑같이 꼽은 곳과 한 곳만 꼽은 곳을 나눠 보여 줍니다.
GenRank.com 개발·영상 공모전 2027 개발 트랙 출품작.

출처: GenRank.com

## 실행
`GENRANK_API_KEY=... python3 build.py` 를 실행하면 `site/` 에 정적 사이트가 만들어집니다.
GitHub에서는 저장소 Secret `GENRANK_API_KEY` 를 넣고 Pages 소스를 GitHub Actions로 두면 매주 자동 갱신됩니다.

## 사용한 API
- GET /api/v2/categories
- GET /api/v2/categories/{key}/matrix

## 계산 방법
점수에 반영되는 AI(role=scored) 중 한 곳을 빼고 모두가 한 번 이상 말하면 '거의 모두', 한 AI만 20% 이상 말하면 '한 곳만'으로 봅니다.

## AI 도구 사용
Claude(Anthropic)가 기획안과 코드를 만들었고, 참가자가 검토·등록·제출합니다.
