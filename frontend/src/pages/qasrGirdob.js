// Bosh kadr videosining takror (pavtor) qatlami. Sahifa tepasida qimirlamay turganda videoning gulbargli qismi
// (QasrVideo.jsx: AYLANISH) qayta-qayta o'ynaydi; aylantirilganda video aylantirishga bog'lanadi.
//
// Uzilishsiz takror (ega, 2026-12-07: «videodagi uzilib qolganday joyini to'g'irlasa bo'ladimi — takrorlanish
// effektini»): bitta video bilan oxiridan boshiga sakraganda brauzer kadrni qayta o'qiguncha tasvir bir lahza qotadi.
// Shuning uchun IKKITA video ishlaydi: ikkinchisi oldindan qism boshida tayyor turadi; birinchisi oxiriga
// yaqinlashganda ikkinchisi o'ynay boshlaydi va ikkalasi HARAKATDA turib bir-biriga eriydi (OTISH), keyin rollar
// almashadi. Kadrlar WebGL tuvalda aralashtiriladi.
// Takror paytida kamera sekin chekinadi (bulut kichrayadi) — `kattalik(vaqt)` har kadrni shu marta kattalashtiradi.
//
// Ishlatish (QasrVideo.jsx):
//   const q = girdobYarat(tuval, [asosiy, ikkinchi], { takror: [A, B], kattalik, chek, tayyor })
//   q.rejim('takror')   // sahifa tepasida — takrorni o'zi boshqaradi
//   q.rejim('sur')      // aylantirilmoqda — `asosiy` videoni QasrVideo suradi (currentTime), bu yer faqat chizadi
//   q.yop()
// WebGL yo'q yoki kadr tuvalga olinmasa null / hech narsa qilmaydi — QasrVideo oddiy video bilan ishlaydi.

const VS = `
attribute vec2 aP;
void main(){ gl_Position = vec4(aP, 0., 1.); }`

const FS = `
precision mediump float;
uniform sampler2D uYangi, uEski;
uniform vec2 uEkran;        // tuval o'lchami (piksel)
uniform float uNisbat;      // video eni / bo'yi
uniform float uOtish;       // 0 — faqat eski kadr, 1 — faqat yangi
uniform float uKatY, uKatE; // yangi va eski kadrning kattalashtirishi (kamera chekinishini to'ldirish)
uniform float uKeng;        // tik ekranda kadr qanchaga kamroq cho'ziladi (1 — oddiy cover)
const vec2 MARKAZ = vec2(.5, .49);   // kamera chekinish markazi (videodan o'lchangan)

// Ekran nuqtasi -> video koordinatasi (object-fit: cover, markazda)
vec2 qopla(vec2 s){
  float e = uEkran.x / uEkran.y;
  if (e > uNisbat) s.y = .5 + (s.y - .5) * uNisbat / e;
  else s.x = .5 + (s.x - .5) * e / uNisbat;
  return s;
}
void main(){
  vec2 s = gl_FragCoord.xy / uEkran; s.y = 1. - s.y;
  vec2 uv = qopla(s);
  // tik ekranda kadr faqat eniga kamroq kattalashtiriladi — bo'yiga butun ekranni to'ldiradi (pastda fonsiz joy qolmaydi)
  uv.x = .5 + (uv.x - .5) * uKeng;
  vec2 tY = MARKAZ + (uv - MARKAZ) / uKatY;
  vec3 col = texture2D(uYangi, tY).rgb;
  if (uOtish < 1.) col = mix(texture2D(uEski, MARKAZ + (uv - MARKAZ) / uKatE).rgb, col, uOtish);
  // tik ekranda kadr ekrandan qisqaroq — pastki cheti fonga yumshoq eriydi (u yerda LIBOSA so'z-belgisi turadi)
  gl_FragColor = vec4(col, 1.);
}`

// Tik ekranda kadr qancha kamroq kattalashtiriladi (gulbargSahna.js girdob markazini ham shunga moslaydi)
// Faqat eniga qo'llanadi: avval kadr bo'yiga ham kichrayib, ekranning pastki qismi fonsiz qorong'i qolardi (egasi, 2026-12-07:
// «yarmi ko'rinmay qolgan», «nega hali ham fon ko'rinmaydi»); endi bo'yiga to'liq, eniga 10% kengroq (gulbarg dog'larida sezilmaydi)
export const kengKoef = (eni, boyi) => (eni / boyi < 0.8 ? 1.1 : 1)

