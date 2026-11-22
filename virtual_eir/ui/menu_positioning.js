// Streamlit's floating menu follows its trigger even after the trigger scrolls
// out of view. Position only the project menu inside the usable viewport.
(() => {
  window.ainMenuPositioningCleanup?.();
  const selector = '[data-testid="stPopoverBody"]:has(.st-key-menu_members)';
  const viewport = window.visualViewport;
  let menu = null;
  let frame = 0;

  const set = (name, value) => {
    const next = `${Math.round(value)}px`;
    if (menu.style.getPropertyValue(name) !== next) menu.style.setProperty(name, next);
  };
  const position = () => {
    frame = 0;
    if (!menu?.isConnected) return;
    const trigger = document.querySelector('.st-key-topbar [data-testid="stPopover"] button');
    const banner = document.querySelector('.st-key-workspace_banner');
    if (!trigger || !banner) return;
    const edge = 12;
    const left = viewport?.offsetLeft || 0;
    const top = viewport?.offsetTop || 0;
    const right = left + (viewport?.width || window.innerWidth);
    const bottom = top + (viewport?.height || window.innerHeight);
    const minTop = Math.max(top, banner.getBoundingClientRect().bottom) + 8;
    set('--ain-menu-max-height', Math.max(0, bottom - minTop - edge));
    set('--ain-menu-max-width', Math.max(0, right - left - edge * 2));
    const anchor = trigger.getBoundingClientRect();
    set('--ain-menu-left', Math.max(left + edge, Math.min(anchor.right - menu.offsetWidth,
                                                         right - menu.offsetWidth - edge)));
    set('--ain-menu-top', Math.max(minTop, Math.min(anchor.bottom + 8,
                                                   bottom - menu.offsetHeight - edge)));
  };
  const schedule = () => {
    if (!frame && menu) frame = requestAnimationFrame(position);
  };
  const sizes = new ResizeObserver(schedule);
  const connect = () => {
    const next = document.querySelector(selector);
    if (next === menu) return;
    sizes.disconnect();
    menu = next;
    if (menu) {
      sizes.observe(menu);
      for (const element of document.querySelectorAll('.st-key-topbar, .st-key-workspace_banner')) {
        sizes.observe(element);
      }
      position();
    }
  };
  const mounts = new MutationObserver(connect);
  mounts.observe(document.body, {childList: true, subtree: true});
  document.addEventListener('scroll', schedule, {capture: true, passive: true});
  window.addEventListener('resize', schedule);
  viewport?.addEventListener('resize', schedule);
  viewport?.addEventListener('scroll', schedule);
  window.ainMenuPositioningCleanup = () => {
    mounts.disconnect();
    sizes.disconnect();
    cancelAnimationFrame(frame);
    document.removeEventListener('scroll', schedule, true);
    window.removeEventListener('resize', schedule);
    viewport?.removeEventListener('resize', schedule);
    viewport?.removeEventListener('scroll', schedule);
  };
  connect();
})();
