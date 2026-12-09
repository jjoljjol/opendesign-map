    /* == DB_INJECTION_START == */
    const DB = {{DB_JSON}};
    /* == DB_INJECTION_END == */

    // State Variables
    let currentTheme = "linear_dark";
    let currentCity = "chiangmai";
    let currentCategory = "all";
    let searchQuery = "";      // 정규화한 검색어 (소문자·공백 제거)
    let searchQueryRaw = "";   // 입력창에 보이는 원문 검색어
    let map = null;
    let markersLayer = null;
    let currentTileLayer = null;
    let isMobileDrawerOpen = false;

    // 100% Free Public Keyless Tile Config (Esri ArcGIS & OpenStreetMap - 0% Watermark)
    const THEME_TILES = {
      linear_dark: {
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
        options: { maxZoom: 16, attribution: 'Tiles &copy; Esri' }
      },
      doodle_sketch: {
        // CARTO 베이스맵이 API 키를 요구하게 되어, 키가 필요 없는 OSM 표준 타일을 쓴다.
        url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
        options: { maxZoom: 19, attribution: '&copy; OpenStreetMap contributors' }
      },
      ink_brush: {
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}',
        options: { maxZoom: 16, attribution: 'Tiles &copy; Esri' }
      },
      kinfolk_earth: {
        url: 'https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}',
        options: { maxZoom: 16, attribution: 'Tiles &copy; Esri' }
      }
    };

    // ---- Phase 4: 카테고리 그룹 (data/categories.json) ----
    // category 키 21종 → 그룹 10종. pill 은 이 매핑에서 생성한다.
    const GROUP_BY_KEY = {};
    const GROUP_OF_CATEGORY = {};
    (DB.categories || []).forEach(g => {
      GROUP_BY_KEY[g.group] = g;
      (g.keys || []).forEach(k => { GROUP_OF_CATEGORY[k] = g; });
    });
    function groupMatches(groupKey, spot) {
      const g = GROUP_BY_KEY[groupKey];
      return g ? (g.keys || []).includes(spot.category) : spot.category === groupKey;
    }

    // ---- Phase 4: 문화행사 상태 (verification_status → status) ----
    const STATUS_LABEL = { live: '운영 중', upcoming: '개최 예정', unverified: '일정 미확인', expired: '종료' };
    const STATUS_CLASS = { live: 'st-live', upcoming: 'st-upcoming', unverified: 'st-unverified', expired: 'st-expired' };

    // ---- Phase 4: 도시 배지 (검색 결과 카드용) ----
    const CITY_BADGE = { chiangmai: '🌿 치앙마이', bangkok: '🏙️ 방콕', chuncheon: '🇰🇷 춘천' };
    const CITY_NAME_KO = { chiangmai: '치앙마이', bangkok: '방콕', chuncheon: '춘천' };
    const CITY_NAME_EN = { chiangmai: 'chiang mai', bangkok: 'bangkok', chuncheon: 'chuncheon' };

    // ---- Phase 4: 즐겨찾기 (localStorage 만 사용) ----
    const FAVORITES_KEY = 'opendesign-map:favorites:v1';
    let favorites = new Set();
    let favoritesAvailable = true;
    function loadFavorites() {
      try {
        const raw = localStorage.getItem(FAVORITES_KEY);
        if (!raw) return;
        const arr = JSON.parse(raw);
        if (Array.isArray(arr)) favorites = new Set(arr.filter(id => typeof id === 'string'));
      } catch (e) { favoritesAvailable = false; }
    }
    function saveFavorites() {
      if (!favoritesAvailable) return;
      try { localStorage.setItem(FAVORITES_KEY, JSON.stringify([...favorites])); }
      catch (e) { favoritesAvailable = false; }
    }
    function isFavorite(id) { return favorites.has(id); }
    function setFavButton(btn, fav) {
      btn.classList.toggle('fav-on', fav);
      btn.setAttribute('aria-pressed', String(fav));
      if (btn.classList.contains('fav-btn-modal')) btn.textContent = fav ? '⭐ 즐겨찾기됨' : '☆ 즐겨찾기';
      else btn.textContent = fav ? '⭐' : '☆';
    }
    function updateFavoritesPill() {
      const pill = document.getElementById('pill-favorites');
      if (!pill) return;
      const n = favorites.size;
      const countEl = pill.querySelector('.fav-count');
      if (countEl) countEl.textContent = n > 0 ? ` ${n}` : '';
      pill.classList.toggle('hidden', n === 0);
    }
    function toggleFavorite(event, id) {
      if (event) event.stopPropagation();
      if (!favoritesAvailable) return;
      const wasFav = favorites.has(id);
      if (wasFav) favorites.delete(id); else favorites.add(id);
      saveFavorites();
      // 카드·모달의 같은 id 버튼만 갱신 (목록 재렌더 없음 — 스크롤 튐 방지)
      document.querySelectorAll(`[data-fav-id="${id}"]`).forEach(btn => setFavButton(btn, !wasFav));
      updateFavoritesPill();
      if (wasFav && currentCategory === 'favorites') {
        const card = document.getElementById(`card-${id}`);
        if (card) card.remove();
        if (favorites.size === 0) {
          currentCategory = 'all';
          document.querySelectorAll('.cat-pill').forEach(p => p.classList.remove('active'));
          const allPill = document.getElementById('pill-all');
          if (allPill) allPill.classList.add('active');
          renderAll();
        } else {
          updateSearchMeta();
        }
        closeModal();
      }
    }

    // ---- Phase 4: 토스트 ----
    let toastTimer = null;
    function showToast(msg) {
      const el = document.getElementById('toast');
      if (!el) return;
      el.textContent = msg;
      el.classList.add('show');
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => el.classList.remove('show'), 2500);
    }

    // ---- Phase 4: 검색 정규화 + 대상 필드 ----
    function normalizeText(s) {
      return (s || '').toLowerCase().replace(/\s+/g, '');
    }
    function stripEmoji(s) {
      return (s || '').replace(/^[^\w가-힣]+/u, '').trim();
    }
    function matchesSearch(spot, q) {
      const parts = [
        spot.name_kr, spot.name_en, spot.district,
        ...(spot.tags || []),
        stripEmoji(spot.category_label || ''),
        spot.highlight_kr, spot.signature_item, spot.organizer,
        spot.google_maps_query,
        CITY_NAME_KO[spot.city], CITY_NAME_EN[spot.city],
        spot.area || ''
      ];
      return normalizeText(parts.filter(Boolean).join(' ')).includes(q);
    }

    // ---- Phase 4: URL 쿼리 (?q= · ?spot=) — history.replaceState 만 사용 ----
    function updateUrlParams() {
      const params = new URLSearchParams(location.search);
      if (searchQueryRaw.trim()) params.set('q', searchQueryRaw.trim());
      else params.delete('q');
      const qs = params.toString();
      history.replaceState(null, '', qs ? `?${qs}` : location.pathname);
    }
    function spotById(id) {
      return (DB.spots || []).find(s => s.id === id) || null;
    }
    function openSpotById(id) {
      const spot = spotById(id);
      if (!spot) {
        showToast('찾을 수 없는 스팟입니다.');
        return false;
      }
      if (spot.city !== currentCity) switchCity(spot.city);
      else renderAll();
      selectSpot(spot);
      if (map) map.flyTo([spot.lat, spot.lng], 15, { duration: 0.8 });
      return true;
    }
    function shareSpotUrl(spot) {
      return `${location.origin}${location.pathname}?spot=${encodeURIComponent(spot.id)}`;
    }
    function shareSpot(spot) {
      const url = shareSpotUrl(spot);
      if (navigator.share) {
        navigator.share({ title: spot.name_kr, text: `${spot.name_kr} — OpenDesign Map`, url }).catch(() => {});
        return;
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(() => {
          showToast('링크가 복사되었습니다');
        }).catch(() => { showShareUrlInput(url); });
        return;
      }
      showShareUrlInput(url);
    }
    function showShareUrlInput(url) {
      const input = document.getElementById('share-url-input');
      if (!input) return;
      input.value = url;
      input.classList.remove('hidden');
      input.focus();
      input.select();
      showToast('링크를 복사하세요');
    }

    // Mobile Drawer Toggle
    function toggleMobileDrawer() {
      const sidebar = document.getElementById('sidebar');
      const toggleText = document.getElementById('drawer-toggle-text');
      isMobileDrawerOpen = !isMobileDrawerOpen;
      if (isMobileDrawerOpen) {
        sidebar.classList.add('drawer-open');
        toggleText.innerText = '✕ 지도 보기';
      } else {
        sidebar.classList.remove('drawer-open');
        toggleText.innerText = '📋 목록 펼치기';
      }
    }

    // Set Visual Theme
    function setTheme(themeKey) {
      currentTheme = themeKey;
      document.documentElement.setAttribute('data-theme', themeKey);

      document.querySelectorAll('.theme-btn').forEach(b => b.classList.remove('active'));
      const activeBtn = {
        linear_dark: 'btn-theme-dark',
        doodle_sketch: 'btn-theme-doodle',
        ink_brush: 'btn-theme-ink',
        kinfolk_earth: 'btn-theme-earth'
      }[themeKey];
      if (activeBtn) document.getElementById(activeBtn).classList.add('active');

      const themeNames = {
        linear_dark: 'LINEAR DARK',
        doodle_sketch: 'DOODLE SKETCH',
        ink_brush: 'INK & BRUSH',
        kinfolk_earth: 'KINFOLK EARTH'
      };
      document.getElementById('theme-badge').innerText = themeNames[themeKey] || 'THEME';

      // Update Map Tiles
      if (map && currentTileLayer) {
        map.removeLayer(currentTileLayer);
        const tileConfig = THEME_TILES[themeKey] || THEME_TILES['linear_dark'];
        currentTileLayer = L.tileLayer(tileConfig.url, tileConfig.options).addTo(map);
      }

      renderAll();
      setTimeout(() => { if (map) map.invalidateSize(); }, 150);
    }

    // Initialize Map
    function initMap() {
      const airport = DB.airports[currentCity] || { lat: 18.7677, lng: 98.9640, zoom: 13, icon: '✈️' };
      const initialZoom = airport.zoom || 13;

      map = L.map('map', {
        zoomControl: false,
        attributionControl: false,
        tap: true
      }).setView([airport.lat, airport.lng], initialZoom);

      const tileConfig = THEME_TILES[currentTheme] || THEME_TILES['linear_dark'];
      currentTileLayer = L.tileLayer(tileConfig.url, tileConfig.options).addTo(map);

      L.control.zoom({ position: 'bottomright' }).addTo(map);

      markersLayer = L.layerGroup().addTo(map);

      const hubTitleEl = document.getElementById('hub-title');
      if (hubTitleEl) {
        hubTitleEl.innerText = `${airport.icon || '✈️'} ${airport.name_kr || '치앙마이 국제공항 (CNX)'}`;
      }
      renderAll();

      // Ensure proper viewport sizing on mobile
      setTimeout(() => { map.invalidateSize(); }, 300);
      window.addEventListener('resize', () => { if (map) map.invalidateSize(); });
      window.addEventListener('orientationchange', () => { setTimeout(() => { if (map) map.invalidateSize(); }, 300); });
    }

    // Switch City
    function switchCity(cityKey) {
      currentCity = cityKey;
      document.querySelectorAll('.city-btn').forEach(b => b.classList.remove('active'));
      const activeCityBtn = {
        chiangmai: 'btn-cnx',
        bangkok: 'btn-bkk',
        chuncheon: 'btn-cc'
      }[cityKey];
      if (activeCityBtn && document.getElementById(activeCityBtn)) {
        document.getElementById(activeCityBtn).classList.add('active');
      }

      const airport = DB.airports[cityKey] || { lat: 18.7677, lng: 98.9640, zoom: 13, name_kr: cityKey, desc: '', color: '#10B981', icon: '📍' };
      document.getElementById('hub-title').innerText = `${airport.icon || '📍'} ${airport.name_kr || '교통 앵커 허브'}`;
      document.getElementById('hub-desc').innerText = airport.desc || '로컬 문화 & 공방 탐방 앵커 허브';
      document.getElementById('hub-pulse').style.background = airport.color || '#10B981';

      const targetZoom = airport.zoom || (cityKey === 'chiangmai' ? 13 : 12);
      map.flyTo([airport.lat, airport.lng], targetZoom, {
        duration: 1.2,
        easeLinearity: 0.25
      });

      closeModal();
      renderAll();
      setTimeout(() => { if (map) map.invalidateSize(); }, 200);
    }

    // ---- Phase 4: 카테고리 pill 을 데이터에서 생성 ----
    // 고정 pill(전체보기·문화 캘린더·춘천 브릿지·즐겨찾기)은 HTML 에 두고,
    // 나머지 8개 그룹 pill 은 DB.categories 에서 만든다.
    function renderCategoryPills() {
      const container = document.getElementById('category-pills-generated');
      if (!container) return;
      container.innerHTML = '';
      (DB.categories || []).forEach(g => {
        if (g.group === 'cultural_event' || g.group === 'chuncheon_bridge') return; // 고정 pill 로 이미 있음
        const pill = document.createElement('div');
        pill.className = 'cat-pill';
        pill.textContent = g.label;
        pill.onclick = () => filterCategory(g.group, pill);
        container.appendChild(pill);
      });
    }

    // Filter Category
    function filterCategory(catKey, elem) {
      currentCategory = catKey;
      document.querySelectorAll('.cat-pill').forEach(p => p.classList.remove('active'));
      if (elem) elem.classList.add('active');

      // Auto switch city if category implies city
      if (catKey === 'chuncheon_bridge' && currentCity !== 'chuncheon') {
        switchCity('chuncheon');
        return;
      }

      renderAll();
    }

    // Handle Search — 도시 획단 + ?q= URL 유지
    function handleSearch() {
      const input = document.getElementById('search-input');
      searchQueryRaw = input.value;
      searchQuery = normalizeText(searchQueryRaw);
      updateSearchUI();
      updateUrlParams();
      renderAll();
    }
    function clearSearch() {
      const input = document.getElementById('search-input');
      input.value = '';
      searchQueryRaw = '';
      searchQuery = '';
      updateSearchUI();
      updateUrlParams();
      renderAll();
      input.focus();
    }
    function updateSearchUI() {
      const clearBtn = document.getElementById('search-clear');
      if (clearBtn) clearBtn.classList.toggle('hidden', !searchQueryRaw);
    }
    // 검색 결과 수 표시 (0건이면 숨기고, 빈 목록에 "검색어 지우기" 버튼을 둔다)
    function updateSearchMeta(count) {
      const el = document.getElementById('search-meta');
      if (!el) return;
      const n = (typeof count === 'number') ? count : null;
      if (searchQuery && n !== null && n > 0) {
        el.textContent = `검색 결과 ${n}곳`;
        el.classList.remove('hidden');
      } else {
        el.textContent = '';
        el.classList.add('hidden');
      }
    }

    // Render Spot List and Map Markers
    function renderAll() {
      if (!markersLayer) return;
      markersLayer.clearLayers();

      // Render Transit Hub Markers (Airports, Train Stations, Bus Terminals)
      const currentCityHub = DB.airports[currentCity] || { lat: 18.7677, lng: 98.9640, name_kr: '교통 허브', desc: '', icon: '📍' };
      const hubsToRender = currentCityHub.hubs || [{
        name_kr: currentCityHub.name_kr,
        desc: currentCityHub.desc,
        icon: currentCityHub.icon || '✈️',
        lat: currentCityHub.lat,
        lng: currentCityHub.lng,
        type: currentCityHub.type || 'airport'
      }];

      hubsToRender.forEach(h => {
        const markerClass = h.type === 'train' ? 'train-marker' : (h.type === 'bus' ? 'bus-marker' : 'airport-marker');
        const hubIcon = L.divIcon({
          className: 'custom-div-icon',
          html: `<div class="${markerClass}" title="${h.name_kr}">${h.icon || '📍'}</div>`,
          iconSize: [42, 42],
          iconAnchor: [21, 21]
        });
        L.marker([h.lat, h.lng], { icon: hubIcon })
          .addTo(markersLayer)
          .bindTooltip(`<b>${h.icon || '📍'} ${h.name_kr}</b><br>${h.desc || ''}`, { className: 'airport-tooltip' });
      });

      // Filter Spots — 검색 중에는 도시 필터를 무시하고 전 도시에서 찾는다.
      // 카테고리(그룹) 필터·즐겨찾기 필터는 검색과 AND 로 겹친다.
      const q = searchQuery;
      const filteredSpots = (DB.spots || []).filter(s => {
        if (currentCategory === 'favorites' && !favorites.has(s.id)) return false;
        if (currentCategory !== 'all' && currentCategory !== 'favorites') {
          if (!groupMatches(currentCategory, s)) return false;
        }
        if (!q && currentCategory !== 'cultural_event' && currentCategory !== 'favorites') {
          if (s.city !== currentCity) return false;
        }
        if (q && !matchesSearch(s, q)) return false;
        return true;
      });

      updateSearchMeta(filteredSpots.length);

      const spotListEl = document.getElementById('spot-list');
      spotListEl.innerHTML = '';

      if (filteredSpots.length === 0) {
        if (q) {
          spotListEl.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 40px 0; font-size: 13px;">검색 결과가 없습니다.<br><button class="search-clear-inline" onclick="clearSearch()">검색어 지우기</button></div>`;
        } else if (currentCategory === 'favorites') {
          spotListEl.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 40px 0; font-size: 13px;">즐겨찾기한 스팟이 없습니다.<br>카드나 상세 화면의 ☆ 를 눌러 저장하세요.</div>`;
        } else {
          spotListEl.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 40px 0; font-size: 13px;">해당 조건의 공방 스팟이 없습니다.</div>`;
        }
        return;
      }

      filteredSpots.forEach(spot => {
        const distText = spot.distance_str || (spot.city === 'chuncheon' ? '춘천역/터미널 인근' : `공항에서 약 ${spot.distance_cnx_km || spot.distance_bkk_km || 5} km`);

        const pinSymbol = {
          linear_dark: '📍',
          doodle_sketch: '✏️',
          ink_brush: '🖌️',
          kinfolk_earth: '🌿'
        }[currentTheme] || '📍';

        const markerIcon = L.divIcon({
          className: 'custom-div-icon',
          html: `<div class="custom-spot-marker" id="marker-${spot.id}">${pinSymbol}</div>`,
          iconSize: [36, 36],
          iconAnchor: [18, 18]
        });

        const marker = L.marker([spot.lat, spot.lng], { icon: markerIcon }).addTo(markersLayer);
        marker.on('click', () => {
          selectSpot(spot);
        });

        // Sidebar Card
        const card = document.createElement('div');
        card.className = 'spot-card';
        card.id = `card-${spot.id}`;
        card.onclick = () => {
          selectSpot(spot);
          map.flyTo([spot.lat, spot.lng], 15, { duration: 0.8 });
          if (window.innerWidth <= 768) {
            // Minimize drawer on mobile so map is visible
            const sidebar = document.getElementById('sidebar');
            sidebar.classList.remove('drawer-open');
            document.getElementById('drawer-toggle-text').innerText = '📋 목록 펼치기';
            isMobileDrawerOpen = false;
          }
        };

        const tagsHtml = (spot.tags || []).map(t => `<span class="spot-tag">${t}</span>`).join('');
        const cityBadgeHtml = q ? `<span class="city-badge">${CITY_BADGE[spot.city] || ''}</span>` : '';
        const seoulBadgeHtml = spot.area ? `<span class="seoul-badge">${spot.area}</span>` : '';
        const statusBadgeHtml = spot.status ? `<span class="status-badge ${STATUS_CLASS[spot.status]}">${STATUS_LABEL[spot.status]}</span>` : '';
        const favBtnHtml = favoritesAvailable
          ? `<button class="fav-btn ${isFavorite(spot.id) ? 'fav-on' : ''}" data-fav-id="${spot.id}" aria-pressed="${isFavorite(spot.id)}" aria-label="즐겨찾기" onclick="toggleFavorite(event, '${spot.id}')">${isFavorite(spot.id) ? '⭐' : '☆'}</button>`
          : '';

        card.innerHTML = `
          <div class="spot-header">
            <div>
              <div class="spot-name-kr">${spot.name_kr}</div>
              <div class="spot-name-en">${spot.name_en}</div>
            </div>
            <div class="spot-badges">
              <span class="spot-cat-badge">${spot.category_label || spot.category}</span>
              ${seoulBadgeHtml}${statusBadgeHtml}${cityBadgeHtml}
            </div>
            ${favBtnHtml}
          </div>
          <div class="spot-distance-row">
            <span>📍</span>
            <span>${distText}</span>
          </div>
          <div class="spot-desc">${spot.highlight_kr}</div>
          <div class="spot-tags-row">${tagsHtml}</div>
        `;
        spotListEl.appendChild(card);
      });
    }

    // Select Spot & Show Modal
    function selectSpot(spot) {
      document.querySelectorAll('.spot-card').forEach(c => c.classList.remove('selected'));
      const card = document.getElementById(`card-${spot.id}`);
      if (card) {
        card.classList.add('selected');
        card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      }

      const modal = document.getElementById('detail-modal');
      const distText = spot.distance_str || (spot.city === 'chuncheon' ? '춘천역/터미널 인근' : `공항에서 약 ${spot.distance_cnx_km || spot.distance_bkk_km || 5} km`);

      document.getElementById('modal-cat').innerText = spot.category_label || spot.category;
      document.getElementById('modal-distance').innerText = distText;
      document.getElementById('modal-title-kr').innerText = spot.name_kr;
      document.getElementById('modal-title-en').innerText = spot.name_en;
      document.getElementById('modal-desc').innerText = spot.highlight_kr;
      document.getElementById('modal-tags').innerHTML = (spot.tags || []).map(t => `<span>${t}</span>`).join(' ');
      document.getElementById('modal-insta-link').href = spot.instagram_url || '#';
      document.getElementById('modal-map-link').href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(spot.google_maps_query || spot.name_en)}`;

      // Phase 4: 지역(구/동) · 서울 배지 · 상태 배지 · 세부 라벨
      const districtRow = document.getElementById('modal-district-row');
      if (districtRow) {
        document.getElementById('modal-district').innerText = spot.district || '';
        districtRow.classList.toggle('hidden', !spot.district);
      }
      const seoulEl = document.getElementById('modal-seoul');
      if (seoulEl) {
        seoulEl.textContent = spot.area || '';
        seoulEl.classList.toggle('hidden', !spot.area);
      }
      const statusEl = document.getElementById('modal-status');
      if (statusEl) {
        if (spot.status) {
          statusEl.textContent = STATUS_LABEL[spot.status];
          statusEl.className = `status-badge ${STATUS_CLASS[spot.status]}`;
          statusEl.classList.remove('hidden');
        } else {
          statusEl.classList.add('hidden');
        }
      }
      const detailEl = document.getElementById('modal-detail');
      if (detailEl) {
        detailEl.textContent = spot.category_detail || '';
        detailEl.classList.toggle('hidden', !spot.category_detail);
      }

      // Phase 4: 모달 공유 버튼 + 즐겨찾기 토글
      const shareBtn = document.getElementById('modal-share-btn');
      if (shareBtn) shareBtn.onclick = () => shareSpot(spot);
      const favBtn = document.getElementById('modal-fav-btn');
      if (favBtn) {
        favBtn.setAttribute('data-fav-id', spot.id);
        setFavButton(favBtn, isFavorite(spot.id));
        favBtn.onclick = (e) => toggleFavorite(e, spot.id);
        favBtn.classList.toggle('hidden', !favoritesAvailable);
      }
      const shareInput = document.getElementById('share-url-input');
      if (shareInput) shareInput.classList.add('hidden');

      modal.style.display = 'block';
    }

    function closeModal() {
      document.getElementById('detail-modal').style.display = 'none';
      document.querySelectorAll('.spot-card').forEach(c => c.classList.remove('selected'));
    }

    // Open Call Submission Modal Logic
    function openSubmissionModal() {
      document.getElementById('modal-backdrop').style.display = 'block';
      document.getElementById('submission-modal').style.display = 'block';
    }

    function closeSubmissionModal() {
      document.getElementById('modal-backdrop').style.display = 'none';
      document.getElementById('submission-modal').style.display = 'none';
    }

    function getSubmissionText() {
      const name = document.getElementById('sub-name').value.trim() || '(브랜드명 미입력)';
      const city = document.getElementById('sub-city').value;
      const cat = document.getElementById('sub-category').value;
      const ig = document.getElementById('sub-ig').value.trim() || '(계정 미입력)';
      const bio = document.getElementById('sub-bio').value.trim() || '(소개 없음)';

      return `[Project Talat-Bomnae] OpenDesign Living Map Free Spotlight Submission\n\n` +
             `• Studio / Brand: ${name}\n` +
             `• City: ${city}\n` +
             `• Category: ${cat}\n` +
             `• Instagram: ${ig}\n` +
             `• Signature Item / Bio: ${bio}\n\n` +
             `We would love to be featured on OpenDesign Living Map & Glocal Craft Spotlights!`;
    }

    function copySubmissionText() {
      const text = getSubmissionText();
      navigator.clipboard.writeText(text).then(() => {
        const btnText = document.getElementById('copy-btn-text');
        btnText.innerText = '✅ 복사 완료!';
        setTimeout(() => { btnText.innerText = '📋 제보 내용만 복사'; }, 2000);
      });
    }

    function submitViaInstagram() {
      const text = getSubmissionText();
      navigator.clipboard.writeText(text).then(() => {
        alert('제보 내용이 클립보드에 복사되었습니다! 인스타그램 DM 창이 열리면 붙여넣기(Ctrl+V / Paste)하여 전송해주세요.');
        window.open('https://instagram.com/direct/inbox/', '_blank');
      }).catch(() => {
        window.open('https://instagram.com/direct/inbox/', '_blank');
      });
    }

    function submitViaIssue() {
      const text = getSubmissionText();
      const title = encodeURIComponent('[Spot 제보] 인디 공방·작가 등록 요청');
      const body = encodeURIComponent(text + '\n\n---\nProject Talat-Bomnae · OpenDesign Map');
      window.open(`https://github.com/jjoljjol/opendesign-map/issues/new?title=${title}&body=${body}`, '_blank');
    }

    // Initialize when DOM ready
    // Phase 4: ?q= · ?spot= 쿼리는 로드 시 1회만 파싱한다.
    window.addEventListener('DOMContentLoaded', () => {
      loadFavorites();
      renderCategoryPills();
      initMap();
      updateFavoritesPill();
      const params = new URLSearchParams(location.search);
      const q = params.get('q');
      if (q) {
        const input = document.getElementById('search-input');
        if (input) input.value = q;
        searchQueryRaw = q;
        searchQuery = normalizeText(q);
        updateSearchUI();
        renderAll();
      }
      const spotId = params.get('spot');
      if (spotId) openSpotById(spotId);
    });

    // Keyboard navigation: Close modals on Escape
    // (검색창에 포커스가 있고 검색어가 있으면 ESC 는 검색어 지우기)
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        const input = document.getElementById('search-input');
        if (input && document.activeElement === input && searchQueryRaw) {
          clearSearch();
          return;
        }
        closeSubmissionModal();
        closeModal();
      }
    });

