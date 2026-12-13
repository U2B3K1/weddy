import { useRef, useState } from 'react'
import { mediaManzil } from '../api'
import rasmKichrayt from '../rasmKichrayt'

// Platforma egasi (Telegram ichidagi ilova): umumiy holat, salonlar (karta va obuna to'lovini kiritish), to'lov ma'lumoti.
// Ma'lumot — backend/apps/notify/miniilova.py `platforma_holati`; amallar `TgEgaView` orqali.

const som = (n) => `${Math.round(n || 0).toLocaleString('ru-RU').replace(/,/g, ' ')} so'm`
const FILTRLAR = [['hammasi', 'Hammasi'], ['yaqin', 'Yaqin 7 kun'], ['tugagan', 'Tugagan'], ['tekshir', 'Tekshirish']]
const mos = (s, f) => (f === 'yaqin' ? s.qolgan != null && s.qolgan >= 0 && s.qolgan <= 7
  : f === 'tugagan' ? s.qolgan != null && s.qolgan < 0 : f === 'tekshir' ? s.kutilmoqda : true)
const kunYorliq = (s) => (s.qolgan == null ? '' : s.qolgan < 0 ? 'tugagan' : s.qolgan === 0 ? 'bugun' : `${s.qolgan} kun`)

function Umumiy({ p, ochSalon, ochRoyxat, amal, band }) {
  const plitalar = [['hammasi', 'Salonlar', p.salonlar_soni ?? p.salonlar.length], ['yaqin', 'Yaqin 7 kunda tugaydi', p.yaqin],
    ['tugagan', 'Muddati tugagan', p.tugagan], ['tekshir', "To'lovi tekshirilishi kerak", p.kutayotgan_soni ?? p.kutayotgan.length]]
  return (
    <>
      <section className="tg-karta">
        <p className={`tg-holat ${p.toxtagan.length ? 'xato' : 'ok'}`}>
          {p.toxtagan.length ? `To'xtagan: ${p.toxtagan.join(', ')}` : 'Platforma: hammasi joyida'}
        </p>
        {p.javobsiz > 0 && <p className="tg-holat kut">Javobsiz murojaatlar: {p.javobsiz} — javob botda, xabarga «reply»</p>}
        <p className="tg-holat">Shu oy: {p.oy_soni} ta to'lov, {som(p.oy_summa)}</p>
      </section>
      <div className="tg-plitalar">
        {plitalar.map(([f, nom, n]) => (
          <button type="button" key={f} className={`tg-plita${f !== 'hammasi' && n > 0 ? ' urgu' : ''}`} onClick={() => ochRoyxat(f)}>
            <b>{n}</b><span>{nom}</span>
          </button>
        ))}
      </div>
      {p.kutayotgan.length > 0 && (
        <section className="tg-karta">
          <h2>Tekshirilishi kerak</h2>
          {p.kutayotgan.map((t, i) => (
            <button type="button" key={i} className="tg-qator-tugma" onClick={() => ochSalon(t.salon_id)}>
              <span>{t.salon}<small>{t.vaqt} · {t.chek ? 'chek yuborilgan' : 'cheksiz'}{t.xodim && ` · ${t.xodim}`}</small></span>
              <span className="tg-kursor" aria-hidden="true">›</span>
            </button>
          ))}
          <p className="tg-izoh">Pul kelganini tekshirib, salon kartasida to'lovni kiriting.</p>
        </section>
      )}
      {p.arizalar.length > 0 && (
        <section className="tg-karta">
          <h2>Ko'rilmagan so'rovlar · {p.arizalar_soni}</h2>
          {p.arizalar.map((a) => (
            <div key={a.id} className="tg-ariza">
              <p><b>{a.ism}</b> · <a href={`tel:${a.telefon}`}>{a.telefon}</a></p>
              <p className="tg-izoh">{a.vaqt} · {a.tur}{a.salon && ` · ${a.salon}`}</p>
              {a.xabar && <p className="tg-matn">{a.xabar}</p>}
            </div>
          ))}
          <button type="button" className="tg-tugma tg-toliq" disabled={band}
            onClick={() => amal({ amal: 'ariza_ok', gacha: p.arizalar[p.arizalar.length - 1].id })}>Ko'rildi deb belgilash</button>
        </section>
      )}
      <TizimHolati h={p.holat} />
    </>
  )
}

