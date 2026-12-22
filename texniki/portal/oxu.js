// Daxili portaldan cədvəli YALNIZ OXUYAN skript (ümumi nümunə).
//
// Necə işlədilir: Claude daxili brauzerdə portal səhifəsini açır və bu faylın mətnini
// javascript_tool ilə olduğu kimi işlədir. Nəticə JSON mətnidir.
// Ayarlar (səhifə ünvanı, cədvəl seçicisi, sütun adları): bilik/portallar.md.
// İşlətməzdən əvvəl ayarı belə vermək olar:  globalThis.__PORTAL_AYAR__ = {setir: "...", sutunlar: [...]}
//
// QADAĞAN (test_portal.py yoxlayır): klik, forma göndərmə, dəyər yazma, şəbəkə sorğusu,
// səhifədən çıxma, yaddaşa (cookie/localStorage) yazma. Skript yalnız mətni oxuyur.
(function (doc, ayar) {
  const SETIR = ayar.setir || 'table tbody tr';
  const SUTUNLAR = ayar.sutunlar || ['tarix', 'isci', 'bolme', 'metn', 'status'];
  const HEDD = ayar.hedd || 300;          // bir xanada ən çox simvol
  const temiz = (s) => {
    const t = String(s || '').replace(/\s+/g, ' ').trim();
    return t.length > HEDD ? t.slice(0, HEDD) + '…' : t;
  };
  const setirler = Array.from(doc.querySelectorAll(SETIR))
    .map((tr) => Array.from(tr.querySelectorAll('td')).map((td) => temiz(td.textContent)))
    .filter((s) => s.length > 0);
  const qeydler = setirler.map((s) => {
    const q = {};
    SUTUNLAR.forEach((ad, i) => { q[ad] = s[i] || ''; });
    return q;
  });
  return JSON.stringify({ say: qeydler.length, qeydler: qeydler });
})(typeof document !== 'undefined' ? document : globalThis.__TEST_DOC__,
   globalThis.__PORTAL_AYAR__ || {});
