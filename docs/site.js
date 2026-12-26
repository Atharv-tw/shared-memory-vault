// Everything on the page that moves, apart from the brain (mesh.js).
(() => {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const watch = (els, fn, options) => {
    if (!('IntersectionObserver' in window)) return els.forEach((el) => fn(el, true));
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) fn(e.target, e.isIntersecting, io);
    }, options);
    els.forEach((el) => io.observe(el));
  };

  // Things fade up as they come into view, once.
  watch([...document.querySelectorAll('[data-reveal]')], (el, seen, io) => {
    if (!seen) return;
    el.classList.add('in');
    io?.unobserve(el);
  }, { rootMargin: '0px 0px -12% 0px' });

  // The terminal types its commands when it is first seen.
  watch([...document.querySelectorAll('[data-type]')], async (term, seen, io) => {
    if (!seen || term.dataset.typed) return;
    term.dataset.typed = '1';
    io?.unobserve(term);
    if (still) return;
    const lines = [...term.querySelectorAll('.ln')];
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    const texts = lines.map((ln) => (ln.classList.contains('cmd') ? ln.lastChild.textContent : null));
    lines.forEach((ln, i) => {
      ln.classList.add('hide');
      if (texts[i] !== null) ln.lastChild.textContent = '';
    });
    for (const [i, ln] of lines.entries()) {
      ln.classList.remove('hide');
      if (texts[i] === null) {
        await wait(70);
        continue;
      }
      ln.classList.add('typing');
      for (let c = 1; c <= texts[i].length; c++) {
        ln.lastChild.textContent = texts[i].slice(0, c);
        await wait(16 + Math.random() * 22);
      }
      ln.classList.remove('typing');
      await wait(380);
    }
  }, { threshold: 0.4 });

  // Scroll: the bar at the top, and the header.
  const root = document.documentElement;
  const header = document.querySelector('.top');
  let queued = false;
  const onScroll = () => {
    queued = false;
    const max = root.scrollHeight - innerHeight;
    root.style.setProperty('--scroll', max > 0 ? (scrollY / max).toFixed(4) : '0');
    header?.classList.toggle('scrolled', scrollY > 8);
  };
  addEventListener('scroll', () => {
    if (!queued) {
      queued = true;
      requestAnimationFrame(onScroll);
    }
  }, { passive: true });
  addEventListener('resize', onScroll);
  onScroll();

  // The Copy buttons beside commands.
  for (const button of document.querySelectorAll('[data-copy]')) {
    button.addEventListener('click', async () => {
      const text = document.getElementById(button.dataset.copy).textContent;
      try {
        await navigator.clipboard.writeText(text);
        button.textContent = 'Copied';
      } catch {
        button.textContent = 'Select it';
      }
      setTimeout(() => (button.textContent = 'Copy'), 1600);
    });
  }
})();
