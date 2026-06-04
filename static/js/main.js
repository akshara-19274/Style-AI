/* ── main.js — StyleAI Premium Interactive Effects ── */

/* ═══════════════════════════════════════
   1. IMAGE ZOOM MODAL
   ═══════════════════════════════════════ */
function zoomImage(btn) {
  const img = btn.closest('.card-img-wrapper').querySelector('.card-img');
  const modal = document.getElementById('modal-overlay');
  const modalImg = document.getElementById('modal-img');
  if (!modal || !img) return;
  modalImg.src = img.src;
  modal.classList.add('active');
  document.body.style.overflow = 'hidden';
}

function closeModal() {
  const modal = document.getElementById('modal-overlay');
  if (modal) modal.classList.remove('active');
  document.body.style.overflow = '';
}

document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') closeModal();
});


/* ═══════════════════════════════════════
   2. CARD STAGGER ENTRANCE ANIMATION
   ═══════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', function () {
  /* Outfit cards — stagger reveal */
  const cards = document.querySelectorAll('.outfit-card');
  if (cards.length) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry, i) => {
          if (entry.isIntersecting) {
            setTimeout(() => {
              entry.target.style.opacity  = '1';
              entry.target.style.transform = 'translateY(0) scale(1)';
            }, i * 70);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.06 }
    );

    cards.forEach(card => {
      card.style.opacity   = '0';
      card.style.transform = 'translateY(28px) scale(0.97)';
      card.style.transition = 'opacity 0.5s cubic-bezier(0.4,0,0.2,1), transform 0.5s cubic-bezier(0.34,1.56,0.64,1), box-shadow 0.3s ease';
      observer.observe(card);
    });
  }

  /* Order items — stagger */
  const orderItems = document.querySelectorAll('.order-item');
  orderItems.forEach((item, i) => {
    item.style.opacity = '0';
    item.style.transform = 'translateX(-20px)';
    item.style.transition = `opacity 0.45s ease ${i * 0.06}s, transform 0.45s cubic-bezier(0.34,1.56,0.64,1) ${i * 0.06}s`;
    setTimeout(() => {
      item.style.opacity = '1';
      item.style.transform = 'translateX(0)';
    }, 100 + i * 60);
  });

  /* Tryon panels — stagger */
  const tryonPanels = document.querySelectorAll('.tryon-panel');
  tryonPanels.forEach((panel, i) => {
    panel.style.opacity = '0';
    panel.style.transform = 'translateY(24px)';
    panel.style.transition = `opacity 0.5s ease ${i * 0.1}s, transform 0.5s cubic-bezier(0.34,1.56,0.64,1) ${i * 0.1}s`;
    setTimeout(() => {
      panel.style.opacity = '1';
      panel.style.transform = 'translateY(0)';
    }, 80 + i * 100);
  });

  /* Agent pipeline dots — pulse on load */
  document.querySelectorAll('.agent-dot').forEach((dot, i) => {
    dot.style.animationDelay = `${i * 0.3}s`;
  });

  /* Size badge — pop-in */
  const sizeBadge = document.querySelector('.size-badge');
  if (sizeBadge) {
    sizeBadge.style.animation = 'popIn 0.6s cubic-bezier(0.34,1.56,0.64,1) 0.4s both';
  }
});


/* ═══════════════════════════════════════
   3. RIPPLE EFFECT ON BUTTONS
   ═══════════════════════════════════════ */
document.addEventListener('click', function(e) {
  const btn = e.target.closest('.btn');
  if (!btn) return;
  const rect = btn.getBoundingClientRect();
  const ripple = document.createElement('span');
  const size = Math.max(rect.width, rect.height) * 2;
  ripple.style.cssText = `
    position:absolute;
    width:${size}px;height:${size}px;
    left:${e.clientX - rect.left - size/2}px;
    top:${e.clientY - rect.top - size/2}px;
    background:rgba(255,255,255,0.18);
    border-radius:50%;
    transform:scale(0);
    animation:rippleAnim 0.55s ease-out forwards;
    pointer-events:none;
    z-index:10;
  `;
  // Inject keyframes once
  if (!document.getElementById('ripple-style')) {
    const s = document.createElement('style');
    s.id = 'ripple-style';
    s.textContent = `@keyframes rippleAnim{to{transform:scale(1);opacity:0}}`;
    document.head.appendChild(s);
  }
  btn.style.position = 'relative';
  btn.style.overflow = 'hidden';
  btn.appendChild(ripple);
  setTimeout(() => ripple.remove(), 600);
});


