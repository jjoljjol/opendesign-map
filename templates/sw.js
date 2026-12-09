/* OpenDesign Map — 서비스 워커
 *
 * 캐시 이름은 `opendesign-map-vN` 규칙이다. templates/ 의 HTML·CSS·JS 를 고치거나
 * vendor/leaflet 자산을 바꾸면 **반드시 N 을 올린다** (README "서비스 워커 캐시" 참고).
 * 올리지 않으면 이미 방문한 사용자는 옛 화면을 계속 본다.
 */
const CACHE_NAME = 'opendesign-map-v3';

// 앱 셸 — 오프라인에서도 화면이 뜨는 최소 집합 (지도 타일·폰트는 네트워크 필요)
const APP_SHELL = [
  './',
  './index.html',
  './manifest.json',
  './vendor/leaflet/leaflet.css',
  './vendor/leaflet/leaflet.js',
  './vendor/leaflet/images/marker-icon.png',
  './vendor/leaflet/images/marker-icon-2x.png',
  './vendor/leaflet/images/marker-shadow.png',
  './vendor/leaflet/images/layers.png',
  './vendor/leaflet/images/layers-2x.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);

  // 페이지 이동은 네트워크 우선 — 새 빌드가 바로 반영된다. 오프라인이면 캐시된 셸.
  if (request.mode === 'navigate') {
    event.respondWith(
      fetch(request)
        .then((response) => {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put('./index.html', copy));
          return response;
        })
        .catch(() => caches.match('./index.html'))
    );
    return;
  }

  // 외부 요청(지도 타일·폰트·인스타그램)은 가로채지 않는다.
  if (url.origin !== self.location.origin) return;

  // 같은 출처 정적 자산 — 캐시 우선 + 백그라운드 갱신
  event.respondWith(
    caches.match(request).then((cached) => {
      const network = fetch(request).then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
        }
        return response;
      });
      return cached || network;
    })
  );
});
