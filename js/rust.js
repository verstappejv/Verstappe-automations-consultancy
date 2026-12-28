/* Animaties staan stil zolang hun blok buiten beeld is */
(function(){if(!('IntersectionObserver' in window))return;
var s=document.createElement('style');s.textContent='.zr,.zr *,.zr::before,.zr::after,.zr *::before,.zr *::after{animation-play-state:paused!important}';document.head.appendChild(s);
var io=new IntersectionObserver(function(es){es.forEach(function(e){e.target.classList.toggle('zr',!e.isIntersecting)})},{rootMargin:'60px'});
document.querySelectorAll('section,section .vis,section .stc,section .pdemo,section .marquee').forEach(function(x){io.observe(x)})})();