// Bot tugmalari statistikasi (TugmaBosish.nom): «menyu:sozlama» → «Sozlamalar · menyu»
const TUGMA_JOYI = { menyu: 'pastki menyu', tugma: 'xabar ostida', ega: 'sizning menyu', eski: 'eski menyu' }
const TUGMA_NOMI = {
  menyu: 'Menyu tugmasi', sozlama: 'Sozlamalar', platforma: 'Platforma', tolov: "To'lov", qaror: 'Qarorlar', bugun: 'Bugun', kassa: 'Kassa',
  ertaga: 'Ertaga', holat: 'Holat', ob_tugagan: 'Tugagan obunalar', ob_yaqin: 'Yaqin 7 kun', ob_tekshir: 'Tekshirish kerak',
  tolov_yoz: "To'lov ma'lumotini yozish", tolov_och: "To'lov ma'lumotini o'chirish", sl: 'Salonlar', s: 'Salon kartasi',
  to: "To'lov oyi", tq: "To'lov tasdig'i", ar: "So'rovlar", ar_ok: "So'rov ko'rildi", soz_matn: "Oddiy ko'rinish",
  vidjet_yoq: 'Vidjet yoqish', vidjet_och: "Vidjet o'chirish", tolov_ega: "To'lov ma'lumoti",
}
const tugmaNomi = (n) => {
  const [joy, ...qolgan] = String(n).split(':')
  const k = qolgan.join(':')
  return TUGMA_JOYI[joy] ? `${TUGMA_NOMI[k] || k} · ${TUGMA_JOYI[joy]}` : n
}

function TizimHolati({ h }) {
  const eng = Math.max(1, ...h.tugmalar.map((t) => t[1]))
  return (
    <>
      <div className="tg-bolim-sarlavha">
        <h2>Tizim holati</h2>
        <span className={`tg-kun${h.muammo ? ' xato' : ''}`}>{h.muammo ? `${h.muammo} ta muammo` : 'hammasi joyida'}</span>
      </div>
      <div className="tg-vazifalar">
        <div className="tg-vazifa">
          <span className="tg-vazifa-nom">Baza</span>
          <span className="tg-vazifa-holat ok">ishlayapti</span>
        </div>
        {h.vazifalar.map((v) => (
          <div key={v.nom} className={`tg-vazifa${v.toxtagan ? ' xato' : ''}`}>
            <span className="tg-vazifa-nom">{v.nom}</span>
            <span className={`tg-vazifa-holat ${!v.vaqt ? '' : v.toxtagan ? 'xato' : 'ok'}`}>
              {!v.vaqt ? "ma'lumot yo'q" : v.toxtagan ? `to'xtagan · ${v.vaqt}` : `ishlayapti · ${v.vaqt}`}
            </span>
          </div>
        ))}
      </div>
      <div className="tg-plitalar">
        <div className={`tg-plita${h.zaxira_eski || !h.zaxira ? ' ogoh' : ''}`}>
          <b className="tg-plita-kichik">{h.zaxira || "yo'q"}</b>
          <span>Zaxira nusxa{h.zaxira_eski ? ' — 36 soatdan eski' : ''}</span>
        </div>
        <div className={`tg-plita${h.xato ? ' ogoh' : ''}`}>
          <b>{h.navbat}</b>
          <span>Xabar navbatida{h.xato ? ` · 24 soatda ${h.xato} tasi yetmadi` : ''}</span>
        </div>
      </div>
      {h.tugmalar.length > 0 && (
        <section className="tg-karta">
          <h2>Bot tugmalari · 30 kun</h2>
          <p className="tg-izoh">Oxirgi 30 kunda botda qaysi tugma necha marta bosilgani. Kam bosilgani — kam kerak bo'lgani.</p>
          <ul className="tg-ustunlar">
            {h.tugmalar.map(([nom, soni]) => (
              <li key={nom}>
                <span className="tg-ustun-nom">{tugmaNomi(nom)}</span>
                <span className="tg-ustun-yol" aria-hidden="true"><i style={{ width: `${(soni / eng) * 100}%` }} /></span>
                <b>{soni}</b>
              </li>
            ))}
          </ul>
        </section>
      )}
      <p className="tg-izoh tg-markaz">Tekshirildi · {h.vaqt}</p>
    </>
  )
}

// Bilim bazasi: agent savolga faqat shu maqolalar asosida javob yozadi (avtomatik rejimda o'zi yuboradi, tasdiq rejimida —
// ega «Yuborish» ni bosgach). Faqat «yoqilgan» maqolalar ishlatiladi; dasturchi tayyorlagan qoralamalarni tekshirib yoqasiz.
// «Bot javob bera olmagan savollar» — bazani nima bilan to'ldirishni ko'rsatadi: savolni bossangiz, maqola shakli ochiladi.
const SABAB = { topilmadi: 'bazada javob yo\'q', yoqmadi: '👎 javob yoqmadi', xato: 'AI xatosi' }
const MANBA = { qoralama: 'qoralama — tekshiring', ega: 'sizning javobingizdan', qolda: "qo'lda yozilgan" }

