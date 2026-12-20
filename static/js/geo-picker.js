/**
 * Dalal Geo Picker — Leaflet map + geolocation helper.
 * Usage: include once per page, then call DalalGeoPicker.init({
 *   mapId: 'geo-map', latInput: 'input[name=latitude]',
 *   lngInput: 'input[name=longitude]', locateBtnId: 'geo-my-location' });
 * Fills the lat/lng inputs (6 decimals) when user clicks the map
 * or presses the "my location" button.
 */
(function () {
  'use strict';

  function setPoint(map, marker, lat, lng) {
    var ll = [lat, lng];
    if (marker) {
      marker.setLatLng(ll);
    } else {
      window.__dalalGeoMarker = L.marker(ll, { draggable: true }).addTo(map);
      window.__dalalGeoMarker.on('dragend', function () {
        var p = window.__dalalGeoMarker.getLatLng();
        fillInputs(p.lat, p.lng);
      });
    }
    map.setView(ll, Math.max(map.getZoom(), 15));
    fillInputs(lat, lng);
  }

  function fillInputs(lat, lng) {
    var cfg = window.__dalalGeoCfg;
    if (!cfg) return;
    var latEl = document.querySelector(cfg.latInput);
    var lngEl = document.querySelector(cfg.lngInput);
    if (latEl) latEl.value = lat.toFixed(6);
    if (lngEl) lngEl.value = lng.toFixed(6);
  }

  window.DalalGeoPicker = {
    init: function (cfg) {
      window.__dalalGeoCfg = cfg;
      var el = document.getElementById(cfg.mapId);
      if (!el || typeof L === 'undefined') return;

      var latEl = document.querySelector(cfg.latInput);
      var lngEl = document.querySelector(cfg.lngInput);
      var hasValue = latEl && lngEl && latEl.value && lngEl.value;
      var center = hasValue
        ? [parseFloat(latEl.value), parseFloat(lngEl.value)]
        : [33.3152, 44.3661]; // Baghdad default

      var map = L.map(el).setView(center, hasValue ? 15 : 11);
      L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
        maxZoom: 19,
        attribution: '&copy; OpenStreetMap contributors &copy; CartoDB'
      }).addTo(map);

      if (hasValue) {
        window.__dalalGeoMarker = L.marker(center, { draggable: true }).addTo(map);
        window.__dalalGeoMarker.on('dragend', function () {
          var p = window.__dalalGeoMarker.getLatLng();
          fillInputs(p.lat, p.lng);
        });
      }

      map.on('click', function (e) {
        setPoint(map, window.__dalalGeoMarker, e.latlng.lat, e.latlng.lng);
      });

      var btn = document.getElementById(cfg.locateBtnId);
      if (btn) {
        btn.addEventListener('click', function () {
          if (!navigator.geolocation) { alert('المتصفح لا يدعم تحديد الموقع'); return; }
          btn.disabled = true;
          navigator.geolocation.getCurrentPosition(function (pos) {
            setPoint(map, window.__dalalGeoMarker, pos.coords.latitude, pos.coords.longitude);
            btn.disabled = false;
          }, function () {
            alert('تعذّر تحديد موقعك');
            btn.disabled = false;
          }, { timeout: 10000 });
        });
      }

      // Leaflet inside a hidden/tab container needs a resize nudge
      setTimeout(function () { map.invalidateSize(); }, 300);
      window.__dalalGeoMap = map;
    },
    // Call after revealing a container that was hidden at init time
    resize: function () {
      if (window.__dalalGeoMap) window.__dalalGeoMap.invalidateSize();
    }
  };
})();
