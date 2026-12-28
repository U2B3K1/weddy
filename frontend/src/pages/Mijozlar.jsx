import { faqatOzgargan } from '../ozgargan'
import { useCallback, useEffect, useState } from 'react'
import { useFilialdaSaqla } from '../components/FilialTanlov'
import Salonchilar from './Salonchilar'
import NavIkona from '../components/NavIkona'
import StandartRasm from '../components/StandartRasm'
import Tasma from '../components/Tasma'
import KpiFiltr from '../components/KpiFiltr'
import { BoshAmal } from '../components/BoshJoy'
import { bugunIso, haftaKuni, isoOch, kunlarSoni, oyKunliToliq, ustun } from '../components/kalendar/sana'
import { guruhla, mijozKarta, mijozlarSahifa, mijozOzgartir, mijozQoraRoyxat, mijozSonlari, sanaMatni, som, telefonMatni, xatoMatni } from '../api'
import { t, tn } from '../lugat'
import { ZAKAZ_HOLATLARI } from '../nomlar'

const MANBA = { instagram: 'Instagram', telegram: 'Telegram', tavsiya: t('Tavsiya'), salonchi: t('Salonchi'), boshqa: t('Boshqa') }
const SAHIFA = 50
// filtr: '' (hammasi) | 'qora' (qora ro'yxat) | ko'rsatkich kartasi turi — 'yangi', 'toy', 'qarzdor' (faqat rahbar)
const sorov = (q, filtr, offset) => ({
  ...(q.trim() ? { q: q.trim() } : {}), ...(filtr === 'qora' ? { qora_royxat: 1 } : filtr ? { tur: filtr } : {}), limit: SAHIFA, offset,
})
// Rahbar ko'rsatkich kartalari (maket uslubi): bosilsa ro'yxat shu bo'yicha, yana bosilsa — hammasi
const KORSATKICHLAR = [
  { k: '', nom: t('Jami mijozlar'), ikon: 'mijoz', rang: 'tilla', son: (s) => s.jami, izoh: (s) => tn(s.qora, "{n} tasi qora ro'yxatda") },
  { k: 'yangi', nom: t('Yangi mijozlar'), ikon: 'bajarildi', rang: 'yashil', son: (s) => s.yangi, izoh: (s) => tn(s.davr, 'oxirgi {n} kunda') },
  { k: 'toy', nom: t("Yaqin to'ylar"), ikon: 'kun', rang: 'kok', son: (s) => s.toy, izoh: (s) => tn(s.davr, "to'yi {n} kun ichida") },
  { k: 'qarzdor', nom: t('Qarzdorlar'), ikon: 'hamyon', rang: 'pushti', son: (s) => s.qarzdor, xavf: (s) => s.qarzdor > 0,
    izoh: (s) => (s.qarzdor > 0 ? t('jami {s}', { s: som(s.qarz_jami) }) : t("qarz yo'q")) },
]
// «+998942153650» → «+998 94 215 36 50» (boshqa ko'rinishdagi raqam o'zgarmaydi)
const OLCHAMLAR = [['kokrak', t("Ko'krak")], ['bel', t('Bel')], ['son', t('Son')], ['boy', t("Bo'y")], ['oyoq_olchami', t('Oyoq kiyim')]]
const holatSinfi = (h) => ({ vaqtinchalik: 'vaqtinchalik', chegirma_kutilmoqda: 'vaqtinchalik', bron: 'bron', berildi: 'berildi', qaytarildi: 'qarz', yopildi: 'qaytarildi', bekor: 'qarz' }[h] || 'bron')
const boshHarf = (m) => (m.fio || '').trim().charAt(0).toUpperCase() || '#'

// Ekran 14: mijozlar. To'liq ro'yxat faqat rahbarga; sotuvchi kamida 4 ta belgi bilan qidiradi (7.4, Ilova B).
// Promokodlar bu yerda emas — Sozlama → Narx va chegirma → Promokodlar (qoidalari bilan bir joyda).
// `onYangiZakaz({ telefon, fio })` (ixtiyoriy, App uzatadi) — mijoz kartasidan oldindan to'ldirilgan Yangi zakaz; berilmasa tugma yo'q
export default function Mijozlar({ rahbar, onZakaz, bolim, onYangiZakaz }) {
  return (
    <div className="stack">
      {bolim === 'mijozlar' && <MijozlarRoyxati rahbar={rahbar} onZakaz={onZakaz} onYangiZakaz={onYangiZakaz} />}
      {bolim === 'salonchilar' && <Salonchilar rahbar={rahbar} />}
    </div>
  )
}

