
    /* == DB_INJECTION_START == */
    const DB = {{DB_JSON}};
    /* == DB_INJECTION_END == */

    // State Variables
    let currentTheme = "linear_dark";
    let currentCity = "chiangmai";
    let currentCategory = "all";
    let searchQuery = "";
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
        url: 'https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png',
        options: { maxZoom: 20, subdomains: 'abcd', attribution: '&copy; OpenStreetMap contributors &copy; CARTO' }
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

    // Handle Search
    function handleSearch() {
      searchQuery = document.getElementById('search-input').value.toLowerCase().trim();
      renderAll();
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

      // Filter Spots
      const filteredSpots = (DB.spots || []).filter(s => {
        if (currentCategory === 'chuncheon_bridge') {
          if (s.city !== 'chuncheon' && s.category !== 'chuncheon_bridge') return false;
        } else if (currentCategory === 'talat_makers') {
          if (!s.is_talat_maker && s.category !== 'talat_makers') return false;
        } else {
          if (s.city !== currentCity) return false;
          if (currentCategory !== 'all' && s.category !== currentCategory) return false;
        }
        if (searchQuery) {
          const matchStr = `${s.name_kr} ${s.name_en} ${s.district} ${(s.tags || []).join(' ')}`.toLowerCase();
          if (!matchStr.includes(searchQuery)) return false;
        }
        return true;
      });

      const spotListEl = document.getElementById('spot-list');
      spotListEl.innerHTML = '';

      if (filteredSpots.length === 0) {
        spotListEl.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 40px 0; font-size: 13px;">해당 조건의 공방 스팟이 없습니다.</div>`;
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

        card.innerHTML = `
          <div class="spot-header">
            <div>
              <div class="spot-name-kr">${spot.name_kr}</div>
              <div class="spot-name-en">${spot.name_en}</div>
            </div>
            <span class="spot-cat-badge">${spot.category_label || spot.category}</span>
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
    window.addEventListener('DOMContentLoaded', initMap);

    // Keyboard navigation: Close modals on Escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        closeSubmissionModal();
        closeModal();
      }
    });
  