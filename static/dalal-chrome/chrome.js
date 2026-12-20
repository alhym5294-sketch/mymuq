/**
 * Dalal Chrome loader — injected into static subsystem frontends
 * (schoolx / erp / fiers / flma) so they share the unified Dalal
 * header & footer rendered server-side from templates/dalal/_*.html.
 *
 * Placeholders expected in the host page:
 *   <div id="dalal-chrome-header"></div>  (right after <body>)
 *   <div id="dalal-chrome-footer"></div>  (before </body>)
 */
(function () {
  'use strict';

  var API = '/chrome/';

  function injectHTML(elId, html) {
    var el = document.getElementById(elId);
    if (el) el.innerHTML = html;
  }

  function runChromeJS(code) {
    // The shared chrome script registers a DOMContentLoaded listener.
    // If the DOM is already parsed (typical for deferred injection),
    // rewrite it to an IIFE so handlers still attach.
    if (document.readyState === 'loading') {
      // eslint-disable-next-line no-new-func
      new Function(code)();
      return;
    }
    var transformed = code
      .replace("document.addEventListener('DOMContentLoaded', function() {", '(function() {')
      .replace(/\}\);\s*$/, '})();');
    // eslint-disable-next-line no-new-func
    new Function(transformed)();
  }

  function boot() {
    var headerReady = fetch(API + 'header/', { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (html) { injectHTML('dalal-chrome-header', html); });

    var footerReady = fetch(API + 'footer/', { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (html) { injectHTML('dalal-chrome-footer', html); });

    var jsReady = fetch(API + 'js/', { credentials: 'same-origin' })
      .then(function (r) { return r.ok ? r.text() : ''; })
      .then(function (code) { if (code) runChromeJS(code); });

    return Promise.all([headerReady, footerReady, jsReady]);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})();
