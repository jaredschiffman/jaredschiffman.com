// Section bar: shown once the big section buttons have scrolled away.
const bar = document.querySelector('.bar');
new IntersectionObserver(([tiles]) => {
  const past = !tiles.isIntersecting && tiles.boundingClientRect.top < 0;
  bar.classList.toggle('shown', past);
  bar.inert = !past;
}).observe(document.querySelector('.tiles'));

const mark = new IntersectionObserver(entries => {
  for (const { target, isIntersecting } of entries) {
    const link = bar.querySelector(`[href="#${target.id}"]`);
    isIntersecting ? link.setAttribute('aria-current', 'true') : link.removeAttribute('aria-current');
    if (isIntersecting) link.parentElement.scrollTo({ left: link.offsetLeft - link.parentElement.offsetLeft - 20 });
  }
}, { rootMargin: '-30% 0px -70%' });
document.querySelectorAll('section').forEach(s => mark.observe(s));

// Long project text is cropped to 7 lines (see .cropped in style.css).
const texts = [...document.querySelectorAll('article > .text')].map(text => {
  const more = Object.assign(document.createElement('button'), { type: 'button', className: 'more', textContent: 'Read more' });
  more.setAttribute('aria-expanded', 'false');
  more.onclick = () => {
    const open = !text.classList.toggle('cropped');
    more.textContent = open ? 'Read less' : 'Read more';
    more.setAttribute('aria-expanded', open);
    if (!open) text.closest('article').scrollIntoView({ block: 'nearest' });
  };
  text.classList.add('cropped');
  text.after(more);
  return { text, more };
});
function checkTexts() {
  const long = texts.map(({ text }) => !text.classList.contains('cropped') || text.scrollHeight > text.clientHeight + 2);
  texts.forEach(({ more }, i) => { more.hidden = !long[i]; });
}
checkTexts();
document.fonts.ready.then(checkTexts);
addEventListener('resize', checkTexts);

// Rows: arrow buttons appear only when there is more to see in that direction.
const calm = matchMedia('(prefers-reduced-motion: reduce)');
for (const gallery of document.querySelectorAll('.gallery')) {
  const [row, back, on] = gallery.children;
  const update = () => {
    back.hidden = row.scrollLeft < 4;
    on.hidden = row.scrollLeft + row.clientWidth > row.scrollWidth - 4;
  };
  const move = way => row.scrollBy({ left: way * row.clientWidth * 0.75, behavior: calm.matches ? 'auto' : 'smooth' });
  back.onclick = () => move(-1);
  on.onclick = () => move(1);
  row.addEventListener('scroll', update, { passive: true });
  new ResizeObserver(update).observe(row);
}

// Popup: shows one item of a row; the arrows move through the same row.
const popup = document.querySelector('.popup');
const stage = popup.querySelector('.stage');
const [prev, next] = [popup.querySelector('.prev'), popup.querySelector('.next')];
let items = [], at = 0;

function fit() {
  const { w, h, embed } = items[at].dataset;
  const phone = innerWidth <= 640;
  const scale = Math.min(
    (innerWidth - (phone ? 24 : 160)) / w,
    (innerHeight - (phone ? 170 : 120)) / h,
    embed ? Infinity : 2, // small old images are enlarged no more than twice
  );
  const box = stage.firstElementChild;
  box.style.width = `${Math.round(w * scale)}px`;
  box.style.height = `${Math.round(h * scale)}px`;
}

function player(item) {
  const youtube = item.dataset.embed?.includes('youtube');
  // YouTube refuses to play inside a page opened straight from disk, and
  // browsers can't play old QuickTime files: those get a still and a link.
  if (!item.dataset.embed || (youtube && location.protocol === 'file:')) {
    const box = document.createElement('div');
    box.className = 'old';
    const still = new Image();
    still.src = item.querySelector('img').src;
    still.style.cssText = 'width:100%;height:100%';
    const note = document.createElement('p');
    const link = Object.assign(document.createElement('a'), { href: item.href, target: '_blank', rel: 'noopener' });
    link.textContent = youtube ? 'Watch this video on YouTube' : 'Open the original QuickTime video';
    note.append(link);
    box.append(still, note);
    return box;
  }
  const frame = document.createElement('iframe');
  frame.src = item.dataset.embed;
  frame.title = item.getAttribute('aria-label');
  frame.allow = 'autoplay; fullscreen; picture-in-picture; encrypted-media';
  frame.allowFullscreen = true;
  frame.referrerPolicy = 'strict-origin-when-cross-origin';
  return frame;
}

function picture(item) {
  const image = new Image();
  image.alt = item.getAttribute('aria-label');
  image.style.background = `#1d2b34 url("${item.querySelector('img').currentSrc}") center / 100% 100%`; // small copy until the full image arrives
  image.onload = () => { image.style.background = '#fff'; };
  image.src = item.href;
  return image;
}

function show(n) {
  at = n;
  const item = items[at];
  stage.replaceChildren(item.classList.contains('video') ? player(item) : picture(item));
  fit();
  popup.querySelector('.name').textContent = item.closest('article').dataset.name;
  popup.querySelector('.count').textContent = items.length > 1 ? `${at + 1} of ${items.length}` : '';
  prev.hidden = at === 0;
  next.hidden = at === items.length - 1;
  if (document.activeElement === document.body || document.activeElement?.hidden) popup.querySelector('.close').focus();
  item.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'instant' });
  for (const near of [items[at + 1], items[at - 1]]) {
    if (near && !near.classList.contains('video')) new Image().src = near.href;
  }
}

const step = way => { if (items[at + way]) show(at + way); };

document.querySelector('main').addEventListener('click', event => {
  const item = event.target.closest('.row a');
  if (!item || event.metaKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  items = [...item.closest('.row').querySelectorAll('a')];
  popup.showModal();
  show(items.indexOf(item));
});

prev.onclick = () => step(-1);
next.onclick = () => step(1);
popup.addEventListener('click', event => {
  if (!event.target.closest('.stage > *, .prev, .next')) popup.close();
});
popup.addEventListener('keydown', event => {
  if (event.key === 'ArrowLeft') step(-1);
  if (event.key === 'ArrowRight') step(1);
});
popup.addEventListener('close', () => {
  if (popup.open) return; // already showing another item
  stage.replaceChildren(); // stops the video
  items[at].focus({ preventScroll: true });
});
addEventListener('resize', () => { if (popup.open) fit(); });

let startX = null;
popup.addEventListener('touchstart', event => { startX = event.touches.length === 1 ? event.touches[0].clientX : null; }, { passive: true });
popup.addEventListener('touchend', event => {
  if (startX === null) return;
  const moved = event.changedTouches[0].clientX - startX;
  if (Math.abs(moved) > 50) step(moved < 0 ? 1 : -1);
});
