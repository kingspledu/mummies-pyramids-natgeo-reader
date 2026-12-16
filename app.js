(() => {
  const BOOK = window.BOOK_DATA;
  const SCENES = window.SCENES_DATA || [];
  const SCENE_MAP = Object.fromEntries(SCENES.map(s => [s.scene_id, s]));
  const MANIFEST = window.GENERATED_SCENES || {};
  const VOCAB = window.VOCAB_DATA || {};

  const STORE_KEY = 'mp_natgeo_reader_v1';
  const defaultState = {
    mode: 'page', // 'page' | 'spread' | 'scroll'
    chapter: 1,
    scene: 1,
    theme: 'paper',
    fontSize: 18,
    lineHeight: 1.65,
    vocabScale: 1.0,
    showIllust: true,
    showVocab: true,
    bookmarks: []
  };

  let state = { ...defaultState };
  try {
    const saved = JSON.parse(localStorage.getItem(STORE_KEY) || '{}');
    state = { ...defaultState, ...saved };
  } catch (_) {}

  const saveState = () => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(state)); } catch (_) {}
  };

  // DOM refs
  const $ = id => document.getElementById(id);
  const progressFill = $('progressFill');
  const pageStage = $('pageStage');
  const spreadStage = $('spreadStage');
  const scrollStage = $('scrollStage');
  const verseContainer = $('verseContainer');
  const pageBadge = $('pageBadge');
  const sceneRangeBadge = $('sceneRangeBadge');
  const sheetFolio = $('sheetFolio');
  const pageInput = $('pageInput');
  const pageSlider = $('pageSlider');
  const btnPrev = $('btnPrev');
  const btnNext = $('btnNext');
  const btnBookmark = $('btnBookmark');

  const spreadBook = $('spreadBook');
  const spreadImgFrame = $('spreadImgFrame');
  const spreadImg = $('spreadImg');
  const spreadImgPlaceholder = $('spreadImgPlaceholder');
  const placeholderText = $('placeholderText');
  const btnZoomReset = $('btnZoomReset');
  const spreadSection = $('spreadSection');
  const spreadCounter = $('spreadCounter');
  const spreadPageBadge = $('spreadPageBadge');
  const spreadVerseWrap = $('spreadVerseWrap');
  const spreadVerse = $('spreadVerse');
  const spreadFolio = $('spreadFolio');
  const spreadInput = $('spreadInput');
  const spreadSlider = $('spreadSlider');
  const spreadPrev = $('spreadPrev');
  const spreadNext = $('spreadNext');
  const spreadBookmark = $('spreadBookmark');

  const btnFsMenu = $('btnFsMenu');
  const btnFullscreen = $('btnFullscreen');
  const fullscreenLabel = $('fullscreenLabel');
  const btnIllust = $('btnIllust');
  const btnVocab = $('btnVocab');
  const vocabPopover = $('vocabPopover');
  const toastEl = $('toast');

  let toastTimer = null;
  function showToast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  }

  // Update brand progress pill
  const genCount = Object.keys(MANIFEST).length;
  $('brandProgress').textContent = `${genCount} / ${SCENES.length} Scenes · 1:1 NatGeo`;

  // Escape HTML & decorate vocabulary words (click-only popup)
  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, m => ({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[m]));
  }

  function decorateText(rawText) {
    let text = rawText;
    let speakerHtml = '';
    const m = text.match(/^(Jack and Annie|Jack|Annie):\s*(.*)$/);
    if (m) {
      speakerHtml = `<span class="speaker-pill">${escapeHtml(m[1])}</span>`;
      text = m[2];
    }
    const safe = escapeHtml(text);
    const tokens = safe.split(/([A-Za-z]+)/);
    const out = tokens.map(tok => {
      const low = tok.toLowerCase();
      const entry = VOCAB[low];
      if (entry) {
        const cls = entry.cat === 'proper' ? 'vocab-word vocab-proper' : 'vocab-word';
        return `<span class="${cls}" data-word="${low}">${tok}</span>`;
      }
      return tok;
    }).join('');
    return speakerHtml + out;
  }

  function getIllustrationUrl(sceneId) {
    const entry = MANIFEST[sceneId];
    if (!entry) return null;
    if (entry === true) return `illustrations/${sceneId}.webp`;
    return `illustrations/${entry}`;
  }

  function renderChapterHtml(ch) {
    let html = `
      <div class="chapter-banner">
        <div class="chapter-label">${escapeHtml(ch.label)}</div>
        <h2 class="chapter-title">${escapeHtml(ch.title)}</h2>
      </div>
    `;
    for (const blk of ch.blocks) {
      if (blk.type === 'subheading') {
        html += `<h3 class="subheading-title">${escapeHtml(blk.text)}</h3>`;
      } else if (blk.type === 'research_list') {
        html += `<div class="research-list-box"><ul>${blk.items.map(it => `<li>${decorateText(it)}</li>`).join('')}</ul></div>`;
      } else if (blk.type === 'paragraph') {
        for (const sid of blk.scene_ids) {
          const sc = SCENE_MAP[sid];
          if (!sc) continue;
          const imgUrl = getIllustrationUrl(sid);
          html += `<div class="scene-block" id="scene-${sc.sentence_num}" data-scene="${sc.sentence_num}">`;
          if (state.showIllust && imgUrl) {
            html += `
              <figure class="scene-figure" data-open-spread="${sc.sentence_num}" title="클릭하여 가로모드에서 크게 보기">
                <img src="${imgUrl}" alt="Scene #${sc.sentence_num}" loading="lazy" />
                <figcaption class="scene-figcap">#${sc.sentence_num} · 1:1</figcaption>
              </figure>
            `;
          }
          html += `
            <div class="scene-text">
              <span class="scene-num-tag" data-open-spread="${sc.sentence_num}" title="가로모드에서 이 문장 보기">#${sc.sentence_num}</span>${decorateText(sc.text)}
            </div>
          </div>`;
        }
      }
    }
    return html;
  }

  // Render Page (Chapter) View
  function renderPageMode() {
    const ch = BOOK.chapters[state.chapter - 1] || BOOK.chapters[0];
    state.chapter = ch.index;
    pageBadge.textContent = `Section ${ch.index} / ${BOOK.total_chapters}`;
    sceneRangeBadge.textContent = `Sentences #${ch.scene_start}–#${ch.scene_end}`;
    sheetFolio.textContent = String(ch.index);
    pageInput.value = ch.index;
    pageSlider.value = ch.index;
    btnPrev.disabled = ch.index <= 1;
    btnNext.disabled = ch.index >= BOOK.total_chapters;
    verseContainer.innerHTML = renderChapterHtml(ch);
    progressFill.style.width = `${(ch.index / BOOK.total_chapters) * 100}%`;
    updateBookmarkIcons();
    window.scrollTo({ top: 0, behavior: 'instant' });
    saveState();
  }

  // Render Landscape Spread View (1 Sentence = 1 Spread)
  let imgScale = 1, imgTx = 0, imgTy = 0;
  function applySpreadImgZoom() {
    if (imgScale <= 1.01) {
      imgScale = 1; imgTx = 0; imgTy = 0;
      btnZoomReset.classList.add('hidden');
    } else {
      const r = spreadImgFrame.getBoundingClientRect();
      const maxX = (r.width * (imgScale - 1)) / 2;
      const maxY = (r.height * (imgScale - 1)) / 2;
      imgTx = Math.max(-maxX, Math.min(maxX, imgTx));
      imgTy = Math.max(-maxY, Math.min(maxY, imgTy));
      btnZoomReset.textContent = `${imgScale.toFixed(1)}× ↺`;
      btnZoomReset.classList.remove('hidden');
    }
    spreadImg.style.transform = `translate3d(${imgTx}px, ${imgTy}px, 0) scale(${imgScale})`;
  }
  function resetSpreadZoom() {
    imgScale = 1; imgTx = 0; imgTy = 0;
    applySpreadImgZoom();
  }

  function renderSpreadMode() {
    const idx = Math.max(1, Math.min(SCENES.length, state.scene));
    state.scene = idx;
    const sc = SCENES[idx - 1];
    state.chapter = sc.chapter_index;
    resetSpreadZoom();

    const imgUrl = getIllustrationUrl(sc.scene_id);
    if (imgUrl) {
      spreadImg.src = imgUrl;
      spreadImg.classList.remove('hidden');
      spreadImgPlaceholder.classList.add('hidden');
    } else {
      spreadImg.removeAttribute('src');
      spreadImg.classList.add('hidden');
      placeholderText.textContent = `Scene #${sc.sentence_num} (${sc.scene_id}) — 1:1 NatGeo 실사 삽화 생성 예정`;
      spreadImgPlaceholder.classList.remove('hidden');
    }

    spreadSection.textContent = sc.chapter_title;
    spreadCounter.textContent = `Scene ${idx} / ${SCENES.length}`;
    spreadPageBadge.textContent = `Sentence #${sc.sentence_num}`;
    spreadFolio.textContent = String(idx);
    spreadInput.value = idx;
    spreadSlider.value = idx;
    spreadPrev.disabled = idx <= 1;
    spreadNext.disabled = idx >= SCENES.length;

    let inner = '';
    if (sc.subheading) {
      inner += `<div class="spread-subh">${escapeHtml(sc.subheading)}</div>`;
    }
    inner += `<div class="spread-sentence-body">${decorateText(sc.text)}</div>`;
    spreadVerse.innerHTML = inner;
    spreadVerseWrap.scrollTop = 0;
    progressFill.style.width = `${(idx / SCENES.length) * 100}%`;
    updateBookmarkIcons();
    saveState();
  }

  // Render Scroll View
  let scrollRendered = false;
  function renderScrollMode(force = false) {
    if (!scrollRendered || force) {
      scrollStage.innerHTML = BOOK.chapters.map(ch =>
        `<article class="scroll-chapter-card" id="scroll-ch-${ch.index}">${renderChapterHtml(ch)}</article>`
      ).join('');
      scrollRendered = true;
    }
    const target = document.getElementById(`scroll-ch-${state.chapter}`);
    if (target) target.scrollIntoView({ behavior: 'instant' });
    progressFill.style.width = `${(state.chapter / BOOK.total_chapters) * 100}%`;
    saveState();
  }

  // Switch Mode with Chapter <-> Scene auto sync
  function setMode(newMode) {
    if (newMode === 'spread' && state.mode !== 'spread') {
      const ch = BOOK.chapters[state.chapter - 1];
      if (ch && (state.scene < ch.scene_start || state.scene > ch.scene_end)) {
        state.scene = ch.scene_start;
      }
    }
    state.mode = newMode;
    document.body.classList.toggle('spread-mode', newMode === 'spread');
    pageStage.classList.toggle('hidden', newMode !== 'page');
    spreadStage.classList.toggle('hidden', newMode !== 'spread');
    scrollStage.classList.toggle('hidden', newMode !== 'scroll');

    document.querySelectorAll('.mode-btn').forEach(b => b.classList.toggle('active', b.dataset.mode === newMode));
    if (newMode === 'page') renderPageMode();
    else if (newMode === 'spread') renderSpreadMode();
    else renderScrollMode();
    saveState();
  }

  // Fullscreen decoupled from OS fullscreenchange (prevents pull-down exit)
  let isImmersiveFs = false;
  function setFullscreenState(active) {
    isImmersiveFs = active;
    document.body.classList.toggle('is-fullscreen', active);
    if (!active) document.body.classList.remove('fs-menu-open');
    btnFsMenu.classList.toggle('hidden', !active);
    fullscreenLabel.textContent = active ? '종료' : '전체화면';
    btnFullscreen.classList.toggle('active', active);
    if (active && state.mode !== 'spread') {
      setMode('spread');
    }
  }

  btnFullscreen.addEventListener('click', () => {
    const next = !isImmersiveFs;
    setFullscreenState(next);
    if (next) {
      document.documentElement.requestFullscreen?.().catch(() => {});
    } else if (document.fullscreenElement) {
      document.exitFullscreen?.().catch(() => {});
    }
  });

  btnFsMenu.addEventListener('click', () => {
    document.body.classList.toggle('fs-menu-open');
  });

  // Pinch-to-Zoom (1x - 4x), Panning, Double-tap, Ctrl+Wheel
  let pinchDist = 0, pinchScale = 1, panX = 0, panY = 0, oTx = 0, oTy = 0, panning = false, lastTap = 0;
  spreadImgFrame.addEventListener('touchstart', e => {
    if (e.touches.length === 2) {
      e.preventDefault();
      panning = false;
      pinchDist = Math.hypot(e.touches[1].clientX - e.touches[0].clientX, e.touches[1].clientY - e.touches[0].clientY);
      pinchScale = imgScale;
    } else if (e.touches.length === 1) {
      const now = Date.now();
      if (now - lastTap < 280) {
        e.preventDefault();
        imgScale = imgScale > 1.05 ? 1 : 2.2;
        applySpreadImgZoom();
        lastTap = 0;
        return;
      }
      lastTap = now;
      if (imgScale > 1) {
        panning = true;
        panX = e.touches[0].clientX;
        panY = e.touches[0].clientY;
        oTx = imgTx;
        oTy = imgTy;
      }
    }
  }, { passive: false });

  spreadImgFrame.addEventListener('touchmove', e => {
    if (e.touches.length === 2 && pinchDist > 0) {
      e.preventDefault();
      const d = Math.hypot(e.touches[1].clientX - e.touches[0].clientX, e.touches[1].clientY - e.touches[0].clientY);
      imgScale = Math.max(1, Math.min(4, pinchScale * (d / pinchDist)));
      applySpreadImgZoom();
    } else if (e.touches.length === 1 && panning && imgScale > 1) {
      e.preventDefault();
      imgTx = oTx + (e.touches[0].clientX - panX);
      imgTy = oTy + (e.touches[0].clientY - panY);
      applySpreadImgZoom();
    }
  }, { passive: false });

  spreadImgFrame.addEventListener('touchend', () => { panning = false; pinchDist = 0; });
  spreadImgFrame.addEventListener('dblclick', () => {
    imgScale = imgScale > 1.05 ? 1 : 2.2;
    applySpreadImgZoom();
  });
  spreadImgFrame.addEventListener('wheel', e => {
    if (!e.ctrlKey && !e.metaKey) return;
    e.preventDefault();
    imgScale = Math.max(1, Math.min(4, imgScale * (e.deltaY < 0 ? 1.12 : 0.89)));
    applySpreadImgZoom();
  }, { passive: false });
  btnZoomReset.addEventListener('click', resetSpreadZoom);

  // Horizontal Swipe in Spread Mode (with vertical scroll guard)
  let touchStartX = 0, touchStartY = 0;
  spreadBook.addEventListener('touchstart', e => {
    if (e.touches.length === 1) {
      touchStartX = e.touches[0].clientX;
      touchStartY = e.touches[0].clientY;
    }
  }, { passive: true });
  spreadBook.addEventListener('touchend', e => {
    if (imgScale > 1 || e.touches.length > 0) return;
    const dx = e.changedTouches[0].clientX - touchStartX;
    const dy = e.changedTouches[0].clientY - touchStartY;
    if (Math.abs(dx) < 60 || Math.abs(dx) < Math.abs(dy) * 1.8) return;
    if (dx < 0 && state.scene < SCENES.length) { state.scene++; renderSpreadMode(); }
    else if (dx > 0 && state.scene > 1) { state.scene--; renderSpreadMode(); }
  }, { passive: true });

  // Keyboard Navigation
  document.addEventListener('keydown', e => {
    if (['INPUT', 'TEXTAREA'].includes(document.activeElement?.tagName)) return;
    if (e.key === 'Escape') {
      if (!vocabPopover.classList.contains('hidden')) { vocabPopover.classList.add('hidden'); return; }
      if ($('searchModal').classList.contains('open')) { closeSearch(); return; }
      if ($('tocDrawer').classList.contains('open')) { closeDrawer(); return; }
      if (isImmersiveFs) {
        setFullscreenState(false);
        if (document.fullscreenElement) document.exitFullscreen?.().catch(() => {});
      }
      return;
    }
    if (state.mode === 'spread') {
      if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault();
        if (state.scene < SCENES.length) { state.scene++; renderSpreadMode(); }
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        if (state.scene > 1) { state.scene--; renderSpreadMode(); }
      }
    } else if (state.mode === 'page') {
      if (e.key === 'ArrowRight' && state.chapter < BOOK.total_chapters) { state.chapter++; renderPageMode(); }
      else if (e.key === 'ArrowLeft' && state.chapter > 1) { state.chapter--; renderPageMode(); }
    }
  });

  // Click-Only Vocab Popover
  document.addEventListener('click', e => {
    const spreadTrigger = e.target.closest('[data-open-spread]');
    if (spreadTrigger && !e.target.closest('.vocab-word')) {
      state.scene = parseInt(spreadTrigger.dataset.openSpread, 10) || 1;
      setMode('spread');
      return;
    }
    const vw = e.target.closest('.vocab-word');
    if (vw && state.showVocab) {
      const key = vw.dataset.word;
      const entry = VOCAB[key];
      if (!entry) return;
      const catLabel = entry.cat === 'proper' ? '고유명사·발음주의' : entry.cat === 'egypt' ? '이집트 핵심어' : '초등 2–3학년';
      const tierBadge = entry.tier ? `★${entry.tier} · 상위 ${entry.topPct}%` : '';
      const sayHtml = escapeHtml(entry.say || '').replace(/([A-Z]{2,})/g, '<span class="vp-stress">$1</span>');
      vocabPopover.innerHTML = `
        <div class="vp-head">
          <div><span class="vp-word">${escapeHtml(entry.word)}</span><span class="vp-pos">${escapeHtml(entry.pos)}</span></div>
          <span class="vp-cat">${tierBadge ? `${tierBadge} · ` : ''}${catLabel}</span>
        </div>
        <div class="vp-say-row">
          <span class="vp-say">${sayHtml}</span>
          <button class="vp-speak" type="button" data-speak="${escapeHtml(entry.word)}" title="원어민 발음 듣기">🔊 듣기</button>
        </div>
        <div class="vp-ko">${escapeHtml(entry.ko)}</div>
        <div class="vp-en">${escapeHtml(entry.en)}</div>
      `;
      vocabPopover.classList.remove('hidden');
      const rect = vw.getBoundingClientRect();
      const popRect = vocabPopover.getBoundingClientRect();
      let left = Math.max(12, Math.min(window.innerWidth - popRect.width - 12, rect.left));
      let top = rect.bottom + 8;
      if (top + popRect.height > window.innerHeight - 12) {
        top = Math.max(12, rect.top - popRect.height - 8);
      }
      vocabPopover.style.left = `${left}px`;
      vocabPopover.style.top = `${top}px`;
      return;
    }
    const spkBtn = e.target.closest('[data-speak]');
    if (spkBtn) {
      e.stopPropagation();
      try {
        window.speechSynthesis?.cancel();
        const u = new SpeechSynthesisUtterance(spkBtn.dataset.speak);
        u.lang = 'en-US';
        u.rate = 0.88;
        window.speechSynthesis?.speak(u);
      } catch (_) {}
      return;
    }
    if (!e.target.closest('#vocabPopover')) {
      vocabPopover.classList.add('hidden');
    }
    if (!e.target.closest('#settingsPopover') && !e.target.closest('#btnSettings')) {
      $('settingsPopover').classList.add('hidden');
    }
  });

  // Topbar Buttons
  document.querySelectorAll('.mode-btn').forEach(b => b.addEventListener('click', () => setMode(b.dataset.mode)));
  $('bookBrand').addEventListener('click', () => { state.chapter = 1; state.scene = 1; setMode(state.mode); });

  btnIllust.addEventListener('click', () => {
    state.showIllust = !state.showIllust;
    btnIllust.classList.toggle('active', state.showIllust);
    if (state.mode === 'page') renderPageMode();
    else if (state.mode === 'scroll') renderScrollMode(true);
    saveState();
  });

  btnVocab.addEventListener('click', () => {
    state.showVocab = !state.showVocab;
    btnVocab.classList.toggle('active', state.showVocab);
    document.body.classList.toggle('vocab-off', !state.showVocab);
    vocabPopover.classList.add('hidden');
    saveState();
  });

  // Page & Spread Nav Controls
  btnPrev.addEventListener('click', () => { if (state.chapter > 1) { state.chapter--; renderPageMode(); } });
  btnNext.addEventListener('click', () => { if (state.chapter < BOOK.total_chapters) { state.chapter++; renderPageMode(); } });
  pageInput.addEventListener('change', () => { state.chapter = Math.max(1, Math.min(BOOK.total_chapters, +pageInput.value || 1)); renderPageMode(); });
  pageSlider.addEventListener('input', () => { state.chapter = +pageSlider.value; renderPageMode(); });

  spreadPrev.addEventListener('click', () => { if (state.scene > 1) { state.scene--; renderSpreadMode(); } });
  spreadNext.addEventListener('click', () => { if (state.scene < SCENES.length) { state.scene++; renderSpreadMode(); } });
  spreadInput.addEventListener('change', () => { state.scene = Math.max(1, Math.min(SCENES.length, +spreadInput.value || 1)); renderSpreadMode(); });
  spreadSlider.addEventListener('input', () => { state.scene = +spreadSlider.value; renderSpreadMode(); });

  // Copy Buttons
  $('btnCopy').addEventListener('click', () => {
    const ch = BOOK.chapters[state.chapter - 1];
    const txt = SCENES.filter(s => s.chapter_index === ch.index).map(s => s.text).join('\n');
    navigator.clipboard?.writeText(txt).then(() => showToast('섹션 원문이 복사되었습니다'));
  });
  $('spreadCopy').addEventListener('click', () => {
    const sc = SCENES[state.scene - 1];
    navigator.clipboard?.writeText(sc.text).then(() => showToast(`문장 #${sc.sentence_num} 원문이 복사되었습니다`));
  });

  // Bookmarks
  function toggleBookmark(sceneNum) {
    const i = state.bookmarks.indexOf(sceneNum);
    if (i >= 0) { state.bookmarks.splice(i, 1); showToast(`#${sceneNum} 북마크 해제`); }
    else { state.bookmarks.push(sceneNum); state.bookmarks.sort((a,b) => a - b); showToast(`#${sceneNum} 북마크 저장`); }
    updateBookmarkIcons();
    renderBookmarks();
    saveState();
  }
  function updateBookmarkIcons() {
    const ch = BOOK.chapters[state.chapter - 1];
    btnBookmark.classList.toggle('bookmarked', ch && state.bookmarks.includes(ch.scene_start));
    spreadBookmark.classList.toggle('bookmarked', state.bookmarks.includes(state.scene));
    $('bookmarkCount').textContent = String(state.bookmarks.length);
  }
  btnBookmark.addEventListener('click', () => {
    const ch = BOOK.chapters[state.chapter - 1];
    if (ch) toggleBookmark(ch.scene_start);
  });
  spreadBookmark.addEventListener('click', () => toggleBookmark(state.scene));

  // TOC & Bookmarks Drawer
  function renderToc(filter = '') {
    const q = filter.trim().toLowerCase();
    $('tocList').innerHTML = BOOK.chapters
      .filter(ch => !q || ch.title.toLowerCase().includes(q) || ch.label.toLowerCase().includes(q))
      .map(ch => `
        <div class="toc-item ${ch.index === state.chapter ? 'active' : ''}" data-ch="${ch.index}">
          <div>
            <div>${escapeHtml(ch.title)}</div>
            <div class="toc-sub">Sentences #${ch.scene_start}–#${ch.scene_end}</div>
          </div>
          <span class="toc-sub">${ch.index}</span>
        </div>
      `).join('');
  }
  function renderBookmarks() {
    const el = $('bookmarkList');
    if (!state.bookmarks.length) {
      el.innerHTML = `<div style="padding:18px;color:var(--text-muted);font-size:0.86rem;">저장된 북마크가 없습니다.</div>`;
      return;
    }
    el.innerHTML = state.bookmarks.map(num => {
      const sc = SCENES[num - 1];
      if (!sc) return '';
      return `<div class="toc-item" data-bm-scene="${num}">
        <div>
          <div>#${num} · ${escapeHtml(sc.text.slice(0, 46))}…</div>
          <div class="toc-sub">${escapeHtml(sc.chapter_title)}</div>
        </div>
      </div>`;
    }).join('');
  }
  function openDrawer() {
    renderToc($('tocFilter').value);
    renderBookmarks();
    $('drawerBackdrop').classList.add('open');
    $('tocDrawer').classList.add('open');
  }
  function closeDrawer() {
    $('drawerBackdrop').classList.remove('open');
    $('tocDrawer').classList.remove('open');
  }
  $('btnToc').addEventListener('click', openDrawer);
  $('closeToc').addEventListener('click', closeDrawer);
  $('drawerBackdrop').addEventListener('click', closeDrawer);
  $('tocFilter').addEventListener('input', e => renderToc(e.target.value));
  $('tocList').addEventListener('click', e => {
    const it = e.target.closest('[data-ch]');
    if (!it) return;
    state.chapter = +it.dataset.ch;
    const ch = BOOK.chapters[state.chapter - 1];
    if (ch) state.scene = ch.scene_start;
    setMode(state.mode);
    closeDrawer();
  });
  $('bookmarkList').addEventListener('click', e => {
    const it = e.target.closest('[data-bm-scene]');
    if (!it) return;
    state.scene = +it.dataset.bmScene;
    setMode('spread');
    closeDrawer();
  });
  $('tabToc').addEventListener('click', () => {
    $('tabToc').classList.add('active'); $('tabBookmarks').classList.remove('active');
    $('tocList').classList.remove('hidden'); $('tocFilterWrap').classList.remove('hidden');
    $('bookmarkList').classList.add('hidden');
  });
  $('tabBookmarks').addEventListener('click', () => {
    $('tabBookmarks').classList.add('active'); $('tabToc').classList.remove('active');
    $('bookmarkList').classList.remove('hidden');
    $('tocList').classList.add('hidden'); $('tocFilterWrap').classList.add('hidden');
  });

  // Search Modal
  function openSearch() {
    $('searchModal').classList.add('open');
    setTimeout(() => $('searchInput').focus(), 40);
  }
  function closeSearch() { $('searchModal').classList.remove('open'); }
  $('btnSearch').addEventListener('click', openSearch);
  $('closeSearch').addEventListener('click', closeSearch);
  $('searchModal').addEventListener('click', e => { if (e.target === $('searchModal')) closeSearch(); });
  $('clearSearch').addEventListener('click', () => { $('searchInput').value = ''; runSearch(''); });
  $('searchInput').addEventListener('input', e => runSearch(e.target.value));
  function runSearch(q) {
    const query = q.trim();
    $('clearSearch').classList.toggle('hidden', !query);
    if (!query) {
      $('searchMeta').textContent = '검색어를 입력하면 566개 원문 전체에서 즉시 찾습니다.';
      $('searchResults').innerHTML = '';
      return;
    }
    const re = new RegExp(query.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
    const hits = SCENES.filter(s => re.test(s.text));
    $('searchMeta').textContent = `"${query}" 검색 결과: ${hits.length}개 문장`;
    $('searchResults').innerHTML = hits.slice(0, 60).map(s => `
      <div class="search-hit" data-hit-scene="${s.sentence_num}">
        <div class="search-hit-meta">Scene #${s.sentence_num} · ${escapeHtml(s.chapter_title)}</div>
        <div>${escapeHtml(s.text).replace(re, m => `<mark>${m}</mark>`)}</div>
      </div>
    `).join('');
  }
  $('searchResults').addEventListener('click', e => {
    const hit = e.target.closest('[data-hit-scene]');
    if (!hit) return;
    state.scene = +hit.dataset.hitScene;
    closeSearch();
    setMode('spread');
  });

  // Settings (Theme, Font 12-70pt, LineHeight, Vocab Scale 0.8-8.0x)
  function applyVisualSettings() {
    document.documentElement.setAttribute('data-theme', state.theme);
    document.documentElement.style.setProperty('--reader-font-size', `${state.fontSize}pt`);
    document.documentElement.style.setProperty('--reader-line-height', String(state.lineHeight));
    document.documentElement.style.setProperty('--vocab-scale', String(state.vocabScale));
    $('fontSizeVal').textContent = `${state.fontSize}pt`;
    $('fontRange').value = state.fontSize;
    $('lineHeightVal').textContent = state.lineHeight.toFixed(2);
    $('lhRange').value = state.lineHeight;
    $('vocabScaleVal').textContent = `${state.vocabScale.toFixed(1)}×`;
    $('vsRange').value = state.vocabScale;
    document.querySelectorAll('.theme-pill').forEach(p => p.classList.toggle('active', p.dataset.themeVal === state.theme));
    btnIllust.classList.toggle('active', state.showIllust);
    btnVocab.classList.toggle('active', state.showVocab);
    document.body.classList.toggle('vocab-off', !state.showVocab);
    saveState();
  }
  $('btnSettings').addEventListener('click', () => $('settingsPopover').classList.toggle('hidden'));
  document.querySelectorAll('.theme-pill').forEach(p => p.addEventListener('click', () => { state.theme = p.dataset.themeVal; applyVisualSettings(); }));
  $('fontRange').addEventListener('input', e => { state.fontSize = +e.target.value; applyVisualSettings(); });
  $('fontDec').addEventListener('click', () => { state.fontSize = Math.max(12, state.fontSize - 1); applyVisualSettings(); });
  $('fontInc').addEventListener('click', () => { state.fontSize = Math.min(70, state.fontSize + 1); applyVisualSettings(); });
  $('lhRange').addEventListener('input', e => { state.lineHeight = +e.target.value; applyVisualSettings(); });
  $('lhDec').addEventListener('click', () => { state.lineHeight = Math.max(1.35, +(state.lineHeight - 0.05).toFixed(2)); applyVisualSettings(); });
  $('lhInc').addEventListener('click', () => { state.lineHeight = Math.min(2.1, +(state.lineHeight + 0.05).toFixed(2)); applyVisualSettings(); });
  $('vsRange').addEventListener('input', e => { state.vocabScale = +e.target.value; applyVisualSettings(); });
  $('vsDec').addEventListener('click', () => { state.vocabScale = Math.max(0.8, +(state.vocabScale - 0.2).toFixed(1)); applyVisualSettings(); });
  $('vsInc').addEventListener('click', () => { state.vocabScale = Math.min(8.0, +(state.vocabScale + 0.2).toFixed(1)); applyVisualSettings(); });

  // Deep-link hash support: #scene=44 or #chapter=3
  function applyHash() {
    const h = location.hash || '';
    const ms = h.match(/scene=(\d+)/);
    const mc = h.match(/chapter=(\d+)/);
    if (ms) {
      state.scene = Math.max(1, Math.min(SCENES.length, +ms[1]));
      setMode('spread');
      return true;
    }
    if (mc) {
      state.chapter = Math.max(1, Math.min(BOOK.total_chapters, +mc[1]));
      setMode('page');
      return true;
    }
    return false;
  }
  window.addEventListener('hashchange', applyHash);

  applyVisualSettings();
  if (!applyHash()) setMode(state.mode);
})();