function MaqolaShakli({ m, savoldan, saqla, bekor, ochir, kerakEmas, band }) {
  const [savol, setSavol] = useState(m?.savol || savoldan?.savol || '')
  const [javob, setJavob] = useState(m?.javob || savoldan?.javob || '')
  const [faol, setFaol] = useState(m ? m.faol : true)
  return (
    <section className="tg-karta">
      <h2>{m ? 'Maqolani tahrirlash' : 'Yangi maqola'}</h2>
      {savoldan && (
        <p className="tg-izoh tg-ost">Bot bu savolga javob bera olmadi ({SABAB[savoldan.sabab] || savoldan.sabab}). Savolni umumiyroq
          qilib yozing va javobini kiriting — keyingi safar bot o'zi javob beradi.</p>
      )}
      <label className="tg-yorliq" htmlFor="tg-bilim-savol">Savol (xodim qanday so'raydi)</label>
      <input id="tg-bilim-savol" className="tg-matn-maydon" maxLength={300} value={savol}
        placeholder="Masalan: PIN kodim esimdan chiqdi" onChange={(e) => setSavol(e.target.value)} />
      <label className="tg-yorliq" htmlFor="tg-bilim-javob">Javob (agent shu ma'lumotdan foydalanadi)</label>
      <textarea id="tg-bilim-javob" className="tg-matn-maydon" rows={6} maxLength={2000} value={javob}
        onChange={(e) => setJavob(e.target.value)} />
      <button type="button" className="tg-kalit" role="switch" aria-checked={faol} onClick={() => setFaol(!faol)}>
        <span>Yoqilgan<small>Yoqilgan maqoladan agent javob taklif qiladi</small></span>
        <span className={`tg-sw${faol ? ' on' : ''}`}><i /></span>
      </button>
      <div className="tg-amallar tg-ost">
        <button type="button" className="tg-asosiy" disabled={band || !savol.trim() || !javob.trim()}
          onClick={() => saqla({ id: m?.id, savol, javob, faol, taklif: savoldan?.id })}>Saqlash</button>
        <button type="button" className="tg-tugma" disabled={band} onClick={bekor}>Bekor qilish</button>
        {savoldan && <button type="button" className="tg-havola" disabled={band} onClick={() => kerakEmas(savoldan.id)}>Bu savolga maqola kerak emas</button>}
        {m && <button type="button" className="tg-havola tg-xavfli" disabled={band} onClick={() => ochir(m.id)}>Maqolani o'chirish</button>}
      </div>
    </section>
  )
}

function Bilim({ p, amal, band }) {
  // null — ro'yxat, 'yangi' — yangi maqola, { savoldan } — javobsiz savoldan yangi maqola, aks holda maqola
  const [tahrir, setTahrir] = useState(null)
  const faol = p.bilim.filter((m) => m.faol).length
  const qoralama = p.bilim.filter((m) => !m.faol && m.manba === 'qoralama').length
  const savollar = p.javobsiz_savollar || []
  const h = p.agent.hafta
  if (tahrir) {
    const yangi = tahrir === 'yangi' || tahrir.savoldan
    return (
      <MaqolaShakli key={tahrir === 'yangi' ? 'yangi' : tahrir.savoldan ? `s${tahrir.savoldan.id}` : tahrir.id}
        m={yangi ? null : tahrir} savoldan={tahrir.savoldan} band={band}
        bekor={() => setTahrir(null)}
        saqla={(d) => amal({ amal: 'bilim_saqla', ...d }, () => setTahrir(null))}
        kerakEmas={(id) => amal({ amal: 'savol_yop', id }, () => setTahrir(null))}
        ochir={(id) => amal({ amal: 'bilim_ochir', id }, () => setTahrir(null))} />
    )
  }
  return (
    <>
      <section className="tg-karta">
        <p className={`tg-holat ${p.agent.yoqilgan ? 'ok' : ''}`}>
          Agent: {p.agent.yoqilgan ? (p.agent.avto ? "yoqilgan — bot o'zi javob beradi" : 'yoqilgan (tasdiq rejimi)') : "o'chiq"}
          {!p.agent.kalit && ' · AI kaliti kiritilmagan'}
        </p>
        <p className="tg-holat">{faol} ta yoqilgan, {p.bilim.length - faol} ta o'chiq maqola</p>
        {h && (
          <p className="tg-holat">Oxirgi 7 kun: bot javob berdi {h.javob}, sizga o'tdi {h.otdi}
            {h.xato > 0 && `, AI xatosi ${h.xato}`} · 👍 {h.yoqdi} · 👎 {h.yoqmadi}</p>
        )}
        <p className="tg-izoh tg-ost">Agent savolga faqat yoqilgan maqolalar asosida javob yozadi
          {p.agent.avto ? " va o'zi yuboradi; nusxasi sizga chiqadi." : ' va sizga taklif qiladi — «Yuborish» ni bossangizgina ketadi.'}
          {' '}Bazada javob bo'lmasa, savol sizga o'tadi. Yoqish, rejim va sinash — botda /agent.</p>
      </section>
      {savollar.length > 0 && (
        <section className="tg-karta tg-royxat">
          <h2>Bot javob bera olmagan savollar ({savollar.length})</h2>
          <p className="tg-izoh">Savolni bosing — maqola yozing, keyingi safar bot o'zi javob beradi.</p>
          {savollar.map((q) => (
            <button type="button" key={q.id} className="tg-qator-tugma" onClick={() => setTahrir({ savoldan: q })}>
              <span>{q.savol}<small>{q.sana} · {SABAB[q.sabab] || q.sabab}{q.javob && q.sabab !== 'yoqmadi' ? ' · javobingiz bor' : ''}</small></span>
              <span className="tg-kun kut">maqola yozish</span>
            </button>
          ))}
        </section>
      )}
      <button type="button" className="tg-asosiy" onClick={() => setTahrir('yangi')}>Yangi maqola</button>
      {qoralama > 0 && (
        <button type="button" className="tg-tugma" disabled={band} onClick={() => amal({ amal: 'bilim_qoralamalar' })}>
          {qoralama} ta qoralamani yoqish
        </button>
      )}
      <section className="tg-karta tg-royxat">
        {p.bilim.length === 0 && <p className="tg-izoh">Hali maqola yo'q.</p>}
        {p.bilim.map((m) => (
          <button type="button" key={m.id} className="tg-qator-tugma" onClick={() => setTahrir(m)}>
            <span>{m.savol}<small>{MANBA[m.manba] || m.manba}</small></span>
            <span className={`tg-kun${m.faol ? '' : ' kut'}`}>{m.faol ? 'yoqilgan' : "o'chiq"}</span>
          </button>
        ))}
      </section>
    </>
  )
}

// Ega salon tarifini almashtiradi (premium — o'z logosi va dastur ikonkasi). Bosilsa avval tasdiq; obuna muddati o'zgarmaydi.
function TarifTanlov({ s, tariflar, amal, band }) {
  const [yangi, setYangi] = useState(null)
  return (
    <section className="tg-karta">
      <h2>Tarif</h2>
      {!yangi ? (
        <>
          <p className="tg-izoh">To'lovsiz o'tkazish: obuna muddati o'zgarmaydi, rahbarga xabar boradi. Odatda tarif rahbarning cheki orqali, to'lov bilan o'zgaradi.</p>
          <div className="tg-chiplar">
            {tariflar.map((t) => (
              <button type="button" key={t.id} className={`tg-oy${t.id === s.tarif_id ? ' on' : ''}`} disabled={band || t.id === s.tarif_id}
                aria-pressed={t.id === s.tarif_id} onClick={() => setYangi(t)}>
                {t.id === s.tarif_id ? '✓ ' : ''}{t.premium ? `👑 ${t.nomi}` : t.nomi}
                <small>{t.id === s.tarif_id ? 'hozirgi · ' : ''}{t.narx ? `${som(t.narx)}/oy · ` : ''}{t.xodim_limit} xodim</small>
              </button>
            ))}
          </div>
          {tariflar.length === 0 && <p className="tg-izoh">Faol tarif yo'q — «To'lov» bo'limida tarif yarating.</p>}
          {tariflar.length > 0 && !tariflar.some((t) => t.premium) && (
            <p className="tg-izoh">Premium tarif yo'q. Uni pastdagi «To'lov» bo'limi → «Tariflar» da «O'z brendi» belgisi bilan yarating.</p>
          )}
        </>
      ) : (
        <div className="tg-tasdiq">
          <p><b>«{s.tarif || 'belgilanmagan'}» → «{yangi.nomi}» o'tkazilsinmi?</b></p>
          <p className="tg-holat">{yangi.narx ? `Oylik narx: ${som(yangi.narx)}` : "Tarifda narx yo'q"}</p>
          <p className="tg-holat">Limit: {yangi.xodim_limit} xodim, {yangi.filial_limit} filial</p>
          {s.xodimlar > yangi.xodim_limit && (
            <p className="tg-holat xato">Salonda {s.xodimlar} ta faol xodim bor — mavjudlari ishlayveradi, yangi xodim qo'shib bo'lmaydi.</p>
          )}
          {s.filiallar > yangi.filial_limit && (
            <p className="tg-holat xato">Salonda {s.filiallar} ta faol filial bor — mavjudlari ishlayveradi, yangi filial ochib bo'lmaydi.</p>
          )}
          {yangi.premium && <p className="tg-holat ok">Premium: salon o'z logosi va dastur ikonkasini qo'ya oladi.</p>}
          {!yangi.premium && s.premium && <p className="tg-holat kut">Premium yopiladi: ilova yana Libosa logosida (salon logosi saqlanadi).</p>}
          <div className="tg-amallar">
            <button type="button" className="tg-asosiy" disabled={band}
              onClick={() => amal({ amal: 'tarif', salon: s.id, tarif: yangi.id }, () => setYangi(null))}>
              Ha, o'tkazish
            </button>
            <button type="button" className="tg-tugma" disabled={band} onClick={() => setYangi(null)}>Bekor qilish</button>
          </div>
        </div>
      )}
    </section>
  )
}

function SalonKartasi({ s, tariflar, orqaga, amal, band }) {
  const [tanlov, setTanlov] = useState(null)
  return (
    <>
      <button type="button" className="tg-havola tg-orqaga" onClick={orqaga}>‹ Salonlar</button>
      <section className="tg-karta">
        <h2>{s.nomi}</h2>
        <p className={`tg-holat ${s.qolgan != null && s.qolgan < 0 ? 'xato' : s.qolgan != null && s.qolgan <= 7 ? 'kut' : 'ok'}`}>{s.obuna}</p>
        <p className="tg-holat">Holat: {s.holat_nomi}</p>
        <p className="tg-holat">{s.tarif ? `Tarif: ${s.premium ? '👑 ' : ''}${s.tarif}${s.narx ? ` — oyiga ${som(s.narx)}` : ''}` : 'Tarif belgilanmagan'}</p>
        {s.rahbarlar.map((r, i) => (
          <p key={i} className="tg-holat">Rahbar: {r.ism}{!r.tg && ' (Telegram ulanmagan)'}</p>
        ))}
        {s.telefon && <p className="tg-holat">Tel: <a href={`tel:${s.telefon}`}>{s.telefon}</a></p>}
        <p className="tg-holat">Xodimlar: {s.xodimlar} ta</p>
        {s.oxirgi && <p className="tg-holat">Oxirgi to'lov: {s.oxirgi}</p>}
        {s.kutilmoqda && <p className="tg-holat kut">Rahbar to'lov qilganini bildirgan</p>}
      </section>
      <section className="tg-karta">
        <h2>To'lov kiritish</h2>
        {!tanlov ? (
          <>
            <p className="tg-izoh">Necha oyga? Pul kelganini tekshirib oling.</p>
            <div className="tg-chiplar">
              {s.takliflar.map((t) => (
                <button type="button" key={t.oy} className="tg-oy" disabled={band} onClick={() => setTanlov(t)}>
                  {t.oy} oy{t.summa ? <small>{som(t.summa)}</small> : null}
                </button>
              ))}
            </div>
          </>
        ) : (
          <div className="tg-tasdiq">
            <p><b>{tanlov.oy} oylik to'lov kiritilsinmi?</b></p>
            <p className="tg-holat">Summa: {tanlov.summa ? som(tanlov.summa) : "tarifda narx yo'q — keyin panelda kiritasiz"}</p>
            <p className="tg-holat ok">Kiritilgach: {tanlov.yangi} gacha</p>
            <p className="tg-izoh">Xato kiritilsa — panelda «bekor qilish» bor. Rahbarga to'lov cheki boradi.</p>
            <div className="tg-amallar">
              <button type="button" className="tg-asosiy" disabled={band}
                onClick={() => amal({ amal: 'tolov', salon: s.id, oylar: tanlov.oy, kod: s.kod }, () => setTanlov(null))}>
                Ha, {tanlov.oy} oy kiritish
              </button>
              <button type="button" className="tg-tugma" disabled={band} onClick={() => setTanlov(null)}>Bekor qilish</button>
            </div>
          </div>
        )}
      </section>
      <TarifTanlov key={s.tarif_id} s={s} tariflar={tariflar} amal={amal} band={band} />
    </>
  )
}

function Salonlar({ p, filtr, setFiltr, salonId, setSalonId, amal, band }) {
  const s = p.salonlar.find((v) => v.id === salonId)
  if (s) return <SalonKartasi key={s.id} s={s} tariflar={p.tariflar || []} orqaga={() => setSalonId(null)} amal={amal} band={band} />
  const royxat = p.salonlar.filter((v) => mos(v, filtr))
  return (
    <>
      <div className="tg-filtrlar" role="group" aria-label="Saralash">
        {FILTRLAR.map(([k, nom]) => (
          <button type="button" key={k} className={k === filtr ? 'on' : ''} aria-pressed={k === filtr} onClick={() => setFiltr(k)}>{nom}</button>
        ))}
      </div>
      <section className="tg-karta tg-royxat">
        {royxat.length === 0 && <p className="tg-izoh">Bu ro'yxatda salon yo'q.</p>}
        {royxat.map((v) => (
          <button type="button" key={v.id} className="tg-qator-tugma" onClick={() => setSalonId(v.id)}>
            <span>{v.nomi}<small>{v.holat_nomi}{v.kutilmoqda && ' · to\'lov kutmoqda'}</small></span>
            <span className={`tg-kun${v.qolgan != null && v.qolgan < 0 ? ' xato' : v.qolgan != null && v.qolgan <= 7 ? ' kut' : ''}`}>{kunYorliq(v)}</span>
          </button>
        ))}
      </section>
    </>
  )
}

// Tariflar: ro'yxat, tahrirlash va yangi tarif (veb paneldagi «Tariflar» bilan bir xil). «O'z brendi» — premium.
const BOSH_TARIF = { nomi: '', oylik_narx: '', xodim_limit: '10', filial_limit: '1', brending: false }

function TarifForma({ boshlangich, saqla, bekor, band, yangi }) {
  const [f, setF] = useState(boshlangich)
  const ozgar = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const tayyor = f.nomi.trim() && f.oylik_narx !== '' && f.xodim_limit !== '' && f.filial_limit !== ''
  return (
    <div className="tg-tasdiq">
      {yangi && (
        <>
          <label className="tg-yorliq" htmlFor="tg-tarif-nomi">Nomi</label>
          <input id="tg-tarif-nomi" className="tg-matn-maydon" maxLength={100} value={f.nomi} onChange={ozgar('nomi')} placeholder="Premium" />
        </>
      )}
      <label className="tg-yorliq" htmlFor="tg-tarif-narx">Oylik narx, so'm</label>
      <input id="tg-tarif-narx" className="tg-matn-maydon" inputMode="numeric" value={f.oylik_narx}
        onChange={(e) => setF({ ...f, oylik_narx: e.target.value.replace(/\D/g, '') })} />
      <div className="tg-chiplar">
        <label className="tg-yorliq">Xodim limiti
          <input className="tg-matn-maydon" inputMode="numeric" value={f.xodim_limit}
            onChange={(e) => setF({ ...f, xodim_limit: e.target.value.replace(/\D/g, '') })} /></label>
        <label className="tg-yorliq">Filial limiti
          <input className="tg-matn-maydon" inputMode="numeric" value={f.filial_limit}
            onChange={(e) => setF({ ...f, filial_limit: e.target.value.replace(/\D/g, '') })} /></label>
      </div>
      <label className="tg-belgi-qator"><input type="checkbox" checked={f.brending} onChange={ozgar('brending')} />
        👑 O'z brendi (premium) — salon logosi va dastur ikonkasi</label>
      <div className="tg-amallar">
        <button type="button" className="tg-asosiy" disabled={band || !tayyor}
          onClick={() => saqla({ ...(yangi ? { nomi: f.nomi.trim() } : {}), oylik_narx: Number(f.oylik_narx),
            xodim_limit: Number(f.xodim_limit), filial_limit: Number(f.filial_limit), brending: f.brending })}>
          {yangi ? "Qo'shish" : 'Saqlash'}</button>
        <button type="button" className="tg-tugma" disabled={band} onClick={bekor}>Bekor qilish</button>
      </div>
    </div>
  )
}

function Tariflar({ p, amal, band }) {
  const [ochiq, setOchiq] = useState(null)   // tarif id yoki 'yangi'
  const tariflar = p.tariflar || []
  return (
    <section className="tg-karta">
      <h2>Tariflar</h2>
      <p className="tg-izoh">Narx va limitlar. 👑 «O'z brendi» belgili tarif — premium: salon o'z logosi va dastur ikonkasini qo'yadi.</p>
      <div className="tg-royxat">
        {tariflar.map((t) => (
          <div key={t.id}>
            <button type="button" className="tg-qator-tugma" aria-expanded={ochiq === t.id} onClick={() => setOchiq(ochiq === t.id ? null : t.id)}>
              <span>{t.premium ? `👑 ${t.nomi}` : t.nomi}<small>{t.xodim_limit} xodim · {t.filial_limit} filial · {t.salonlar} salon</small></span>
              <span className="tg-kun">{t.narx ? som(t.narx) : '0'}</span>
            </button>
            {ochiq === t.id && (
              <TarifForma key={t.id} band={band} bekor={() => setOchiq(null)}
                boshlangich={{ nomi: t.nomi, oylik_narx: String(t.narx), xodim_limit: String(t.xodim_limit),
                  filial_limit: String(t.filial_limit), brending: t.premium }}
                saqla={(b) => amal({ amal: 'tarif_saqla', id: t.id, ...b }, () => setOchiq(null))} />
            )}
          </div>
        ))}
      </div>
      {ochiq === 'yangi' ? (
        <TarifForma yangi band={band} boshlangich={BOSH_TARIF} bekor={() => setOchiq(null)}
          saqla={(b) => amal({ amal: 'tarif_yarat', ...b }, () => setOchiq(null))} />
      ) : (
        <button type="button" className="tg-tugma" disabled={band} onClick={() => setOchiq('yangi')}>+ Yangi tarif</button>
      )}
    </section>
  )
}

function TolovMalumoti({ p, amal, band }) {
  const [matn, setMatn] = useState(p.tolov_malumoti)
  return (
    <section className="tg-karta">
      <h2>To'lov ma'lumoti</h2>
      <p className="tg-izoh">Salon rahbarlari «To'lov» bo'limida shuni ko'radi. Karta raqami va ism-familiyani alohida qatorga yozing.</p>
      <label className="tg-yorliq" htmlFor="tg-tolov-matn">Matn</label>
      <textarea id="tg-tolov-matn" className="tg-matn-maydon" rows={5} maxLength={1000} value={matn}
        placeholder={'8600 1234 5678 9012\nIsm Familiya\nTel: +998 …'} onChange={(e) => setMatn(e.target.value)} />
      <div className="tg-amallar">
        <button type="button" className="tg-asosiy" disabled={band || !matn.trim() || matn.trim() === p.tolov_malumoti.trim()}
          onClick={() => amal({ amal: 'tolov_malumoti', matn })}>Saqlash</button>
        {p.tolov_malumoti && (
          <button type="button" className="tg-tugma" disabled={band}
            onClick={() => { setMatn(''); amal({ amal: 'tolov_malumoti', matn: '' }) }}>O'chirish</button>
        )}
      </div>
    </section>
  )
}

// E'lon (yangilik): salon xodimlarining qo'ng'iroqchasida 14 kun ko'rinadi va botni ulaganlarga Telegramda boradi.
// Veb paneldagi «E'lonlar» bilan bir xil (apps/tenants/elon.py); egasi, 2026-12-07
const BOSH_ELON = { matn: '', matn_ru: '', kimga: 'rahbar', salon_id: '', telegram: true, rasm: '' }
const RASMLI_MATN = 900  // Telegram rasm izohi chegarasi (apps/tenants/elon.py RASMLI_MATN)
function Elonlar({ p, amal, band }) {
  const [f, setF] = useState(BOSH_ELON)
  const [rasmXato, setRasmXato] = useState('')
  const faylRef = useRef(null)
  const rasmTanla = async (e) => {
    const fayl = e.target.files?.[0]; e.target.value = ''
    if (!fayl) return
    setRasmXato('')
    try { const rasm = await rasmKichrayt(fayl); setF((x) => ({ ...x, rasm })) } catch (err) { setRasmXato(err.message) }
  }
  const matnMaks = f.rasm ? RASMLI_MATN : 1500
  const [ruscha, setRuscha] = useState(false)
  const [ochirish, setOchirish] = useState(null)
  const elonlar = p.elonlar || []
  return (
    <>
      <section className="tg-karta">
        <h2>Yangi e'lon</h2>
        <p className="tg-izoh">Salon xodimlarining ilovasida qo'ng'iroqchada (🔔) 14 kun ko'rinadi. Telegram belgilansa — botni ulaganlarga xabar ham boradi.</p>
        {f.rasm && <img className="tg-elon-rasm" src={f.rasm} alt="Tanlangan rasm" />}
        <div className="tg-amallar">
          <button type="button" className="tg-tugma" onClick={() => faylRef.current?.click()}>{f.rasm ? 'Rasmni almashtirish' : "+ Rasm (ixtiyoriy)"}</button>
          {f.rasm && <button type="button" className="tg-tugma" onClick={() => setF({ ...f, rasm: '' })}>Rasmni olib tashlash</button>}
          <input ref={faylRef} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={rasmTanla} />
        </div>
        {rasmXato && <p className="tg-izoh" role="alert">{rasmXato}</p>}
        {f.rasm && <p className="tg-izoh">Telegramda rasm keladi, matn uning ostida — matn {RASMLI_MATN} belgigacha.</p>}
        <label className="tg-yorliq" htmlFor="tg-elon-matn">Matn</label>
        <textarea id="tg-elon-matn" className="tg-matn-maydon" rows={5} maxLength={matnMaks} value={f.matn}
          placeholder="Masalan: Endi salon logosini ilovaga qo'yish mumkin — Sozlama → Dastur ko'rinishi."
          onChange={(e) => setF({ ...f, matn: e.target.value })} />
        {ruscha ? (
          <>
            <label className="tg-yorliq" htmlFor="tg-elon-ru">Ruscha matn (ruscha ishlatadigan xodimlarga)</label>
            <textarea id="tg-elon-ru" className="tg-matn-maydon" rows={4} maxLength={matnMaks} value={f.matn_ru}
              onChange={(e) => setF({ ...f, matn_ru: e.target.value })} />
          </>
        ) : <button type="button" className="tg-tugma" onClick={() => setRuscha(true)}>+ Ruscha matn</button>}
        <div className="tg-chiplar" role="radiogroup" aria-label="Kimga">
          {[['rahbar', 'Rahbarlarga'], ['hamma', 'Hamma xodimlarga']].map(([k, nom]) => (
            <button key={k} type="button" role="radio" aria-checked={f.kimga === k} className={f.kimga === k ? 'on' : undefined}
              onClick={() => setF({ ...f, kimga: k })}>{nom}</button>
          ))}
        </div>
        <label className="tg-yorliq" htmlFor="tg-elon-salon">Salon</label>
        <select id="tg-elon-salon" className="tg-matn-maydon" value={f.salon_id} onChange={(e) => setF({ ...f, salon_id: e.target.value })}>
          <option value="">Barcha salonlar</option>
          {(p.salonlar || []).map((s) => <option key={s.id} value={s.id}>{s.nomi}</option>)}
        </select>
        <label className="tg-belgi-qator"><input type="checkbox" checked={f.telegram} onChange={(e) => setF({ ...f, telegram: e.target.checked })} />
          Telegram botga ham yuborish</label>
        <div className="tg-amallar">
          <button type="button" className="tg-asosiy" disabled={band || !f.matn.trim() || f.matn.length > matnMaks || f.matn_ru.length > matnMaks}
            onClick={() => amal({ amal: 'elon_yubor', ...f, salon_id: f.salon_id ? Number(f.salon_id) : null },
              () => { setF(BOSH_ELON); setRuscha(false) })}>Yuborish</button>
        </div>
      </section>
      {elonlar.length > 0 && (
        <section className="tg-karta">
          <h2>Yuborilganlar</h2>
          <div className="tg-royxat">
            {elonlar.map((e) => (
              <div key={e.id} className="tg-elon">
                <small className="tg-izoh">{e.vaqt} · {e.kimga === 'hamma' ? 'hamma xodimlarga' : 'rahbarlarga'} · {e.salon || 'barcha salonlar'} · Telegram: {e.telegram_soni}</small>
                {e.rasm && <img className="tg-elon-rasm kichik" src={mediaManzil(e.rasm)} alt="" />}
                <p className="tg-elon-matn">{e.matn}</p>
                {ochirish === e.id ? (
                  <div className="tg-amallar">
                    <button type="button" className="tg-tugma" disabled={band}
                      onClick={() => amal({ amal: 'elon_ochir', id: e.id }, () => setOchirish(null))}>Ha, olib tashlash</button>
                    <button type="button" className="tg-tugma" onClick={() => setOchirish(null)}>Qoldirish</button>
                  </div>
                ) : <button type="button" className="tg-tugma" onClick={() => setOchirish(e.id)}>Qo'ng'iroqchadan olib tashlash</button>}
              </div>
            ))}
          </div>
        </section>
      )}
    </>
  )
}

export const PLATFORMA_BOLIMLARI = [['umumiy', 'Umumiy'], ['salonlar', 'Salonlar'], ['elon', "E'lon"], ['bilim', 'Bilim'], ['tolov', "To'lov"]]

export default function Platforma({ p, bolim, setBolim, amal, band }) {
  const [filtr, setFiltr] = useState('hammasi')
  const [salonId, setSalonId] = useState(null)
  const ochRoyxat = (f) => { setFiltr(f); setSalonId(null); setBolim('salonlar') }
  const ochSalon = (id) => { setSalonId(id); setBolim('salonlar') }
  if (bolim === 'salonlar') {
    return <Salonlar p={p} filtr={filtr} setFiltr={setFiltr} salonId={salonId} setSalonId={setSalonId} amal={amal} band={band} />
  }
  if (bolim === 'elon') return <Elonlar p={p} amal={amal} band={band} />
  if (bolim === 'bilim') return <Bilim p={p} amal={amal} band={band} />
  if (bolim === 'tolov') return <><TolovMalumoti p={p} amal={amal} band={band} /><Tariflar p={p} amal={amal} band={band} /></>
  return <Umumiy p={p} ochSalon={ochSalon} ochRoyxat={ochRoyxat} amal={amal} band={band} />
}