/* ═══════════════════════════════════════
   4. SMOOTH CHIP SELECT INTERACTION
   ═══════════════════════════════════════ */
document.querySelectorAll('.chat-chip').forEach(chip => {
  chip.addEventListener('click', function() {
    // Brief press-down feedback
    this.style.transform = 'scale(0.94)';
    setTimeout(() => this.style.transform = '', 120);
  });
});


/* ═══════════════════════════════════════
   5. IMAGE POSITION CONTROLS (Results Page)
   ═══════════════════════════════════════ */
window.currentPositions = {};

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.card-img').forEach(img => {
    const oid = img.id.replace('img-', '');
    const savedPos = localStorage.getItem('img-pos-' + oid);
    if (savedPos) {
      img.style.objectPosition = savedPos;
      window.currentPositions[oid] = parseInt(savedPos.split(' ')[1]);
    } else {
      img.style.objectPosition = '50% 0%';
      window.currentPositions[oid] = 0;
    }
  });
});

function adjustImg(e, imgId, delta, oid) {
  e.stopPropagation(); e.preventDefault();
  const img = document.getElementById(imgId);
  let pos = window.currentPositions[oid] || 0;
  pos = Math.max(0, Math.min(100, pos + delta));
  window.currentPositions[oid] = pos;
  img.style.objectPosition = `50% ${pos}%`;
}

function fixImg(e, oid) {
  e.stopPropagation(); e.preventDefault();
  const pos = window.currentPositions[oid];
  if (pos !== undefined) {
    localStorage.setItem('img-pos-' + oid, `50% ${pos}%`);
    const btn = e.currentTarget;
    const oldText = btn.innerHTML;
    btn.innerHTML = '✅ Saved';
    btn.style.background = 'rgba(52,211,153,0.2)';
    setTimeout(() => {
      btn.innerHTML = oldText;
      btn.style.background = '';
    }, 2000);
  }
}


/* ═══════════════════════════════════════
   6. NAVBAR SCROLL SHADOW
   ═══════════════════════════════════════ */
(function() {
  const navbar = document.querySelector('.navbar');
  if (!navbar) return;
  const content = document.querySelector('.app-content');
  const target = content || window;

  function onScroll() {
    const scrollY = content ? content.scrollTop : window.scrollY;
    if (scrollY > 10) {
      navbar.style.boxShadow = '0 4px 30px rgba(0,0,0,0.4), 0 1px 0 rgba(167,139,250,0.15)';
    } else {
      navbar.style.boxShadow = 'none';
    }
  }
  target.addEventListener('scroll', onScroll);
})();


/* ═══════════════════════════════════════
   7. CURSOR GLOW TRAIL (subtle)
   ═══════════════════════════════════════ */
(function() {
  const glow = document.createElement('div');
  glow.style.cssText = `
    position:fixed;width:300px;height:300px;
    border-radius:50%;pointer-events:none;z-index:9999;
    background:radial-gradient(circle,rgba(167,139,250,0.06) 0%,transparent 70%);
    transform:translate(-50%,-50%);
    transition:left 0.15s ease,top 0.15s ease;
    will-change:left,top;
  `;
  document.body.appendChild(glow);
  document.addEventListener('mousemove', e => {
    glow.style.left = e.clientX + 'px';
    glow.style.top  = e.clientY + 'px';
  });
})();


/* ═══════════════════════════════════════
   8. PRICE ROW HOVER HIGHLIGHT
   ═══════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.price-row').forEach(row => {
    row.addEventListener('mouseenter', () => {
      row.style.paddingLeft = '0.8rem';
    });
    row.addEventListener('mouseleave', () => {
      row.style.paddingLeft = '';
    });
  });
});
