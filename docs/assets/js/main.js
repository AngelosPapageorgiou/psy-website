// Ιστοσελίδα ψυχολόγου — μικρά σενάρια χωρίς εξωτερικές βιβλιοθήκες
{
  // Μενού για κινητά και υπομενού
  const btn = document.querySelector('.menu-btn');
  const nav = document.getElementById('nav');
  const subs = [...document.querySelectorAll('.has-sub')];
  const closeSubs = (except) => subs.forEach((li) => {
    if (li === except) return;
    li.classList.remove('open');
    li.querySelector('.sub-btn')?.setAttribute('aria-expanded', 'false');
  });
  if (btn && nav) {
    const set = (open) => {
      btn.setAttribute('aria-expanded', String(open));
      nav.classList.toggle('open', open);
      if (!open) closeSubs();
    };
    btn.addEventListener('click', () => set(btn.getAttribute('aria-expanded') !== 'true'));
    // κλείσιμο του μενού κινητού όταν επιλεγεί link προς ενότητα της ίδιας σελίδας
    nav.addEventListener('click', (e) => { const l = e.target.closest('a'); if (l && l.getAttribute('href') !== '#soon') set(false); });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { set(false); closeSubs(); } });
  }
  subs.forEach((li) => {
    const b = li.querySelector('.sub-btn');
    b?.addEventListener('click', () => {
      const open = !li.classList.contains('open');
      closeSubs(li);
      li.classList.toggle('open', open);
      b.setAttribute('aria-expanded', String(open));
    });
  });
  document.addEventListener('click', (e) => { if (!e.target.closest('.has-sub')) closeSubs(); });

  // Χάρτης: φορτώνεται μόνο όταν το ζητήσει ο επισκέπτης (χωρίς cookies της Google πριν από αυτό)
  document.querySelectorAll('[data-map-load]').forEach((b) => {
    b.addEventListener('click', () => {
      const box = b.closest('.map');
      const src = box && box.dataset.src;
      if (!src) return;
      const f = document.createElement('iframe');
      f.src = src;
      f.title = 'Χάρτης με τη θέση του γραφείου';
      f.loading = 'lazy';
      f.referrerPolicy = 'no-referrer-when-downgrade';
      box.replaceChildren(f);
    });
  });

  // Φόρμα επικοινωνίας
  const form = document.getElementById('contact-form');
  if (form) {
    const status = form.querySelector('.form-status');
    const submit = form.querySelector('[type=submit]');
    const say = (text, kind) => { status.textContent = text; status.className = 'form-status ' + (kind || ''); };

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      // έλεγχος πεδίων
      let first = null;
      form.querySelectorAll('[required]').forEach((el) => {
        const bad = el.type === 'checkbox' ? !el.checked : !el.value.trim() || (el.type === 'email' && !/^\S+@\S+\.\S+$/.test(el.value));
        el.setAttribute('aria-invalid', String(bad));
        if (bad && !first) first = el;
      });
      if (first) {
        const msg = first.type === 'checkbox'
          ? 'Χρειάζεται να συμφωνήσετε με την πολιτική απορρήτου.'
          : first.type === 'email' ? 'Ελέγξτε τη διεύθυνση email.' : 'Συμπληρώστε το ονοματεπώνυμό σας.';
        say(msg, 'err');
        first.focus();
        return;
      }
      if (form.botcheck && form.botcheck.value) return;

      const endpoint = form.dataset.endpoint;
      if (!endpoint) {
        say('Δοκιμαστική λειτουργία: το μήνυμα δεν στάλθηκε. Η φόρμα θα ενεργοποιηθεί όταν συνδεθεί η υπηρεσία αποστολής.', 'err');
        return;
      }
      submit.disabled = true;
      say('Αποστολή…');
      try {
        const res = await fetch(endpoint, { method: 'POST', body: new FormData(form), headers: { Accept: 'application/json' } });
        if (!res.ok) throw new Error(res.status);
        form.reset();
        say('Το μήνυμά σας στάλθηκε. Θα σας απαντήσω το συντομότερο.', 'ok');
      } catch (err) {
        say('Το μήνυμα δεν στάλθηκε. Δοκιμάστε ξανά ή τηλεφωνήστε μου.', 'err');
      } finally {
        submit.disabled = false;
      }
    });
    form.addEventListener('input', (e) => e.target.removeAttribute('aria-invalid'));
  }

  // Σύνδεσμοι προς σελίδες που δεν έχουν προστεθεί ακόμη
  let toast;
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href="#soon"]');
    if (!a) return;
    e.preventDefault();
    if (!toast) {
      toast = document.createElement('div');
      toast.className = 'toast';
      toast.setAttribute('role', 'status');
      document.body.append(toast);
    }
    toast.textContent = a.dataset.soon || 'Η σελίδα αυτή θα προστεθεί σύντομα.';
    toast.classList.add('show');
    clearTimeout(toast.t);
    toast.t = setTimeout(() => toast.classList.remove('show'), 2400);
  });
}
