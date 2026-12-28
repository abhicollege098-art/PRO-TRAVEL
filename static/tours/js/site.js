(() => {
  const toggle = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', String(!expanded));
      nav.classList.toggle('is-open', !expanded);
    });
  }
  document.querySelectorAll('.compare-check input').forEach((checkbox) => {
    checkbox.addEventListener('change', () => {
      const checked = document.querySelectorAll('.compare-check input:checked');
      if (checked.length > 3) {
        checkbox.checked = false;
        window.alert('You can compare up to three packages at a time.');
      }
    });
  });
})();