// ikki nusxa bir-biriga eriydigan vaqt (s). 0.5 edi: 1.2 s lik takrorning ~40% ida ikki xil kadr ustma-ust turib,
// gulbarglar qo'shaloq ko'rinib loyqalanardi (egasi, 2026-12-11: «loyqalik bor»). 0.2 s — ulanish baribir silliq, ustma-ust holat ~17%.
const OTISH = 0.2

export function girdobYarat(canvas, videolar, { takror, kattalik, chek, tayyor }) {
  const gl = canvas.getContext('webgl', { alpha: false, antialias: false, preserveDrawingBuffer: false })
  if (!gl) return null

  const yig = (tur, manba) => { const s = gl.createShader(tur); gl.shaderSource(s, manba); gl.compileShader(s); return s }
  const p = gl.createProgram()
  gl.attachShader(p, yig(gl.VERTEX_SHADER, VS)); gl.attachShader(p, yig(gl.FRAGMENT_SHADER, FS))
  gl.bindAttribLocation(p, 0, 'aP')
  gl.linkProgram(p)
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) return null
  gl.useProgram(p)

  // Butun ekranni qoplaydigan ikki uchburchak
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)

  // Ikki tekstura: tex[y] — ko'rinadigan (yangi) kadr, tex[1 - y] — eriyotgan (eski) kadr.
  // O'lchami 2 ning darajasi emas — CLAMP va LINEAR (mipmap'siz).
  const tekstura = () => {
    const t = gl.createTexture()
    gl.bindTexture(gl.TEXTURE_2D, t)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    return t
  }
  const tex = [tekstura(), tekstura()]
  const kat = [1, 1]          // har teksturadagi kadrning kattalashtirishi
  const oxirgi = [-1, -1]     // har teksturaga oxirgi yozilgan video vaqti
  let y = 0

  const u = (n) => gl.getUniformLocation(p, n)
  const uEkran = u('uEkran'), uNisbat = u('uNisbat'), uOtish = u('uOtish'), uKatY = u('uKatY'), uKatE = u('uKatE'), uKeng = u('uKeng')
  gl.uniform1i(u('uYangi'), 0); gl.uniform1i(u('uEski'), 1)

  // Video past aniqlikda (856×478) — tuvalni ekranning haqiqiy pikselida chizishning foydasi yo'q.
  // Tik ekranda (telefon) cover kadrning faqat o'rtadagi ~chorak enini ko'rsatib, uni ~2 baravar cho'zardi — bulut loyqa
  // oq dog'larga aylanardi (egasi, 2026-12-07). Shuning uchun telefonda kadr 22% kamroq kattalashtiriladi: zal kengroq
  // ko'rinadi, tasvir tiniqroq; kadr tepaga taqaladi, pastdagi bo'sh joy fonga eriydi.
  // Tuval ekranning haqiqiy piksellarida (devicePixelRatio, ko'pi bilan 2): oldin CSS o'lchamida edi — 1.5–2 zichlikli
  // ekranlarda (noutbuk, telefon) butun bosh kadr videosi ikki baravar past aniqlikda chizilib, xira ko'rinardi (2026-12-11).
  const olcham = () => {
    const zich = Math.min(window.devicePixelRatio || 1, 2)
    canvas.width = Math.round(window.innerWidth * zich); canvas.height = Math.round(window.innerHeight * zich)
    gl.viewport(0, 0, canvas.width, canvas.height)
    gl.uniform2f(uEkran, canvas.width, canvas.height)
    gl.uniform1f(uKeng, kengKoef(canvas.width, canvas.height))
  }
  olcham()

  const [A, B] = takror
  const [asosiy, ikkinchi] = videolar
  let rejim = 'takror'
  let manba = asosiy          // tex[y] ga kadr beradigan video
  let eskiManba = null        // erish paytida tex[1 - y] ga kadr berib turadigan video (harakatda eriydi)
  let otish = 1, kutilmoqda = false, bor = false, toxta = false, ijroYoq = false, kadr = 0

  // Video kadri o'zgargan bo'lsa — teksturaga yoziladi. false: kadr olinmadi (brauzer cheklovi).
  const yoz = (v, i) => {
    if (v.readyState < 2 || v.seeking || v.currentTime === oxirgi[i]) return true
    gl.activeTexture(i === y ? gl.TEXTURE0 : gl.TEXTURE1)
    gl.bindTexture(gl.TEXTURE_2D, tex[i])
    try { gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, v) } catch { return false }
    oxirgi[i] = v.currentTime
    kat[i] = rejim === 'takror' ? kattalik(v.currentTime) : 1
    if (i === y) kutilmoqda = false
    if (!bor) {
      bor = true
      gl.uniform1f(uNisbat, (v.videoWidth || 16) / (v.videoHeight || 9))
      tayyor?.()
    }
    return true
  }

  // Ko'rinadigan manbani almashtirish: hozirgi kadr eski teksturaga o'tadi va yangisi ustiga eriydi.
  // harakatda — eski video ham o'ynab turadi (takror ulanishi); aks holda eski kadr qotgan holda eriydi.
  const almash = (yangiV, harakatda) => {
    y = 1 - y
    eskiManba = harakatda ? manba : null
    manba = yangiV
    oxirgi[y] = -1
    otish = 0; kutilmoqda = true
  }

  const ijro = (v) => { v.play()?.catch(() => { ijroYoq = true }) }

  const boshqar = () => {
    if (rejim !== 'takror' || ijroYoq || eskiManba) return
    const f = manba, b = f === asosiy ? ikkinchi : asosiy
    if (f.paused) {
      // takror boshlanishi: video qismdan tashqarida bo'lsa (sahifa endi ochildi) — avval qism boshiga
      if (f.currentTime < A - 0.05 || f.currentTime > chek) { f.currentTime = A; if (bor) almash(f, false) }
      ijro(f)
    }
    // navbatdagi nusxa qism boshida tayyor tursin
    if (b.paused && !b.seeking && Math.abs(b.currentTime - A) > 0.03) b.currentTime = A
    const bTayyor = b.paused && b.readyState >= 2 && !b.seeking && Math.abs(b.currentTime - A) <= 0.03
    if (f.currentTime >= B - OTISH && bTayyor) { ijro(b); almash(b, true) }
    else if (f.currentTime >= chek) { f.currentTime = A }   // ikkinchi nusxa umuman tayyor bo'lmasa — oddiy sakrash
  }

  let oldingi = performance.now()
  const chiz = (hozir) => {
    if (toxta) return
    const dt = Math.min(0.05, (hozir - oldingi) / 1000); oldingi = hozir
    boshqar()
    if (!yoz(manba, y) || (eskiManba && !yoz(eskiManba, 1 - y))) { toxta = true; return }
    if (!kutilmoqda && otish < 1) {
      otish = Math.min(1, otish + dt / OTISH)
      if (otish >= 1 && eskiManba) { eskiManba.pause(); eskiManba = null }
    }
    if (bor) {
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, tex[1 - y])
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex[y])
      gl.uniform1f(uKatY, kat[y]); gl.uniform1f(uKatE, kat[1 - y])
      gl.uniform1f(uOtish, otish * otish * (3 - 2 * otish))
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    }
    kadr = requestAnimationFrame(chiz)
  }
  window.addEventListener('resize', olcham)
  kadr = requestAnimationFrame(chiz)

  return {
    rejim: (r) => {
      if (r === rejim) return
      rejim = r
      if (r === 'sur') {
        // takror to'xtaydi; ko'rinib turgan kadr qotib, aylantirish tanlagan kadrga eriydi (uni `asosiy` ko'rsatadi)
        asosiy.pause(); ikkinchi.pause()
        if (eskiManba) { eskiManba.pause(); eskiManba = null }
        if (bor) almash(asosiy, false)
        else manba = asosiy
      }
      // 'takror' ga qaytishda: `asosiy` qism boshida turibdi — o'sha joydan o'ynaydi (boshqar())
    },
    // brauzer videoni o'zi o'ynatishga ruxsat bermadi — QasrVideo qotgan kadr bilan ishlaydi
    ijroYoq: () => ijroYoq,
    yop: () => {
      toxta = true
      cancelAnimationFrame(kadr)
      window.removeEventListener('resize', olcham)
      ikkinchi.pause()
    },
  }
}
