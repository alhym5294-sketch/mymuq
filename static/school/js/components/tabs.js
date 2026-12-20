/* مكوّن التبويبات */
const Tabs = {
  init(root = document) {
    Utils.$$('[data-tabs]', root).forEach(container => {
      const tabs = Utils.$$('.tabs__tab', container);
      const panels = Utils.$$('.tabs__panel', container);

      tabs.forEach(tab => {
        tab.addEventListener('click', () => {
          const target = tab.getAttribute('data-tab');
          tabs.forEach(t => {
            t.classList.remove('tabs__tab--active');
            t.setAttribute('aria-selected', 'false');
          });
          panels.forEach(p => {
            p.classList.toggle('tabs__panel--active', p.getAttribute('data-panel') === target);
          });
          tab.classList.add('tabs__tab--active');
          tab.setAttribute('aria-selected', 'true');
        });
      });
    });
  }
};
