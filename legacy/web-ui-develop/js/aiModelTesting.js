export function initCardSelection() {
  const cards = document.querySelectorAll('.switcher .card');
  if (!cards.length) return;

  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const slideStateKey = 'dashboard_slide_direction';
  const currentPage = document.body?.dataset?.page || 'bsp';
  const pageByTarget = {
    bsp: '/',
    ai: '/ai-models-testing',
  };

  const playEnterTransition = () => {
    if (prefersReducedMotion) return;

    const slideDirection = sessionStorage.getItem(slideStateKey);
    if (!slideDirection) return;
    sessionStorage.removeItem(slideStateKey);

    const enterClass = slideDirection === 'to-ai'
      ? 'slide-enter-from-right'
      : 'slide-enter-from-left';

    document.body.classList.add('page-slide-ready', enterClass);
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        document.body.classList.remove(enterClass);
      });
    });
  };

  playEnterTransition();

  cards.forEach((card) => {
    card.classList.toggle('active', card.dataset.dashboardTarget === currentPage);
  });

  cards.forEach((card) => {
    card.addEventListener('click', () => {
      const target = card.dataset.dashboardTarget;
      if (!target) return;

      const destination = pageByTarget[target];
      if (!destination) return;

      if (target === currentPage) {
        cards.forEach((entry) => {
          entry.classList.toggle('active', entry === card);
        });
        return;
      }

      if (prefersReducedMotion) {
        window.location.href = destination;
        return;
      }

      const exitClass = target === 'ai' ? 'slide-exit-to-left' : 'slide-exit-to-right';
      sessionStorage.setItem(slideStateKey, target === 'ai' ? 'to-ai' : 'to-bsp');

      document.body.classList.add('page-slide-ready', exitClass);
      window.setTimeout(() => {
        window.location.href = destination;
      }, 320);
    });
  });
}