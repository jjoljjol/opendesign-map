# 워크플로 초안 — `.github/workflows/` 에 옮겨 넣을 파일

이 폴더의 YAML 은 **아직 활성화되지 않은 초안**이다. 파티글 GitHub App 토큰은
워크플로 파일 push 권한이 없어서, 리뷰어(버피)나 저장소 소유자가 직접 옮겨야 한다.

| 파일 | 옮길 위치 | 역할 |
|---|---|---|
| `gitleaks.yml` | `.github/workflows/gitleaks.yml` | PR·main push 마다 비밀값 검사 (`secret-scan`) |
| `deploy-pages.yml` | `.github/workflows/deploy-pages.yml` | `main` 머지 시 pytest → build → GitHub Pages 배포, `workflow_dispatch` 수동 실행 지원 |

## 옮기는 방법

```bash
mkdir -p .github/workflows
cp docs/workflows-ready/gitleaks.yml docs/workflows-ready/deploy-pages.yml .github/workflows/
git add .github/workflows && git commit -m "ci: gitleaks 비밀값 검사 · Pages 배포 워크플로 추가" && git push
```

## 배포 워크플로를 켜기 전에 (Phase 3)

1. 저장소 **Settings → Pages → Build and deployment → Source** 를 **GitHub Actions** 로 바꾼다.
   (Branch 배포가 아니라 artifact 배포를 쓴다. `dist/` 는 커밋하지 않는다.)
2. 첫 실행 뒤 `https://jjoljjol.github.io/opendesign-map/` 가 뜨는지 확인한다.
3. 그때까지 기존 `https://opendesign-map.pages.dev` 는 그대로 둔다.

워크플로는 `dist/` 를 artifact 로 올리므로, `vendor/leaflet/` 상대경로와
`manifest.json` 상대경로가 하위 경로(`/opendesign-map/`)에서 그대로 동작한다.
