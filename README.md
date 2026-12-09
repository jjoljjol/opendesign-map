# OpenDesign Map

치앙마이·방콕 라이빙 디자인·공방 지도 (@jjol_jjoli). 정적 PWA.

- 라이브: https://opendesign-map.pages.dev
- 이전 호스팅: Cloudflare Pages (단일 HTML 파일)
- 브랜드: AIorSI / 계정 jjoljjol

## 현재 상태

라이브 사이트는 동작한다. 하지만 소스는 **HTML 한 파일(약 328KB)에 데이터·스타일·스크립트가 모두 박혀 있는 형태**다.
그래서 갱신 비용이 크고, 마지막 데이터 갱신은 2026-10-06이다.

이 레포는 그 앱을 정식 구조로 다시 세우는 작업장이다.

## 구조 (목표)

```
data/spots.json        # 스팟 데이터 (지금은 HTML 안에 박혀 있음)
data/airports.json     # 도시 앵커(공항) 정보
templates/             # 화면 (index.html · app.js · styles.css · manifest · sw.js)
scripts/               # 수집·검증·빌드 스크립트
.github/workflows/     # gitleaks · 배포
```

## 규칙

- 비밀값(키·토큰)은 레포·이슈·로그에 남기지 않는다.
- `main` 직접 push 금지. 브랜치 → PR → 리뷰어 머지.
- 실명·개인 메일 금지. `AIorSI` / `jjoljjol` 만 사용.

## 작업 계획

[`docs/PLAN.md`](docs/PLAN.md)
