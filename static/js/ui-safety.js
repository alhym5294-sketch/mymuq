/* ==========================================================================
   Dalal UI Safety — wraps bare <table> elements in a horizontal scroll
   container so wide tables never break mobile layouts.
   Loaded by all base layouts; runs once on DOMContentLoaded.
   ========================================================================== */
(function () {
  'use strict';

  function wrapTables(root) {
    var tables = (root || document).querySelectorAll('table');
    tables.forEach(function (table) {
      var parent = table.parentElement;
      if (!parent) return;
      // Skip tables already inside a scrollable/responsive wrapper
      if (parent.closest('.table-responsive, .table-scroll, .dataTables_wrapper, .table-container')) return;
      // Skip layout tables used for page structure (rare, but safe)
      if (table.hasAttribute('role') && table.getAttribute('role') === 'presentation') return;
      var wrapper = document.createElement('div');
      wrapper.className = 'table-scroll';
      wrapper.setAttribute('dir', 'rtl');
      parent.insertBefore(wrapper, table);
      wrapper.appendChild(table);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { wrapTables(document); });
  } else {
    wrapTables(document);
  }
})();
