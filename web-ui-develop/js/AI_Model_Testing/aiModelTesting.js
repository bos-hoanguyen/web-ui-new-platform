export function initCardSelection() {
  const cards = document.querySelectorAll('.switcher .card');
  if (!cards.length) return;

  const currentPage = document.body?.dataset?.page || 'bsp';
  const pageByTarget = {
    bsp: '/',
    ai: '/ai-models-testing',
  };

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

      window.location.href = destination;
    });
  });
}