document.querySelectorAll('.product-gallery').forEach(gallery => {
    const counter = gallery.querySelector('.product-gallery-count');
    if (!counter) return;

    const track = gallery.querySelector('.product-gallery-track');
    const count = track.children.length;
    const digits = new Intl.NumberFormat('fa-IR');
    const current = () => Math.round(Math.abs(track.scrollLeft) / track.clientWidth);

    function move(step) {
        const index = (current() + step + count) % count;
        track.scrollTo({
            left: -index * track.clientWidth,
            behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
        });
    }

    track.addEventListener('scroll', () => {
        const label = digits.format(current() + 1) + ' از ' + digits.format(count);
        if (counter.textContent.trim() !== label) counter.textContent = label;
    }, { passive: true });

    gallery.querySelectorAll('[data-step]').forEach(button => {
        button.addEventListener('click', () => move(Number(button.dataset.step)));
    });
    gallery.addEventListener('keydown', event => {
        if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
        event.preventDefault();
        move(event.key === 'ArrowLeft' ? 1 : -1);
    });
});
