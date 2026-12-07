// Bosh kadr videosining "tirik" qatlami: video kadri WebGL tuvalga chiziladi va o'rtadagi gulbarg buluti
// girdobdek aylanib turadi. Video o'zi ijro etilmaydi — kadrni aylantirish tanlaydi (QasrVideo.jsx);
// sahifa qimirlamay turganda ham bulut tinmay aylanadi, chetdagi ustunlar va arkalar joyida qoladi.
//
// Usul: kadrning o'rtasi ikki qatlamda (ichki halqa tezroq, tashqisi sekinroq) butunligicha buriladi,
// chetga qarab yumshoq niqob bilan qotgan kadrga o'tadi. Butun qatlam burilgani uchun vaqt o'tgan sari
// rasm cho'zilib-buzilmaydi (cheksiz "burama" bo'lmaydi). Qo'shimcha: ichki qatlam sekin "nafas oladi"
// (yaqinlashib-uzoqlashadi) — girdob chuqurligi seziladi.
//
// Ishlatish (QasrVideo.jsx):
//   const q = girdobYarat(tuval, video, () => qobiq.classList.add('rk-qasr-girdobli'))
//   q.sur(p)   // p: 0..1 — bosh kadr ulushi; aylanish kamera chekingan sari so'nadi
//   q.yop()
// WebGL yo'q yoki video kadri tuvalga olinmasa null / hech narsa qilmaydi — sahifada oddiy video qoladi.

const VS = `
attribute vec2 aP;
void main(){ gl_Position = vec4(aP, 0., 1.); }`

const FS = `
precision mediump float;
uniform sampler2D uV;
uniform vec2 uEkran;      // tuval o'lchami (piksel)
uniform float uNisbat;    // video eni / bo'yi
uniform float uT, uKuch;  // vaqt (s), aylanish kuchi 0..1
const vec2 MARKAZ = vec2(.5, .49);

// Ekran nuqtasi -> video koordinatasi (object-fit: cover, markazda)
vec2 qopla(vec2 s){
  float e = uEkran.x / uEkran.y;
  if (e > uNisbat) s.y = .5 + (s.y - .5) * uNisbat / e;
  else s.x = .5 + (s.x - .5) * e / uNisbat;
  return s;
}
// Video koordinatasini markaz atrofida burish va kattalashtirish (bo'yi = 1 birlik, eni — nisbat bo'yicha)
vec2 bur(vec2 uv, float a, float k){
  vec2 d = (uv - MARKAZ) * vec2(uNisbat, 1.);
  float c = cos(a), s = sin(a);
  d = vec2(c * d.x - s * d.y, s * d.x + c * d.y) / k;
  return MARKAZ + d / vec2(uNisbat, 1.);
}
void main(){
  vec2 s = gl_FragCoord.xy / uEkran; s.y = 1. - s.y;
  vec2 uv = qopla(s);
  float r = length((uv - MARKAZ) * vec2(uNisbat, 1.));
  vec3 col = texture2D(uV, uv).rgb;
  if (uKuch > .001) {
    float t = uT;
    // tashqi halqa — sekin, ichki — tezroq va sekin nafas oladi: girdob markazga tortilayotgandek
    vec3 tash = texture2D(uV, bur(uv, -t * .16, 1.)).rgb;
    vec3 ich = texture2D(uV, bur(uv, -t * .34, 1. + .035 * sin(t * .9))).rgb;
    float mT = (1. - smoothstep(.30, .60, r)) * uKuch;
    float mI = (1. - smoothstep(.08, .27, r)) * uKuch;
    col = mix(col, tash, mT);
    col = mix(col, ich, mI);
  }
  gl_FragColor = vec4(col, 1.);
}`

export function girdobYarat(canvas, video, tayyor) {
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

  // Video kadri teksturasi: o'lchami 2 ning darajasi emas — shuning uchun CLAMP va LINEAR (mipmap'siz)
  const tex = gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D, tex)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)

  const u = (n) => gl.getUniformLocation(p, n)
  const uEkran = u('uEkran'), uNisbat = u('uNisbat'), uT = u('uT'), uKuch = u('uKuch')

  // Video past aniqlikda (856 px) — tuvalni ekranning haqiqiy pikselida chizishning foydasi yo'q,
  // 1 ga teng zichlik telefonni ham, kompyuterni ham band qilmaydi.
  const olcham = () => {
    canvas.width = window.innerWidth; canvas.height = window.innerHeight
    gl.viewport(0, 0, canvas.width, canvas.height)
    gl.uniform2f(uEkran, canvas.width, canvas.height)
  }
  olcham()

  // Kadr faqat o'zgarganda (sakrash tugaganda) teksturaga qayta yuklanadi
  let yangi = true, bor = false, kuch = 1, kadr = 0, toxta = false
  const belgila = () => { yangi = true }
  video.addEventListener('seeked', belgila)
  video.addEventListener('loadeddata', belgila)

  const bosh = performance.now()
  const chiz = (hozir) => {
    if (toxta) return
    if (yangi && video.readyState >= 2 && !video.seeking) {
      try {
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, video)
      } catch {
        // kadrni olib bo'lmadi (brauzer cheklovi) — tuval yashirin qoladi, oddiy video ko'rinadi
        toxta = true; return
      }
      yangi = false
      gl.uniform1f(uNisbat, (video.videoWidth || 16) / (video.videoHeight || 9))
      if (!bor) { bor = true; tayyor?.() }
    }
    if (bor) {
      gl.uniform1f(uT, (hozir - bosh) / 1000)
      gl.uniform1f(uKuch, kuch)
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4)
    }
    kadr = requestAnimationFrame(chiz)
  }
  window.addEventListener('resize', olcham)
  kadr = requestAnimationFrame(chiz)

  return {
    // Kamera chekina boshlagach (p ≈ 0.35 gacha) aylanish yumshoq so'nadi: girdob uzoqlashib, zal ko'rinadi
    sur: (q) => {
      const x = Math.min(1, Math.max(0, q / 0.35))
      kuch = 1 - x * x * (3 - 2 * x)
    },
    yop: () => {
      toxta = true
      cancelAnimationFrame(kadr)
      window.removeEventListener('resize', olcham)
      video.removeEventListener('seeked', belgila)
      video.removeEventListener('loadeddata', belgila)
    },
  }
}
