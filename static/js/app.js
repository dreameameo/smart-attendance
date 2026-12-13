
/* =========================================
   SMART ATTENDANCE - FRONTEND JAVASCRIPT
========================================= */

const sidebar = document.getElementById('sidebar');
const menuBtn = document.getElementById('menuBtn');
const backdrop = document.getElementById('sidebarBackdrop');


/* MOBILE SIDEBAR */

function closeSidebar() {
    sidebar?.classList.remove('open');
    backdrop?.classList.remove('show');
}

menuBtn?.addEventListener('click', () => {
    sidebar?.classList.toggle('open');
    backdrop?.classList.toggle('show');
});

backdrop?.addEventListener('click', closeSidebar);

window.addEventListener('resize', () => {
    if (window.innerWidth > 850) {
        closeSidebar();
    }
});


/* CONFIRM DELETE */

document.querySelectorAll('form[data-confirm]').forEach(form => {

    form.addEventListener('submit', event => {

        const message = form.dataset.confirm;

        if (!confirm(message)) {
            event.preventDefault();
        }

    });

});


/* CURRENT DATE */

const dateElement = document.getElementById('currentDate');

if (dateElement) {

    dateElement.textContent = new Intl.DateTimeFormat('id-ID', {

        weekday: 'short',
        day: 'numeric',
        month: 'short',
        year: 'numeric'

    }).format(new Date());

}