// Ro'yxat — Katalog va Zakazlar jadvallari bilan bir xil panel: tablar, ikonali qidiruv, jadval
function MijozlarRoyxati({ rahbar, onZakaz, onYangiZakaz }) {
  const [q, setQ] = useState('')
  const [filtr, setFiltr] = useFilialdaSaqla('mijozlar:filtr', '')  // filial almashganda saqlanadi; rahbar: '' | 'qora' | 'yangi' | 'toy' | 'qarzdor'
  const [sonlar, setSonlar] = useState(null)
  const [royxat, setRoyxat] = useState([])
  const [jami, setJami] = useState(0)
  const [tanlangan, setTanlangan] = useState(null)
  const [korilgan, setKorilgan] = useState(null)  // o'ng panel: sichqoncha ostidagi qator (bo'lmasa — birinchisi)
  const [xato, setXato] = useState('')
  const [band, setBand] = useState(false)

  // B-32: sahifalab — oxirgi zakaz bo'yicha 50 tadan; «Yana» qolganini qo'shadi (avval jimgina 200/50 ta bilan kesilardi)
  useEffect(() => {
    if (!rahbar && q.trim().length < 4) return undefined
    let bekor = false
    const taymer = setTimeout(() => {
      mijozlarSahifa(sorov(q, filtr, 0))
        .then((d) => { if (!bekor) { setRoyxat(d.natija); setJami(d.jami); setXato('') } })
        .catch((e) => { if (!bekor) setXato(xatoMatni(e)) })
    }, 300)
    return () => { bekor = true; clearTimeout(taymer) }
  }, [q, filtr, rahbar, tanlangan])
  useEffect(() => {
    if (rahbar && !tanlangan) mijozSonlari().then(setSonlar).catch(() => {})
  }, [rahbar, tanlangan])
  const yana = () => {
    setBand(true)
    // orada qidiruv yoki filtr almashgan bo'lsa ro'yxat boshqa — eski sahifa unga qo'shilmaydi
    mijozlarSahifa(sorov(q, filtr, royxat.length)).then((d) => setRoyxat((h) => (h === royxat ? [...h, ...d.natija] : h)))
      .catch((e) => setXato(xatoMatni(e))).finally(() => setBand(false))
  }
  const bugun = bugunIso()
  // Telefon (maket telefon/11.webp): qidiruv, ikki son, keyin mijoz qatorlari (bosh harflar, ism, telefon, «N zakaz»)
  const [telefon, setTelefon] = useState(() => window.matchMedia('(max-width: 699px)').matches)
  useEffect(() => {
    const mq = window.matchMedia('(max-width: 699px)'); const h = (e) => setTelefon(e.matches)
    mq.addEventListener('change', h); return () => mq.removeEventListener('change', h)
  }, [])

  if (tanlangan) return <Karta id={tanlangan} rahbar={rahbar} onOrqaga={() => setTanlangan(null)} onZakaz={onZakaz} onYangiZakaz={onYangiZakaz} />
  const qisqa = !rahbar && q.trim().length < 4
  const korinadigan = qisqa ? [] : royxat
  const korinadiganMijoz = korinadigan.find((m) => m.id === korilgan) || korinadigan[0] || null
  const qolganSoni = Math.min(SAHIFA, jami - korinadigan.length)

  const nomlar = { yangi: t('Yangi mijozlar'), toy: t("Yaqin to'ylar"), qarzdor: t('Qarzdorlar') }
  if (telefon) {
    return (
      <div className="stack mijoz-sahifa mijoz-tel">
        <label className="qidiruv-maydon mt-qidiruv">
          <NavIkona nom="qidiruv" className="tugma-ikon" />
          <input type="search" className="jadval-qidiruv" aria-label={t('Mijoz qidirish')} placeholder={t('Mijoz qidirish (ism, telefon)')} value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        {rahbar && sonlar && (
          <section className="blok mt-sonlar" aria-label={t("Mijozlar ko'rsatkichlari")}>
            <div><small>{t('Jami mijozlar')}</small><b>{guruhla(sonlar.jami)}</b></div>
            <div><small>{tn(sonlar.davr, 'Yangi ({n} kunda)')}</small><b>{guruhla(sonlar.yangi)}</b></div>
          </section>
        )}
        {rahbar && (
          <div className="mt-chiplar" role="tablist" aria-label={t('Mijozlar')}>
            {[['', t('Hammasi')], ['toy', t("Yaqin to'ylar")], ['qarzdor', t('Qarzdorlar')], ['qora', t("Qora ro'yxat")]].map(([k, nom]) => (
              <button key={nom} type="button" role="tab" aria-selected={filtr === k} className={filtr === k ? 'faol' : ''} onClick={() => setFiltr(k)}>
                {nom}{sonlar && k && k !== 'qora' ? <span className="tab-son">{k === 'toy' ? sonlar.toy : sonlar.qarzdor}</span> : null}
              </button>
            ))}
          </div>
        )}
        {xato && <p className="xato">{xato}</p>}
        {/* (296) bo'sh holat: belgi, sarlavha va yo'l-yo'riq (avval kichik bitta qator, ostida bo'sh ekran) */}
        {qisqa && (
          <div className="mt-bosh-holat">
            <span aria-hidden="true"><NavIkona nom="qidiruv" /></span>
            <b>{t('Mijozni qidiring')}</b>
            <p className="malumot">{t('Qidirish uchun telefon yoki ismning kamida 4 ta belgisini kiriting.')}</p>
          </div>
        )}
        {!qisqa && !xato && korinadigan.length === 0 && (
          <p className="malumot">{filtr === 'qora' ? t("Qora ro'yxatda hech kim yo'q.") : filtr ? t("{nom}: hech kim yo'q.", { nom: nomlar[filtr] }) : t('Mijoz topilmadi.')}</p>
        )}
        <ul className="mt-royxat">
          {korinadigan.map((m) => (
            <li key={m.id}>
              <button type="button" className="blok mt-qator" onClick={() => setTanlangan(m.id)}>
                <span className={`mt-harf${m.qora_royxat ? ' qora' : ''}`} aria-hidden="true">{bosHarflar(m.fio)}</span>
                <span className="mt-matn">
                  <b>{m.fio || t('Ismsiz')}</b>
                  <small>{telefonMatni(m.telefon)}</small>
                  {m.qoldiq > 0 ? <small className="mijoz-qoldiq">{t('Qoldiq {s}', { s: som(m.qoldiq) })}</small>
                    : m.qora_royxat ? <small className="mijoz-qoldiq">{t("Qora ro'yxat")}</small> : null}
                </span>
                <span className="mt-zakaz"><NavIkona nom="zakazlar" />{tn(m.zakazlar_soni || 0, '{n} zakaz')}</span>
                <NavIkona nom="ong" className="zt-ong" />
              </button>
            </li>
          ))}
        </ul>
        {jami > korinadigan.length && (rahbar ? (
          <button type="button" className="ikkinchi" disabled={band} onClick={yana}>{tn(qolganSoni, 'Yana {n} ta')}</button>
        ) : (  // sotuvchi butun bazani varaqlamaydi (7.4): qidiruvni aniqlashtiradi
          <p className="malumot">{t("Natija ko'p — qidiruvni aniqroq yozing: telefonning ko'proq raqami yoki ism-familiya.")}</p>
        ))}
      </div>
    )
  }
  return (
    <div className="stack mijoz-sahifa">
      {/* kanvas: ro'yxatda bo'lim boshida «+ Yangi zakaz» (mijoz kartasida — o'z tugmasi bor) */}
      {onYangiZakaz && (
        <BoshAmal><button type="button" className="bosh-tugma" onClick={() => onYangiZakaz()}><NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}</button></BoshAmal>
      )}
      {rahbar && (
        <section className="dash-kpi mijoz-kpi kpi-filtrlar" aria-label={t("Mijozlar ko'rsatkichlari")}>
          {KORSATKICHLAR.map((c) => (
            <KpiFiltr key={c.k || 'jami'} nom={c.nom} ikon={c.ikon} rang={c.rang} son={sonlar ? c.son(sonlar) : null}
              izoh={sonlar ? c.izoh(sonlar) : ''} xavf={sonlar && c.xavf?.(sonlar)} tanlangan={filtr === c.k}
              onBos={() => setFiltr(filtr === c.k ? '' : c.k)} />
          ))}
        </section>
      )}
      <div className="mijoz-tor">
      <section className="blok jadval-panel">
        <div className="jadval-asboblar">
          <h3 className="panel-nom">{nomlar[filtr] || t('Mijozlar')}</h3>
          {rahbar ? (
            <div className="tezkor-tablar" role="tablist" aria-label={t('Mijozlar')}>
              {[['', t('Hammasi')], ['qora', t("Qora ro'yxat")]].map(([k, nom]) => (
                <button key={nom} type="button" role="tab" aria-selected={filtr === k} className={filtr === k ? 'faol' : ''} onClick={() => setFiltr(k)}>{nom}</button>
              ))}
            </div>
          ) : <span className="tezkor-tablar" />}
          <label className="qidiruv-maydon">
            <NavIkona nom="qidiruv" className="tugma-ikon" />
            <input type="search" className="jadval-qidiruv" aria-label={t('Mijoz qidirish')} placeholder={t('Telefon yoki ism')} value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
        </div>
        {xato && <p className="xato jadval-bosh">{xato}</p>}
        {qisqa && <p className="malumot jadval-bosh">{t('Qidirish uchun telefon yoki ismning kamida 4 ta belgisini kiriting.')}</p>}
        {!qisqa && !xato && korinadigan.length === 0 && (
          <p className="malumot jadval-bosh">{filtr === 'qora' ? t("Qora ro'yxatda hech kim yo'q.") : filtr ? t("{nom}: hech kim yo'q.", { nom: nomlar[filtr] }) : t('Mijoz topilmadi.')}</p>
        )}
        {korinadigan.length > 0 && (
          <Tasma className="jadval-ora" pastki={84}>
            <table className="zakaz-jadval mijoz-jadval">
              <thead>
                {/* kanvas (MijozBolimShisha) ustunlari: Mijoz │ To'y │ Oxirgi zakaz │ Jami ijara │ Qoldiq */}
                <tr><th>{t('Mijoz')}</th><th className="tor-yashir">{t("To'y")}</th><th>{t('Oxirgi zakaz')}</th><th className="ong tor-yashir">{t('Jami ijara')}</th><th className="ong">{t('Qoldiq')}</th></tr>
              </thead>
              <tbody>
                {korinadigan.map((m) => (
                  <tr key={m.id} onClick={() => setTanlangan(m.id)} onMouseEnter={() => setKorilgan(m.id)} onFocus={() => setKorilgan(m.id)}
                    className={korinadiganMijoz?.id === m.id ? 'korilgan' : undefined}>
                    <td>
                      <button type="button" className="zakaz-katak">
                        <span className={`mijoz-belgi${m.qora_royxat ? ' qora' : ''}`} aria-hidden="true">{boshHarf(m)}</span>
                        <span className="zakaz-nom">
                          <b>{m.fio || t('Ismsiz')}{m.qora_royxat && <span className="holat qarz mijoz-qora">{t("Qora ro'yxat")}</span>}</b>
                          <small>{telefonMatni(m.telefon)}</small>
                        </span>
                      </button>
                    </td>
                    <td className="tor-yashir">{m.toy_sanasi ? (
                      <span className="zakaz-nom"><span>{sanaMatni(m.toy_sanasi)}</span><small>{toyQachon(m.toy_sanasi, bugun)}</small></span>
                    ) : <span className="malumot">—</span>}</td>
                    <td>{m.oxirgi ? (
                      <span className="mijoz-oxirgi"><span>#{m.oxirgi.raqam}{m.oxirgi.libos ? ` · ${m.oxirgi.libos}` : ''}</span>
                        <span className={`holat ${HOLAT_SINF[m.oxirgi.holat] || ''}`}>{ZAKAZ_HOLATLARI[m.oxirgi.holat]}</span></span>
                    ) : <span className="malumot">{m.zakazlar_soni ? tn(m.zakazlar_soni, '{n} ta') : '—'}</span>}</td>
                    <td className="ong tor-yashir"><b>{som(m.jami_summa)}</b></td>
                    <td className="ong">{m.qoldiq > 0 ? <b className="mijoz-qoldiq">{som(m.qoldiq)}</b> : <span className="malumot">—</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Tasma>
        )}
        {korinadigan.length > 0 && (
          <div className="r2-yana jadval-bosh">
            <span className="malumot">{t("{a} / {b} ko'rsatildi", { a: korinadigan.length, b: jami })}{jami > korinadigan.length && !rahbar ? ` — ${t('aniqroq qidiring')}` : ''}</span>
            {jami > korinadigan.length && (
              <button type="button" className="ikkinchi kichik" disabled={band} onClick={yana}>{tn(qolganSoni, 'Yana {n} ta')}</button>
            )}
          </div>
        )}
      </section>
      {/* kanvas: o'ngda — tanlangan (sichqoncha ostidagi yoki birinchi) mijoz va yaqin to'ylar */}
      {korinadiganMijoz && (
        <aside className="mijoz-yon" aria-label={t('Tanlangan mijoz')}>
          <MijozOldindan m={korinadiganMijoz} bugun={bugun} onOch={() => setTanlangan(korinadiganMijoz.id)} />
          {rahbar && <YaqinToylar bugun={bugun} onOch={setTanlangan} />}
        </aside>
      )}
      </div>
    </div>
  )
}

// kanvas qutilarida summa «so'm»siz (ixcham)
const sonMatn = (n) => guruhla(n)
const HOLAT_SINF = { vaqtinchalik: 'vaqtinchalik', chegirma_kutilmoqda: 'vaqtinchalik', bron: 'bron', berildi: 'berildi', qaytarildi: 'qarz', yopilgan: 'yopilgan' }
const bosHarflar = (ism) => (ism || '#').trim().split(/\s+/).slice(0, 2).map((x) => x[0]).join('').toUpperCase()
// «4 kundan keyin», «ertaga», «bugun», «o'tgan»
function toyQachon(sana, bugun) {
  const d = kunlarSoni(bugun, sana)
  return d === 0 ? t('bugun') : d === 1 ? t('ertaga') : d > 1 ? tn(d, '{n} kundan keyin') : t("o'tgan")
}

// O'ng panel: mijoz qisqacha — kanvasdagi «Tanlangan mijoz» kartasi (to'liq karta — «Profilni ochish»)
function MijozOldindan({ m, bugun, onOch }) {
  return (
    <section className="blok mijoz-oldindan">
      <div className="mo-bosh">
        <span className="km-avatar" aria-hidden="true">{bosHarflar(m.fio)}</span>
        <div className="mo-ism"><h3>{m.fio || t('Ismsiz')}</h3><small>{telefonMatni(m.telefon)}</small>
          <span className="mo-teglar">
            {m.zakazlar_soni >= 2 && <span className="holat bron">{t('Doimiy mijoz')}</span>}
            {m.qora_royxat && <span className="holat qarz">{t("Qora ro'yxat")}</span>}
          </span>
        </div>
      </div>
      <div className="km-sanalar">
        <div><small>{t('Zakazlar')}</small><b>{m.zakazlar_soni}</b></div>
        <div><small>{t('Jami ijara')}</small><b>{sonMatn(m.jami_summa)}</b></div>
        <div><small>{t('Qoldiq')}</small><b className={m.qoldiq > 0 ? 'mijoz-qoldiq' : undefined}>{sonMatn(m.qoldiq || 0)}</b></div>
      </div>
      {m.oxirgi && (
        <div className="mo-oxirgi"><small>{t('Oxirgi zakaz')}</small>
          <span><b>#{m.oxirgi.raqam}{m.oxirgi.libos ? ` · ${m.oxirgi.libos}` : ''}</b>
            <span className={`holat ${HOLAT_SINF[m.oxirgi.holat] || ''}`}>{ZAKAZ_HOLATLARI[m.oxirgi.holat]}</span></span>
          <small>{sanaMatni(m.oxirgi.olib_ketish)}</small>
        </div>
      )}
      <div className="mijoz-qator"><span>{t("To'y")}</span><b>{m.toy_sanasi ? `${sanaMatni(m.toy_sanasi)} · ${toyQachon(m.toy_sanasi, bugun)}` : t('kiritilmagan')}</b></div>
      <div className="qator mo-tugmalar">
        <button type="button" className="ikkinchi kichik" onClick={onOch}>{t('Profilni ochish')}</button>
        {m.telefon && <a className="mo-qongiroq" href={`tel:${m.telefon}`}><NavIkona nom="telefon" className="tugma-ikon" />{t("Qo'ng'iroq")}</a>}
      </div>
    </section>
  )
}

// Yaqin to'ylar (30 kun) — rahbarga, o'ng panel ostida
function YaqinToylar({ bugun, onOch }) {
  const [r, setR] = useState(null)
  useEffect(() => {
    mijozlarSahifa(sorov('', 'toy', 0))
      .then((d) => setR(d.natija.slice(0, 5))  /* server eng yaqinidan beradi */)
      .catch(() => setR([]))
  }, [])
  if (!r || r.length === 0) return null
  return (
    <section className="blok mijoz-toylar" aria-label={t("Yaqin to'ylar")}>
      <p className="panel-nom">{t("Yaqin to'ylar")}</p>
      <ul>
        {r.map((m) => (
          <li key={m.id}><button type="button" onClick={() => onOch(m.id)}>
            <span><b>{m.fio || telefonMatni(m.telefon)}</b><small>{sanaMatni(m.toy_sanasi)}</small></span>
            <span className="holat bron">{toyQachon(m.toy_sanasi, bugun)}</span>
          </button></li>
        ))}
      </ul>
    </section>
  )
}

const qoldiMatn = (qoldi) => (qoldi > 0 ? tn(qoldi, '{n} kun qoldi') : qoldi === 0 ? t('bugun') : t("o'tgan"))

// To'y kuni — «Profil haqida» panelida ixcham qator: sana, hafta kuni va qancha qolgani (shisha uslubi)
function ToyKuni({ sana }) {
  if (!sana) return <div className="mijoz-qator toy-kuni"><span>{t("To'y kuni")}</span><b>{t('kiritilmagan')}</b></div>
  const { y, m, d } = isoOch(sana)
  return (
    <div className="mijoz-qator toy-kuni"><span>{t("To'y kuni")}</span>
      <b>{d} {oyKunliToliq(m)} {y}, {haftaKuni(ustun(y, m, d)).toLowerCase()} · {qoldiMatn(kunlarSoni(bugunIso(), sana))}</b>
    </div>
  )
}

function Karta({ id, rahbar, onOrqaga, onZakaz, onYangiZakaz }) {
  const [m, setM] = useState(null)
  const [f, setF] = useState({})
  const [sabab, setSabab] = useState('')
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  // Telefon (maket): profil ostida tablar — «Zakazlar» (keyingi ish va zakazlar) va «Ma'lumot» (profil, tahrir, qora ro'yxat)
  const [tab, setTab] = useState('zakazlar')

  const yukla = useCallback(() => mijozKarta(id).then((d) => { setM(d); setF(d) }), [id])
  useEffect(() => { yukla().catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })) }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try { await fn(); setXabar({ turi: 'ok', matn: ok }); await yukla().catch(() => {}) } catch (e) { setXabar({ turi: 'xato', matn: xatoMatni(e) }) }
  }
  if (!m) return <p className="malumot">{xabar.matn || t('Yuklanmoqda…')}</p>
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value })
  // Ro'yxatda yo'q eski qiymat o'zgartirilmagan bo'lsa yuborilmaydi (server rad etardi, boshqa maydonlar ham saqlanmasdi)
  const manbaYuboriladi = f.manba !== m.manba || !m.manba || MANBA[m.manba]
  const tana = (x) => ({
    fio: x.fio || '', qoshimcha_telefon: x.qoshimcha_telefon || '', toy_sanasi: x.toy_sanasi || null,
    ...(manbaYuboriladi ? { manba: x.manba || '' } : {}),
    izoh: x.izoh || '', kiyim_olchami: x.kiyim_olchami || '', ...Object.fromEntries(OLCHAMLAR.map(([k]) => [k, x[k] === '' || x[k] == null ? null : Number(x[k])])),
  })
  const saqla = () => bajar(() => mijozOzgartir(id, faqatOzgargan(tana(f), tana(m))), t('Saqlandi.'))
  const faol = m.tarix.filter((z) => z.holat !== 'bekor')
  const olchamlar = [...(m.kiyim_olchami ? [[t("Kiyim o'lchami"), m.kiyim_olchami]] : []),
    ...OLCHAMLAR.filter(([k]) => m[k] != null).map(([k, nom]) => [nom, k === 'oyoq_olchami' ? m[k] : t('{n} sm', { n: m[k] })])]

  // Shisha uslubi (kanvas «Mijoz profili»): sarlavha — belgi, ism va ma'lumot qatori; 3 ko'rsatkich; chapda zakazlar, o'ngda profil
  const harf = (m.fio || '?').trim().split(/\s+/).slice(0, 2).map((s) => s[0]).join('').toUpperCase()
  const birinchi = faol.length ? faol[faol.length - 1] : null  // tarix raqam bo'yicha kamayib boradi — oxirgisi birinchi zakaz
  // kanvas: to'lanmagan qoldiq (faol zakazlar) va eng yaqin ish (kelgusi yoki mijozdagi zakaz)
  const qoldiqlilar = faol.filter((z) => z.qoldiq > 0)
  const qoldiqJami = qoldiqlilar.reduce((sum, z) => sum + z.qoldiq, 0)
  // jami qoldiq bir nechta zakazdan yig'ilsa, yonida hamma raqamlar: faqat birinchisi yozilsa, hammasi o'shaniki bo'lib ko'rinardi
  const qoldiqRaqamlar = qoldiqlilar.slice(0, 4).map((z) => `#${z.raqam}`).join(', ') + (qoldiqlilar.length > 4 ? ' …' : '')
  const keyingi = [...faol].filter((z) => ['vaqtinchalik', 'chegirma_kutilmoqda', 'bron', 'berildi'].includes(z.holat))
    .sort((a, b) => String(a.olib_ketish).localeCompare(String(b.olib_ketish)))[0]
  return (
    <div className={`stack karta mijoz-karta mk-tab-${tab}`}>
      <div className="karta-bosh mijoz-sarlavha">
        <button className="ikkinchi karta-orqaga" aria-label={t("Mijozlar ro'yxatiga qaytish")} onClick={onOrqaga}><NavIkona nom="chap" className="tugma-ikon" /></button>
        <span className="mijoz-avatar" aria-hidden="true">{harf}</span>
        <div className="mijoz-sarlavha-matn">
          <h2>{m.fio || telefonMatni(m.telefon)}</h2>
          <div className="mijoz-meta">
            <a href={`tel:${m.telefon}`}><NavIkona nom="telefon" className="tugma-ikon" />{telefonMatni(m.telefon)}</a>
            {m.qoshimcha_telefon && <a href={`tel:${m.qoshimcha_telefon}`}><NavIkona nom="telefon" className="tugma-ikon" />{telefonMatni(m.qoshimcha_telefon)}</a>}
            {m.toy_sanasi && <span>{t("To'y: {s}", { s: sanaMatni(m.toy_sanasi) })}</span>}
            {m.manba && <span>{t('{m} orqali', { m: MANBA[m.manba] || m.manba })}</span>}
            {faol.length > 1 && <span className="holat-pill bron">{t('Doimiy mijoz')} · {tn(faol.length, '{n} zakaz')}</span>}
            {m.qora_royxat && <span className="holat qarz">{t("Qora ro'yxat")}</span>}
          </div>
        </div>
        {/* Qaytgan mijoz: telefon va ism Yangi zakazga o'zi qo'yiladi (qayta terish va xato yo'q) */}
        {onYangiZakaz && (
          <button type="button" className="kichik r2m-yangi" onClick={() => onYangiZakaz({ telefon: m.telefon, fio: m.fio || '' })}>
            <NavIkona nom="qosh" className="tugma-ikon" />{t('Yangi zakaz')}
          </button>
        )}
      </div>

      {/* kanvas: to'lanmagan qoldiq haqida ogohlantirish qatori */}
      {qoldiqlilar.length > 0 && (
        <p className="ogohlantirish mijoz-ogoh" role="status">
          <span><b>{t("Qoldiq {s} to'lanmagan", { s: som(qoldiqJami) })}</b> — {qoldiqlilar.length > 1 ? qoldiqRaqamlar : `#${qoldiqlilar[0].raqam} ${qoldiqlilar[0].liboslar[0] || ''}, ${sanaMatni(qoldiqlilar[0].olib_ketish)}`}</span>
          <button type="button" className="ikkinchi kichik" onClick={() => onZakaz(qoldiqlilar[0].id)}>{t('Zakazni ochish')}</button>
        </p>
      )}
      <section className="dash-kpi mijoz-kpi" aria-label={t("Mijoz ko'rsatkichlari")}>
        <div className="dash-kpi-karta">
          <span className="kpi-plitka tilla"><NavIkona nom="zakazlar" className="kpi-ikon" /></span>
          <div className="kpi-matn"><span className="kpi-nom">{t('Zakazlar')}</span><b>{faol.length}</b>
            <small>{birinchi ? t('birinchisi — {s}', { s: sanaMatni(birinchi.olib_ketish) }) : t("hali zakaz yo'q")}</small></div>
        </div>
        <div className="dash-kpi-karta">
          <span className="kpi-plitka kok"><NavIkona nom="kassa" className="kpi-ikon" /></span>
          <div className="kpi-matn"><span className="kpi-nom">{t('Jami ijara')}</span><b>{som(faol.reduce((s, z) => s + z.jami, 0))}</b>
            <small>{t('bekor qilinganlarsiz')}</small></div>
        </div>
        <div className={`dash-kpi-karta${qoldiqJami ? ' xavf' : ''}`}>
          <span className="kpi-plitka pushti"><NavIkona nom="kassa" className="kpi-ikon" /></span>
          <div className="kpi-matn"><span className="kpi-nom">{t('Qoldiq')}</span><b className={qoldiqJami ? 'mijoz-qoldiq' : undefined}>{som(qoldiqJami)}</b>
            <small>{qoldiqlilar.length > 1 ? qoldiqRaqamlar : qoldiqlilar.length ? `#${qoldiqlilar[0].raqam} · ${qoldiqlilar[0].liboslar[0] || t('libos')}` : t("qarz yo'q")}</small></div>
        </div>
      </section>

      <div className="mk-tablar" role="tablist" aria-label={t("Profil bo'limlari")}>
        <button type="button" role="tab" aria-selected={tab === 'zakazlar'} className={tab === 'zakazlar' ? 'faol' : ''} onClick={() => setTab('zakazlar')}><NavIkona nom="zakazlar" />{t('Zakazlar')}</button>
        <button type="button" role="tab" aria-selected={tab === 'malumot'} className={tab === 'malumot' ? 'faol' : ''} onClick={() => setTab('malumot')}><NavIkona nom="profil" />{t("Ma'lumot")}</button>
      </div>

      <div className="karta-ong">
        {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`}>{xabar.matn}</p>}
        {/* kanvas «Keyingi ish»: eng yaqin faol zakaz — qachon, qancha qoldiq */}
        {keyingi && (
          <section className="blok mijoz-keyingi" aria-label={t('Keyingi ish')}>
            <h3>{t('Keyingi ish')}</h3>
            <button type="button" className="mk-zakaz" onClick={() => onZakaz(keyingi.id)}>
              <span className="mk-rasm" aria-hidden="true">{keyingi.rasm ? <img src={keyingi.rasm} alt="" /> : <StandartRasm />}</span>
              <span className="mk-matn"><b>{keyingi.liboslar[0] || t('Zakaz')} {keyingi.holat === 'berildi' ? t('mijozda') : t('beriladi')}</b>
                <small>#{keyingi.raqam} · {sanaMatni(keyingi.olib_ketish)} – {sanaMatni(keyingi.qaytarish)}</small>
                {/* sana o'tib ketgan bo'lsa — «keyingi» emas, kechikkan ish (avval 24-noyabr broni dekabrda oddiy «beriladi» edi) */}
                {(() => {
                  const b = new Date(); const bugunS = `${b.getFullYear()}-${String(b.getMonth() + 1).padStart(2, '0')}-${String(b.getDate()).padStart(2, '0')}`
                  if (keyingi.holat === 'berildi' && String(keyingi.qaytarish) < bugunS) return <span className="holat qarz">{t("Qaytarish kuni o'tgan")}</span>
                  if (keyingi.holat !== 'berildi' && String(keyingi.olib_ketish) < bugunS) return <span className="holat qarz">{t("Olib ketish kuni o'tgan")}</span>
                  return null
                })()}</span>
            </button>
            <div className="mijoz-qator"><span>{t('Olinadigan qoldiq')}</span><b className={keyingi.qoldiq ? 'mijoz-qoldiq' : undefined}>{som(keyingi.qoldiq)}</b></div>
            <div className="mijoz-qator"><span>{t("To'langan")}</span><b>{som(keyingi.tolangan)}</b></div>
          </section>
        )}
        {/* Profil haqida: to'y kuni, qayerdan keldi, o'lchamlar, izoh */}
        <section className="blok mijoz-varaq" aria-label={t('Profil haqida')}>
          <h3>{t('Profil haqida')}</h3>
          <ToyKuni sana={m.toy_sanasi} />
          <div className="mijoz-qator"><span>{t('Qayerdan keldi')}</span><b>{MANBA[m.manba] || m.manba || '—'}</b></div>
          {m.qoshilgan && <div className="mijoz-qator"><span>{t("Qo'shilgan")}</span><b>{sanaMatni(m.qoshilgan)}</b></div>}
          {m.qoshgan && <div className="mijoz-qator"><span>{t("Qo'shgan xodim")}</span><b>{m.qoshgan}</b></div>}
          {olchamlar.length > 0 && (
            <dl className="mijoz-olchamlar">
              {olchamlar.map(([nom, v]) => <div key={nom}><dt>{nom}</dt><dd>{v}</dd></div>)}
            </dl>
          )}
          {m.izoh && <p className="malumot">{m.izoh}</p>}
          {m.qora_royxat && m.qora_royxat_sabab && <p className="malumot">{t("Qora ro'yxat sababi: {s}", { s: m.qora_royxat_sabab })}</p>}
        </section>
        {/* Tahrir bloki yopiq: ma'lumot varaqada ko'rinib turibdi, telefonda sahifa cho'zilmaydi (B-33) */}
        <details className="blok amal">
          <summary>{t("Ma'lumotlarni tahrirlash")}</summary>
          <div className="stack">
            <label>{t('F.I.O.')}<input value={f.fio || ''} maxLength={200} onChange={set('fio')} /></label>
            <label>{t("Qo'shimcha telefon")}<input inputMode="tel" maxLength={20} value={f.qoshimcha_telefon || ''} onChange={set('qoshimcha_telefon')} /></label>
            <div className="libos-narxlar">
              <label>{t("To'y sanasi")}<input type="date" value={f.toy_sanasi || ''} onChange={set('toy_sanasi')} /></label>
              <label>{t('Qayerdan keldi')}
                <select value={f.manba || ''} onChange={set('manba')}>
                  <option value="">{t("— ko'rsatilmagan —")}</option>
                  {Object.entries(MANBA).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                  {f.manba && !MANBA[f.manba] && <option value={f.manba}>{t('{m} (eski qiymat)', { m: f.manba })}</option>}
                </select>
              </label>
            </div>
            <label>{t("Kiyim o'lchami (libosdagidek: 44, M …)")}
              <input value={f.kiyim_olchami || ''} maxLength={20} onChange={set('kiyim_olchami')} />
            </label>
            <p className="malumot">{t("O'lchamlar, sm (ixtiyoriy) — libos tanlashda filtrga o'zi qo'yiladi")}</p>
            <div className="olcham-tor">
              {OLCHAMLAR.map(([k, nom]) => (
                <label key={k}>{nom}<input type="number" value={f[k] ?? ''} onChange={set(k)} /></label>
              ))}
            </div>
            <label>{t('Izoh')}<input value={f.izoh || ''} maxLength={300} onChange={set('izoh')} /></label>
            <button onClick={saqla}>{t('Saqlash')}</button>
          </div>
        </details>

        {rahbar && (
          <details className="blok amal">
            <summary>{t("Qora ro'yxat")}</summary>
            <div className="stack">
              {m.qora_royxat ? (
                <button className="ikkinchi" onClick={() => bajar(() => mijozQoraRoyxat(id, false), t("Qora ro'yxatdan chiqarildi."))}>
                  {t("Qora ro'yxatdan chiqarish")}
                </button>
              ) : (
                <>
                  <label>{t('Sabab')}<input placeholder={t('Masalan: libosni buzib qaytargan')} value={sabab} maxLength={300} onChange={(e) => setSabab(e.target.value)} /></label>
                  <button className="xavfli" disabled={!sabab.trim()}
                    onClick={() => bajar(() => mijozQoraRoyxat(id, true, sabab), t("Qora ro'yxatga qo'shildi."))}>{t("Qora ro'yxatga qo'shish")}</button>
                </>
              )}
            </div>
          </details>
        )}
      </div>

      <section className="blok karta-tolovlar jadval-panel">
        <h3>{t('Zakazlar')} ({m.tarix.length})</h3>
        {m.tarix.length === 0 && <p className="malumot">{t("Hali zakaz yo'q.")}</p>}
        {m.tarix.length > 0 && (
          <div className="jadval-ora">
            <table className="zakaz-jadval mijoz-zakazlar">
              <thead><tr><th>{t('Zakaz')}</th><th>{t('Libos')}</th><th className="tor-yashir">{t('Ijara muddati')}</th><th>{t('Holat')}</th>
                <th className="ong tor-yashir">{t('Ijara')}</th><th className="ong tor-yashir">{t("To'langan")}</th><th className="ong">{t('Qoldiq')}</th></tr></thead>
              <tbody>
                {m.tarix.map((z) => (
                  <tr key={z.id} className="tarix-qator" onClick={() => onZakaz(z.id)}>
                    <td><button type="button" className="mk-raqam">#{z.raqam}</button></td>
                    <td><span className="mk-libos"><span className="mk-rasm" aria-hidden="true">{z.rasm ? <img src={z.rasm} alt="" loading="lazy" /> : <StandartRasm />}</span>
                      <span className="zakaz-nom"><b>{z.liboslar.join(', ') || '—'}</b>{z.olcham && <small>{t("o'lcham {o}", { o: z.olcham })}</small>}</span></span></td>
                    <td className="tor-yashir">{sanaMatni(z.olib_ketish).slice(0, 5)}{z.qaytarish && z.qaytarish !== z.olib_ketish ? ` – ${sanaMatni(z.qaytarish).slice(0, 5)}` : ''}</td>
                    <td><span className={`holat ${holatSinfi(z.holat)}`}>{ZAKAZ_HOLATLARI[z.holat] || z.holat}</span></td>
                    <td className="ong tor-yashir">{som(z.jami)}</td>
                    <td className="ong tor-yashir">{som(z.tolangan)}</td>
                    <td className="ong">{z.qoldiq > 0 ? <b className="mijoz-qoldiq">{som(z.qoldiq)}</b> : <span className="malumot">—</span>}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
