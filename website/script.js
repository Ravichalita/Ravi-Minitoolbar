import { mountSimulator } from './simulator.mjs?v=2.5.0-sim1';

const langToggle = document.getElementById('lang-toggle');
const body = document.body;
const pageTitle = document.getElementById('page-title');
const titles = {
    pt: 'Ravi Mini Toolbar 2.5.0 — Extensão para LibreOffice Writer',
    en: 'Ravi Mini Toolbar 2.5.0 — LibreOffice Writer Extension'
};
const defaultLanguage = (navigator.language || '').toLowerCase().startsWith('pt') ? 'pt' : 'en';
let language = defaultLanguage;
try { language = localStorage.getItem('preferred-lang') || defaultLanguage; } catch { /* Storage is optional. */ }
language = language === 'pt' ? 'pt' : 'en';
const simulator = mountSimulator(document.getElementById('simulator'), language);

function setLanguage(next, updateSimulator = true) {
    language = next;
    body.classList.toggle('lang-pt', next === 'pt');
    body.classList.toggle('lang-en', next === 'en');
    pageTitle.textContent = titles[next];
    document.documentElement.lang = next === 'pt' ? 'pt-BR' : 'en';
    if (updateSimulator) simulator.setLanguage(next);
    try { localStorage.setItem('preferred-lang', next); } catch { /* The switch still works. */ }
}
setLanguage(language, false);
langToggle.addEventListener('click', () => setLanguage(language === 'pt' ? 'en' : 'pt'));
const navbar = document.getElementById('navbar');
window.addEventListener('scroll', () => navbar.classList.toggle('scrolled', window.scrollY > 50), { passive: true });
