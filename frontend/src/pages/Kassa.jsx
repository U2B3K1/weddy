import { useCallback, useEffect, useRef, useState } from 'react'
import useOxirgi from '../oxirgi'
import Info from '../components/Info'
import Hujjat from '../components/Hujjat'
import StandartRasm from '../components/StandartRasm'
import NavIkona from '../components/NavIkona'
import Tasma from '../components/Tasma'
import { Bezak, IjaraSana, Muhr } from '../components/Varaq'
import Oyna from '../components/Oyna'
import Tasdiq from '../components/Tasdiq'
import SmenaTugma from '../components/SmenaTugma'
import AmalToast from '../components/AmalToast'
import PulOlish from '../components/PulOlish'
import {
  inkassatsiyaQil, kassaZaloglar, smenaChiqish, smenaHolati, smenaOchishIzoh, smenaQoshilish, smenaYopish, smenalarRoyxat, som, sozlamalar,
  otkazmaTasdiq, tolovQabul, topshiriqQabul, xarajatModdalari, xarajatYarat, xarajatlar, tolovKutayotganlar, xatoMatni, zalogBelgila,
  guruhla, sanaMatni,
} from '../api'
import SummaInput from '../components/SummaInput'
import { ChekKorish, ChekMaydoni } from '../components/TolovTanlov'
import { oyKunli } from '../components/kalendar/sana'
import { belgili, t, tn } from '../lugat'
import { harakatTavsifi, serverNomi } from '../nomlar'
import Sahifali from '../components/Sahifalash'
import KpiFiltr from '../components/KpiFiltr'

// Sotuvchi kassadan to'laydigan kundalik xarajatlar; salonning o'z moddalari ham chiqadi (FT-13.1)
// Bitta bosish — bitta amal: so'rov ketayotganda tugma bloklanadi (jonli sinov, 2026-12-01: tez ikki bosilgan
// «Xarajatni yozish» ikkita xarajat yozgan edi). `ishla(fn)` band paytida chaqirilsa hech narsa qilmaydi.
function useBand() {
  const [band, setBand] = useState(false)
  const ref = useRef(false)
  const ishla = useCallback(async (fn) => {
    if (ref.current) return false
    ref.current = true; setBand(true)
    try { return await fn() } finally { ref.current = false; setBand(false) }
  }, [])
  return [band, ishla]
}

const KASSA_MODDALARI = ['tozalash', 'tamir', 'kommunal', 'reklama', 'transport', 'boshqa']  // maket tartibi (egasi, 2026-12-08)
// Click/Payme hozircha ishlatilmaydi (2026-11-01) — kerak bo'lsa ro'yxatga qaytariladi, server ularni qabul qiladi
const USULLAR = [['naqd', t('Naqd')], ['karta', t('Terminal')], ['otkazma', t("O'tkazma")]]
const USUL_NOMI = { ...Object.fromEntries(USULLAR), click: 'Click', payme: 'Payme' }
// To'lov usuli ikonkalari (shisha maketidagidek): naqd — pul, terminal — karta, o'tkazma — ikki yo'nalish
const USUL_IKON = {
  naqd: 'M2 6h20v12H2zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5',
  karta: 'M3 5h18v14H3zM3 10h18M7 15h4',
  otkazma: 'M4 8h14l-3-3M20 16H6l3 3',
}
// To'lov kutayotganlar guruhlari: bugun (olib ketish kuni kelgan yoki o'tgan bron), oldindan to'lov, qarzi bor (berilgan/qaytarilgan)
// «Bugun» — faqat bugun olib ketiladiganlar; kuni o'tib ketgan bronlar alohida (avval bir oy oldingi bron ham «Bugun» ostida edi)
const POS_GURUHLAR = [['bugun', t('Bugun')], ['otgan', t("Olib ketish kuni o'tgan")], ['oldin', t("Oldindan to'lov")], ['qarz', t('Qarzi bor')]]
const POS_HOLAT = { vaqtinchalik: t('avanssiz'), chegirma_kutilmoqda: t('chegirma kutilmoqda'), bron: t('bron'), berildi: t('mijozda'), qaytarildi: t('qaytarilgan') }
// (676) garov qaytarish sharti — server tuzilgan qismlarni beradi (tayyor «shart» matni o'zbekcha); eski javobda — o'sha matn
const shartMatni = (x) => (x.shart_qarz ? t("qarz {s} to'langanda", { s: som(x.shart_qarz) })
  : x.shart_liboslar ? t('{nomlar} qaytarilganda', { nomlar: x.shart_liboslar.join(', ') || t('libos') }) : x.shart)
const sanaQisqa = (iso) => { const [, m, d] = String(iso).split('-').map(Number); return `${d} ${oyKunli(m - 1)}` }
// Maket: telefon kassa ekranida qisman yashirin (+998 90 *** ** 67) — mijoz yonida turgan bo'lishi mumkin
const telefonYashir = (tel) => { const r = String(tel || '').replace(/\D/g, ''); return r.length === 12 && r.startsWith('998') ? `+998 ${r.slice(3, 5)} *** ** ${r.slice(10)}` : (tel || '') }
// Libos ustunidagi ikkinchi qator (maket): avanssiz bron qachon bo'shashi, qarzdorda — kechikish yoki qaytgan sana; aks holda ijara sanasi
function posIzoh(x, g, bugun, hozir) {
  if (x.holat === 'vaqtinchalik' && x.bron_muddati) {
    const soat = Math.ceil((new Date(x.bron_muddati).getTime() - hozir) / 3600000)
    const qachon = soat <= 1 ? t('1 soat ichida') : soat < 48 ? tn(soat, '{n} soatda') : tn(Math.round(soat / 24), '{n} kunda')
    return { matn: `${t('avanssiz')} · ${t("{qachon} bo'shaydi", { qachon })}`, tur: 'ogoh' }
  }
  if (g === 'qarz') {
    if (x.holat === 'berildi' && String(x.qaytarish) < bugun) {
      const kun = Math.round((new Date(bugun).getTime() - new Date(x.qaytarish).getTime()) / 86400000)
      return { matn: tn(kun, '{n} kun kechikdi'), tur: 'qizil' }
    }
    if (x.holat === 'qaytarildi') return { matn: t('qaytardi {sana}', { sana: sanaQisqa(x.qaytarish) }) }
    return { matn: `${t('mijozda')} · ${t('{sana} gacha', { sana: sanaQisqa(x.qaytarish) })}` }
  }
  return { bugun: String(x.olib_ketish) === bugun }
}
const posGuruhi = (x, bugun) => (!['vaqtinchalik', 'bron'].includes(x.holat) ? 'qarz' : String(x.olib_ketish) === bugun ? 'bugun' : String(x.olib_ketish) < bugun ? 'otgan' : 'oldin')
// Smena ochiq bo'lishini talab qiladigan bo'limlar (yangi zakaz va tarix — talab qilmaydi)
const SMENA_KERAK = ['tolov', 'xarajat', 'inkassatsiya', 'zalog', 'hisobot']
// planshet va kompyuterda «dastur kabi» bitta ekranga sig'adigan bo'limlar (egasi, 2026-12-08: «Bir sahifaga sig'ishi kerak. Dastur kabi statik tursin»)
const STATIK = ['xarajat', 'tolov', 'inkassatsiya', 'hisobot', 'yangi', 'tarix', 'zalog', 'olish']  // hisobot — egasi, 2026-12-08: «smena hisoboti sig'magan»

// 4.12: Kassa — POS ish joyi. Tepada smena paneli (holat, kim ishlayapti, kassadagi naqd, smena amallari),
// ostida ichki bo'limlar (App'dagi segment): yangi zakaz, to'lov qabul qilish, xarajat, inkassatsiya, garovlar,
// smena hisoboti, tarix. Summalar raqamli klaviaturadan kiritiladi — planshetda barmoq bilan qulay.
// `onZakaz(id, amal)` (ixtiyoriy, App) — to'lovdan keyin zakaz kartasini ochish; amal 'berish' — berish formasiga
export default function Kassa({ rahbar, bolim, onBolim, onHolatOzgardi, yangiZakaz, yangiYopiq, tolovZakaz, onZakaz, onSahifa }) {
  const [s, setS] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const [oyna, setOyna] = useState(null) // 'ochish' | 'chiqish' | 'yopish'
  // Oyna ichidagi amal xatosi: oyna ochiq qoladi, xato tugma ustida (sahifaga — parda ortiga — yozilmaydi)
  const [oynaXato, setOynaXato] = useState('')
  const yopOyna = useCallback(() => setOyna(null), [])

  // Smena holati App'dagi qo'ng'iroqcha va boshqa joylarga ham kerak: yuklangach onHolatOzgardi chaqiriladi.
  const yukla = useCallback(() => smenaHolati().then((r) => { setS(r); onHolatOzgardi?.() }), [onHolatOzgardi])
  useEffect(() => { yukla() }, [yukla])

  const bajar = async (fn, ok) => {
    setXabar({ turi: '', matn: '' })
    try {
      const r = await fn()
      setXabar({ turi: 'ok', matn: typeof ok === 'function' ? ok(r) : ok, bolim, n: Date.now() })
      await yukla().catch(() => {})  // (747) amal bajarildi: qayta yuklash xatosi uni «xato» qilmasin — forma to'lgan qolib, qayta bosilsa ikki marta yozilardi
      return true
    } catch (e) {
      setXabar({ turi: 'xato', matn: xatoMatni(e), kod: e.response?.data?.kod, bolim, n: Date.now() })
      return false
    }
  }
  const ochOyna = (n) => { setOynaXato(''); setOyna(n) }
  // Muvaffaqiyatda oyna yopiladi, natija sahifada; xatoda oyna ochiq qoladi va xato oyna ichida ko'rinadi
  const oynada = (fn, ok) => async (...a) => {
    setOynaXato('')
    try {
      const r = await fn(...a)
      setOyna(null)
      setXabar({ turi: 'ok', matn: typeof ok === 'function' ? ok(r) : ok, bolim, n: Date.now() })
      await yukla().catch(() => {})  // (747) amal bajarildi: qayta yuklash xatosi uni «xato» qilmasin — forma to'lgan qolib, qayta bosilsa ikki marta yozilardi
      return true
    } catch (e) {
      setOynaXato(xatoMatni(e))
      return false
    }
  }

  if (!s) return <p className="malumot">{t('Yuklanmoqda…')}</p>
  const smenaYoq = !s.ochiq && SMENA_KERAK.includes(bolim)
  const kutayotgan = (
    <>
      <Kutayotgan royxat={s.kutayotgan} onQabul={(tp, summa) => bajar(() => topshiriqQabul(tp.id, summa), (r) => t('Qabul qilindi: {s}.', { s: som(r.qabul_summa) }))} />
      <Otkazmalar royxat={s.otkazmalar} onTasdiq={(tp, keldi) => bajar(() => otkazmaTasdiq(tp.id, keldi),
        keldi ? t('Tasdiqlandi: pul keldi.') : t("Kelmadi deb belgilandi: to'lov hisobdan chiqarildi, xodimga xabar ketdi."))} />
    </>
  )

  // Telefon (maket 2026-11-10): Kassa bosh ekrani — kassadagi naqd, bugungi kirim, Kirim / Chiqim va bo'limlar ro'yxati
  if (bolim === 'uy' && s.pul_oladi) {
    const kirim = Object.values(s.usullar || {}).reduce((a, b) => a + b, 0)
    const usullar = Object.entries(s.usullar || {}).filter(([, v]) => v > 0)
    const qatorlar = [['hisobot', t('Smena hisoboti'), 'hujjat'], ['yangi', t('Yangi zakaz'), 'yangi'], ['inkassatsiya', t('Pul topshirish'), 'seyf'],
      ['zalog', t('Garovlar'), 'qalqon'], ...(rahbar ? [['olish', t('Pul olish'), 'hamyon'], ['tarix', t('Smenalar tarixi'), 'tarix']] : [])]
    const ot = (id) => { onBolim(id); window.scrollTo(0, 0) }
    return (
      <div className="pos kassa-tel kassa-uy">
        <span className={`ku-smena${s.ochiq ? ' ochiq' : ''}`}><i aria-hidden="true" />{s.ochiq ? t('Smena ochiq') : t('Smena yopiq')}{s.filial ? ` · ${s.filial}` : s.umumiy_kassa ? ` · ${t('Umumiy kassa')}` : ''}</span>
        <AmalToast xabar={xabar} onYop={() => setXabar({ turi: '', matn: '' })} />
        {kutayotgan}
        <section className="blok tb-karta ku-naqd" aria-label={t('Kassadagi naqd')}>
          <h3><NavIkona nom="kassa" />{t('Kassadagi naqd')}</h3>
          {s.ochiq ? <b>{som(s.hisobot.hisobdagi_qoldiq)}</b> : (
            <>
              {s.filial_kerak ? <p className="malumot">{t("Har filialning o'z kassasi bor. Smena ochish uchun yuqori panelda filialni tanlang.")}</p> : (
                <>
                  <p className="malumot">{t("Smena yopiq — to'lov qabul qilish uchun smenani oching.")}</p>
                  <button type="button" className="bosh-tugma" onClick={() => ochOyna('ochish')}>{t('Smenani ochish')}</button>
                </>
              )}
            </>
          )}
        </section>
        {s.ochiq && (
          <section className="blok tb-karta ku-kirim" aria-label={t('Smenadagi kirim')}>
            <h3><NavIkona nom="pastga" />{t('Smenadagi kirim')}</h3>
            <b>{som(kirim)}</b>
            <small>{usullar.length ? usullar.map(([u, v]) => `${USUL_NOMI[u] || u} ${som(v)}`).join(' · ') : t("Bu smenada to'lov olinmagan")}</small>
          </section>
        )}
        <div className="tb-juft">
          <button type="button" className="blok tb-karta ku-amal" onClick={() => ot('tolov')}><NavIkona nom="qosh" /><span>{t('Kirim')}</span></button>
          <button type="button" className="blok tb-karta ku-amal" onClick={() => ot('xarajat')}><i className="ku-minus" aria-hidden="true" /><span>{t('Chiqim')}</span></button>
        </div>
        {qatorlar.map(([id, nom, ikon]) => (
          <button key={id} type="button" className="blok tb-karta tb-qator" onClick={() => ot(id)}
            disabled={id === 'yangi' && !!yangiYopiq} title={id === 'yangi' && yangiYopiq ? yangiYopiq : undefined}>
            <NavIkona nom={ikon} /><span>{nom}</span><NavIkona nom="ong" className="nav-ikon tb-ong" />
          </button>
        ))}
        {oyna === 'ochish' && (
          <Oyna sarlavha={t('Smenani ochish')} onYop={yopOyna}>
            <SmenaOchish seyfda={s.seyfda} avto={s.oldingi_avtomatik} xato={oynaXato} onYuborish={oynada((q, izoh) => smenaOchishIzoh(q, izoh), t('Smena ochildi.'))} />
          </Oyna>
        )}
      </div>
    )
  }

  // «Alohida kassir» rejimida sotuvchi pul olmaydi: faqat zakaz rasmiylashtiradi, mijozni kassaga yuboradi
  if (!s.pul_oladi) {
    return (
      <div className="pos">
        <AmalToast xabar={xabar} onYop={() => setXabar({ turi: '', matn: '' })} />
        {kutayotgan}
        {bolim === 'yangi' ? yangiZakaz : (
          <section className="blok pos-bosh">
            <h3>{t('Pulni kassir qabul qiladi')}</h3>
            <p className="malumot">{t("Bu salonda siz zakaz olasiz, to'lovni esa kassir qabul qiladi — mijozni kassaga yuboring. Zakazingizga kirgan pul statistikada sizning nomingizga yoziladi.")}</p>
          </section>
        )}
      </div>
    )
  }

  return (
    <div className={`pos kassa-tel${bolim === 'yangi' ? ' kassa-yangi' : ''}${STATIK.includes(bolim) && !smenaYoq ? ' kassa-statik' : ''}`}>
      {/* telefon: tablar o'rnida — Kassa bosh ekraniga qaytish (maket) */}
      <button type="button" className="havola kassa-orqaga" onClick={() => { onBolim('uy'); window.scrollTo(0, 0) }}><NavIkona nom="chap" className="tugma-ikon" />{t('Kassa')}</button>
      {/* «Yangi zakaz»da smena — ikkinchi darajali: telefonda bir qator (holat va naqd). «Smena hisoboti»da amallar «Kun yakuni»da. */}
      <SmenaPaneli s={s} rahbar={rahbar} ixcham={bolim === 'yangi'} amalsiz={bolim === 'hisobot' && s.men_ishtirokchi}
        ochishTugmasi={!smenaYoq && !s.filial_kerak} onOch={() => ochOyna('ochish')} onQoshil={() => bajar(smenaQoshilish, t("Smenaga qo'shildingiz."))}
        onChiq={() => ochOyna('chiqish')} onYop={() => ochOyna('yopish')} onHisobot={() => onBolim('hisobot')} />
      {kutayotgan}
      {xabar.bolim === bolim && (  // eski xabar boshqa bo'limga o'tganda qolib ketmasin
        <AmalToast xabar={xabar} onYop={() => setXabar({ turi: '', matn: '' })}>
          {xabar.turi === 'xato' && (
            <SmenaTugma kod={xabar.kod} onKassa={() => ochOyna('ochish')}
              onTayyor={() => { setXabar({ turi: 'ok', matn: t("Smenaga qo'shildingiz. Amalni qayta bajaring."), bolim, n: Date.now() }); yukla() }} />
          )}
        </AmalToast>
      )}

      {smenaYoq ? (
        <section className="blok pos-bosh varaq">
          <h3>{t('Smena yopiq')}</h3>
          <Bezak />
          {s.filial_kerak ? <p className="varaq-izoh">{t("Har filialning o'z kassasi bor. Smena ochish uchun yuqori panelda filialni tanlang.")}</p> : (
            <>
              <p className="varaq-izoh">{t("To'lov, xarajat va inkassatsiya uchun avval smenani oching — kassadagi naqd pul sanaladi.")}</p>
              <button onClick={() => ochOyna('ochish')}>{t('Smenani ochish')}</button>
            </>
          )}
        </section>
      ) : (
        <>
          {bolim === 'yangi' && yangiZakaz}
          {bolim === 'tolov' && <TolovPOS key={tolovZakaz?.n} boshZakaz={tolovZakaz?.id} onTolandi={yukla} onSmenaOchish={() => ochOyna('ochish')} onZakaz={onZakaz} />}
          {bolim === 'xarajat' && (
            <XarajatPOS s={s} rahbar={rahbar} onBarchasi={rahbar && onSahifa ? () => onSahifa('hisobotlar:xarajat') : null}
              onYuborish={(b) => bajar(() => xarajatYarat(b), !b.kassadan ? t("Xarajat yozildi — kassadagi naqdga ta'sir qilmaydi.")
                : rahbar ? t('Xarajat kassadan yozildi.') : t("Xarajat kassadan yozildi (rahbar tasdig'ini kutadi)."))} />
          )}
          {bolim === 'inkassatsiya' && (
            <InkassatsiyaPOS s={s} rahbarlar={s.rahbarlar} hamkasblar={s.hamkasblar || []} smenada={(s.xodimlar || []).map((x) => x.id)}
              onYuborish={(summa, izoh, k) => bajar(() => inkassatsiyaQil(k.rahbar ? { summa, izoh, rahbar: k.id } : { summa, izoh, kimga: k.id }),
                k.ozi ? t('Kassadan olindi: {s} — smenangizdan ayirildi.', { s: som(summa) }) : k.rahbar ? t('Inkassatsiya yozildi — rahbar Telegramda tasdiqlaydi.')
                  : t('Pul topshirildi: {ism} — u sanab, «Qabul qildim»ni bosadi.', { ism: k.ism }))} />
          )}
          {bolim === 'zalog' && <ZalogTekshiruvi onOzgardi={yukla} onZakaz={onZakaz} />}
          {bolim === 'hisobot' && <SmenaKorsatkichlari s={s} />}
          {/* chap ustunda «Naqd pul hisobi» va ostida «Kun yakuni» (yopishdan oldingi tekshiruvlar) — eni va ko'rinishi bir xil;
              o'ngda «Pul harakatlari» chap ustun bo'yicha cho'ziladi (egasi, 2026-12-06: bloklar har xil enda va bo'sh joy bilan turardi) */}
          {bolim === 'hisobot' && (
            <div className="kassa-smena-tor">
              <div className="kassa-smena-chap">
                <Hisobot h={s.hisobot} ochilgan={s.ochilgan} />
                <KunYakuni s={s} onBolim={onBolim} onChiq={() => ochOyna('chiqish')} onYop={() => ochOyna('yopish')} />
              </div>
              <PulHarakatlari royxat={s.harakatlar || []} />
            </div>
          )}
          {bolim === 'olish' && rahbar && <PulOlish onOlindi={yukla} />}
          {bolim === 'tarix' && rahbar && <YopilganSmenalar />}
        </>
      )}

      {oyna === 'ochish' && (
        <Oyna sarlavha={t('Smenani ochish')} onYop={yopOyna}>
          <SmenaOchish seyfda={s.seyfda} avto={s.oldingi_avtomatik} xato={oynaXato}
            onYuborish={oynada((q, izoh) => smenaOchishIzoh(q, izoh), t('Smena ochildi.'))} />
        </Oyna>
      )}
      {oyna === 'chiqish' && (
        <Oyna sarlavha={t('Pulni topshirib chiqish')} onYop={yopOyna}>
          <PulTopshirish s={s} xato={oynaXato} onYuborish={oynada((summa, kimga) => smenaChiqish(summa, kimga),
            (r) => `${r.ozi ? t("Chiqdingiz. Pulni o'zingiz oldingiz.") : t('Chiqdingiz. Pul topshirildi: {kim} — u tasdiqlaydi.', { kim: r.kimga })}${r.farq ? ` ${t('Farq: {s}', { s: som(r.farq) })}` : ''}`)} />
        </Oyna>
      )}
      {oyna === 'yopish' && (
        <Oyna sarlavha={t('Smenani yopish')} onYop={yopOyna} keng>
          <SmenaYopish hisobda={s.mening_hisobim ?? s.hisobot.hisobdagi_qoldiq} tekshirilmagan={s.zalog_tekshirilmagan} rahbarlar={s.rahbarlar} ozim={s.ozim} pulGarov={s.pul_garov}
            terminalda={s.terminal_tizimda} xato={oynaXato} onQaytish={yopOyna}
            onYuborish={oynada((summa, izoh, rahbar, terminal) => smenaYopish(summa, izoh, rahbar, terminal), (r) => t('Smena yopildi. Farq: {s}', { s: som(r.farq) }))} />
        </Oyna>
      )}
    </div>
  )
}

// Oyna ichidagi amal xatosi — yuboradigan tugma ustida; ekran o'quvchi darhol o'qiydi
const OynaXato = ({ matn }) => (matn ? <p className="xato oyna-xato" role="alert">{matn}</p> : null)

// Smenani yopish faqat oxirgi qolgan ishtirokchiga mumkin (backend ham shuni tekshiradi)
const yolgizmi = (s) => s.men_ishtirokchi && s.ishtirokchilar.length === 1

// Smena paneli: POS'dagi «kassir chizig'i» — har bo'limda tepada. Faqat bajarib bo'ladigan amal tugmasi chiqadi:
// yolg'iz ishtirokchiga — «Smenani yopish», hamkasbi bor ishtirokchiga — «Pulni topshirib chiqish», smenada yo'qqa — «Smenaga qo'shilish».
// `ixcham` — «Yangi zakaz»da telefonda bir qator; `amalsiz` — amallar sahifaning o'zida («Kun yakuni»);
// `ochishTugmasi` — smena yopiq va sahifada «Smena yopiq» varaqasi (o'z tugmasi bilan) bo'lmasa.
function SmenaPaneli({ s, rahbar, ixcham, amalsiz, ochishTugmasi, onOch, onQoshil, onChiq, onYop, onHisobot }) {
  if (!s.ochiq) {
    return (
      <div className={`smena-panel yopiq${ixcham ? ' ixcham' : ''}`}>
        <span className="smena-holat"><i aria-hidden="true" />{t('Smena yopiq')}{s.filial ? ` · ${s.filial}` : ''}</span>
        {ochishTugmasi && (<>
          <span className="malumot">{t("To'lov qabul qilish uchun smenani oching")}</span>
          {/* «Yangi zakaz»da smena shart emas — tugma zakaz tugmalari bilan raqobat qilmasin */}
          <button className={ixcham ? 'ikkinchi kichik' : 'kichik'} onClick={onOch}>{t('Smenani ochish')}</button>
        </>)}
      </div>
    )
  }
  const yolgiz = yolgizmi(s)
  return (
    <div className={`smena-panel${ixcham ? ' ixcham' : ''}`}>
      {/* Maket (KassaShisha): «Smena ochiq · Malika │ Naqd … Terminal … O'tkazma … │ amal» */}
      {/* ikkinchi qatorda — smena qachondan va qancha vaqtdan beri ochiq (egasi, 2026-12-08: «anglashmovchilik bo'lmasin»);
          kechadan beri ochiq bo'lsa — sariq */}
      <span className="smena-holat ochiq"><i aria-hidden="true" />
        <span className="smena-holat-matn">
          <span>{t('Smena ochiq')} · {s.ishtirokchilar.join(', ')}{s.filial ? ` · ${s.filial}` : s.umumiy_kassa ? ` · ${t('Umumiy kassa')}` : ''}</span>
          {s.ochilgan && (
            <small className={kunYozuvi(s.ochilgan) !== t('Bugun') ? 'uzoq' : undefined}>
              {t('{v} dan · {d} ochiq', { v: kunliSoat(s.ochilgan), d: davomiylik(s.ochilgan) })}
            </small>
          )}
        </span>
      </span>
      {s.yuborilgan?.length > 0 && <span className="smena-kim" title={s.yuborilgan.map((tp) => t('{kim} hali tasdiqlamadi: {s}', { kim: tp.kimga, s: som(tp.summa) })).join(' · ')}>
        {s.yuborilgan.map((tp) => <small key={tp.id} className="malumot">{t('{kim} hali tasdiqlamadi: {s}', { kim: tp.kimga, s: som(tp.summa) })}</small>)}</span>}
      <span className="smena-ajratgich" aria-hidden="true" />
      {s.men_ishtirokchi ? (
        <button type="button" className="smena-naqd" onClick={onHisobot} title={t('Sizdagi naqd (siz javob beradigan). Bosing — smena hisoboti')}>
          <small>{t('Naqd')}</small><b className={s.mening_hisobim < 0 ? 'qizil' : undefined}>{som(s.mening_hisobim)}</b>
        </button>
      ) : (
        <button type="button" className="smena-naqd" onClick={onHisobot} title={t("Kassadagi naqd (tizim bo'yicha). Bosing — smena hisoboti")}>
          <small>{t('Naqd')}</small><b>{som(s.hisobot.hisobdagi_qoldiq)}</b>
        </button>
      )}
      {!ixcham && (
        <span className="smena-usullar" title={t('Shu smenada kirgan pul')}>
          <span><small>{t('Terminal')}</small><b>{som(s.usullar?.karta || 0)}</b></span>
          <span><small>{t("O'tkazma")}</small><b>{som(s.usullar?.otkazma || 0)}</b></span>
          {['click', 'payme'].filter((u) => s.usullar?.[u] > 0).map((u) => <span key={u}><small>{USUL_NOMI[u]}</small><b>{som(s.usullar[u])}</b></span>)}
        </span>
      )}
      {!amalsiz && (
        <div className="smena-amallar">
          {/* rahbar odatda kuzatuvchi — qo'shilish unga ikkinchi darajali */}
          {!s.men_ishtirokchi && <button className={rahbar ? 'ikkinchi kichik' : 'kichik'} onClick={onQoshil}>{t("Smenaga qo'shilish")}</button>}
          {s.men_ishtirokchi && !yolgiz && (<>
            <small className="smena-izoh">{t('Smenani oxirgi qolgan xodim yopadi')}</small>
            <button className="ikkinchi kichik" onClick={onChiq}>{t('Pulni topshirib chiqish')}</button>
          </>)}
          {yolgiz && <button className="ikkinchi kichik" onClick={onYop}>{t('Smenani yopish')}</button>}
        </div>
      )}
    </div>
  )
}

// Kun yakuni: smenani yopishdan oldingi tekshiruvlar bir joyda — har birining yonida o'sha ishni ochadigan tugma.
// Yangi qoida yo'q: backend yopishda tekshiradigan narsalar oldindan ko'rinadi (yopishda tiqilib qolmaslik uchun).
function KunYakuni({ s, onBolim, onChiq, onYop }) {
  if (!s.men_ishtirokchi) return null
  const qolganlar = (s.xodimlar || []).map((x) => x.ism)
  const qatorlar = [
    s.kutayotgan?.length > 0 && { nom: t('Sizga topshirilgan pulni qabul qiling'), izoh: t("Yuqoridagi «Sizga topshirilgan pul»da sanab tasdiqlang — shundan keyin yopiladi") },
    s.zalog_tekshirilmagan > 0
      ? { nom: tn(s.zalog_tekshirilmagan, '{n} ta garov tekshirilmagan'), izoh: t('Seyfdagi hujjat va tillo garovlarni joyida deb belgilang'), tugma: [t('Garovlarni tekshirish'), () => onBolim('zalog')] }
      : { tayyor: true, nom: t('Garovlar tekshirilgan') },
    qolganlar.length > 0
      ? { nom: t('Smenada yana: {ismlar}', { ismlar: qolganlar.join(', ') }), izoh: t("Smenani oxirgi qolgan xodim yopadi. Siz ketayotgan bo'lsangiz — pulni topshirib chiqing"), tugma: [t('Pulni topshirib chiqish'), onChiq] }
      : { tayyor: true, nom: t('Smenada faqat siz qoldingiz') },
    s.terminal_tizimda > 0 && { nom: t('Terminal hisoboti — tizimda {s}', { s: som(s.terminal_tizimda) }), izoh: t("Terminaldan kun yakuni chekini chiqaring: undagi summa smenani yopishda kiritiladi") },
  ].filter(Boolean)
  return (
    <section className="blok kassa-panel kun-yakuni" aria-labelledby="kun-yakuni-nom">
      <div className="kassa-panel-bosh"><h3 id="kun-yakuni-nom"><NavIkona nom="bajarildi" className="tugma-ikon" />{t('Kun yakuni')}</h3>
        <span className="malumot">{t('smenani yopishdan oldin')}</span></div>
      {qatorlar.map((q) => (
        <div key={q.nom} className={`tasdiq-qator${q.tayyor ? ' tayyor' : ''}`}>
          <div className="kun-yakuni-band">
            <NavIkona nom={q.tayyor ? 'bajarildi' : 'doira'} className="tugma-ikon" />
            <div className="tasdiq-matn"><b>{q.nom}</b>{q.izoh && <small>{q.izoh}</small>}</div>
          </div>
          {q.tugma && <div className="tasdiq-tugmalar"><button className="ikkinchi kichik" onClick={q.tugma[1]}>{q.tugma[0]}</button></div>}
        </div>
      ))}
      {yolgizmi(s) && (
        <div className="kun-yakuni-oxir">
          <span className="malumot">{belgili(t('Sizda *{s}* — pulni sanab, smenani yoping', { s: som(s.mening_hisobim) }))}</span>
          <button onClick={onYop}>{t('Smenani yopish')}</button>
        </div>
      )}
    </section>
  )
}

// Rahbarga: o'tkazma bilan olingan pul hisobiga tushdimi — bank SMS i bilan solishtirib belgilanadi.
// Telegramdagi «Keldi / Kelmadi» tugmalari bilan bir xil.
// «Kelmadi» qaytarib bo'lmaydi: to'lov hisobdan chiqadi va mijozdan qayta olinadi — avval Tasdiq (C-03)
function Otkazmalar({ royxat, onTasdiq }) {
  const [kelmadi, setKelmadi] = useState(null)
  const [chekId, setChekId] = useState(null)
  if (!royxat?.length) return null
  return (
    <section className="blok jadval-panel">
      {chekId && <ChekKorish id={chekId} onYop={() => setChekId(null)} />}
      {kelmadi && (
        <Tasdiq sarlavha={t("O'tkazma kelmadimi?")} tugma={t('Ha, kelmadi')}
          matn={(kelmadi.zakaz ? t("Zakaz #{n} bo'yicha {s} hisobdan chiqadi — mijozdan qayta olinadi (zakazda qarz bo'lib turadi), {xodim}ga xabar boradi. Buni qaytarib bo'lmaydi.", { n: kelmadi.zakaz, s: som(kelmadi.summa), xodim: kelmadi.xodim })
            : t("Bu {s} hisobdan chiqadi — mijozdan qayta olinadi (to'lov hisobga olinmaydi), {xodim}ga xabar boradi. Buni qaytarib bo'lmaydi.", { s: som(kelmadi.summa), xodim: kelmadi.xodim }))}
          onYop={() => setKelmadi(null)} onTasdiq={() => { const tp = kelmadi; setKelmadi(null); onTasdiq(tp, false) }} />
      )}
      <div className="jadval-asboblar"><h3 className="panel-nom">{t("O'tkazmalar — hisobingizga keldimi?")}</h3>
        <span className="malumot">{t('Bank SMS i bilan solishtiring')}</span></div>
      {royxat.map((tp) => (
        <div key={tp.id} className="tasdiq-qator">
          <div className="tasdiq-matn">
            <b>{serverNomi(tp.usul_nomi)} · {som(tp.summa)}{tp.zakaz && ` · ${t('zakaz #{n}', { n: tp.zakaz })}`}</b>
            <small>{serverNomi(tp.tur_nomi)}{tp.mijoz && ` · ${tp.mijoz}`} · {t('qabul qildi: {xodim}', { xodim: tp.xodim })} · {mahalliyVaqt(tp.vaqt)}</small>
          </div>
          <div className="tasdiq-tugmalar">
            {tp.chek && <button className="ikkinchi kichik" onClick={() => setChekId(tp.id)}>{t('Chek')}</button>}
            <button className="ikkinchi kichik" onClick={() => setKelmadi(tp)}>{t('Kelmadi')}</button>
            <button className="kichik" onClick={() => onTasdiq(tp, true)}>{t('Keldi')}</button>
          </div>
        </div>
      ))}
    </section>
  )
}

// Bugungi sana qurilma vaqtida («2026-11-07») — olib ketish sanasi bilan solishtirish uchun
const bugunIso = () => new Date().toLocaleDateString('sv-SE')

// Server vaqti UTC da keladi — qurilmaning mahalliy vaqtida «01.11.2026 01:15»
const mahalliyVaqt = (v) => { const d = new Date(v); return `${sanaMatni(d.toLocaleDateString('sv-SE'))} ${d.toTimeString().slice(0, 5)}` }

// Menga topshirilgan, hali qabul qilinmagan pul: sanab «Qabul qildim» yoki boshqa summani kiritish.
// Telegramdagi tugmalar bilan bir xil — qaysi biri birinchi bosilsa, o'sha hisoblanadi.
function Kutayotgan({ royxat, onQabul }) {
  const [boshqa, setBoshqa] = useState({})
  if (!royxat?.length) return null
  return (
    <section className="blok jadval-panel">
      <div className="jadval-asboblar"><h3 className="panel-nom">{t('Sizga topshirilgan pul')}</h3>
        <span className="malumot">{t('Sanab tasdiqlang: shundan keyin bu pulga siz javob berasiz')}</span></div>
      {royxat.map((tp) => (
        <div key={tp.id} className="tasdiq-qator">
          <div className="tasdiq-matn">
            <b>{tp.kimdan} · {som(tp.summa)}{tp.rahbarga && ` · ${t('inkassatsiya')}`}</b>
            <small>{mahalliyVaqt(tp.vaqt)}{tp.izoh && ` · ${tp.izoh}`}</small>
          </div>
          <div className="tasdiq-tugmalar">
            {boshqa[tp.id] !== undefined ? (
              <>
                <SummaInput aria-label={t('Sanalgan summa')} value={boshqa[tp.id]} onChange={(e) => setBoshqa({ ...boshqa, [tp.id]: e.target.value })} />
                <button className="kichik" disabled={boshqa[tp.id] === ''} onClick={() => onQabul(tp, Number(boshqa[tp.id]))}>{t('Shu summani qabul qilish')}</button>
              </>
            ) : (
              <>
                <button className="ikkinchi kichik" onClick={() => setBoshqa({ ...boshqa, [tp.id]: '' })}>{t('Boshqa summa')}</button>
                <button className="kichik" onClick={() => onQabul(tp)}>{t('{s} qabul qildim', { s: som(tp.summa) })}</button>
              </>
            )}
          </div>
        </div>
      ))}
    </section>
  )
}

// Smenadan chiqish: qo'ldagi naqd sanaladi va smenada qolayotgan xodimga yoki rahbarga beriladi; u tasdiqlaydi.
function PulTopshirish({ s, xato, onYuborish }) {
  const qolganlar = s.xodimlar || []  // smenadagi boshqa xodimlar (o'zim kirmayman)
  // rahbar o'zi ketayotgan bo'lsa — «O'zim olaman» (inkassatsiya va yopishdagi kabi: tasdiq kerak emas)
  const variantlar = [...(s.ozim ? [{ ...s.ozim, ozi: true }] : []),
    ...qolganlar.map((x) => ({ ...x, izoh: t('smenada qoladi') })), ...s.rahbarlar.filter((r) => !qolganlar.some((x) => x.id === r.id)).map((r) => ({ ...r, izoh: t('rahbar') }))]
  const [kimga, setKimga] = useState('')
  const ozi = Boolean(s.ozim) && kimga === String(s.ozim.id)
  const [summa, setSumma] = useState('')
  const farq = summa === '' ? null : Number(summa) - s.mening_hisobim
  const [band, ishla] = useBand()
  return (
    <div className="stack">
      <p className="malumot">{belgili(t("Tizim bo'yicha sizda: *{s}*.", { s: som(s.mening_hisobim) }))} {ozi
        ? t("Pulni sanang — o'zingiz olib ketasiz, tasdiq kerak emas.")
        : t('Pulni sanang va kimga berayotganingizni tanlang — u Telegramda (yoki ilovada) tasdiqlaydi.')} {t("Farq bo'lsa faqat sizga yoziladi.")}</p>
      <label>{t('Kimga')}
        <select value={kimga} onChange={(e) => setKimga(e.target.value)}>
          <option value="">{t('— tanlang —')}</option>
          {variantlar.map((x) => <option key={x.ozi ? 'ozim' : x.id} value={x.id}>{x.ozi ? t("O'zim olaman") : `${x.ism} (${x.izoh})`}</option>)}
        </select>
      </label>
      <Summa qiymat={summa} />
      <Farq farq={farq} />
      <Klaviatura qiymat={summa} onOzgar={setSumma} />
      <OynaXato matn={xato} />
      <button className="pos-tugma" disabled={band || summa === '' || !kimga} onClick={() => ishla(() => onYuborish(Number(summa), Number(kimga)))}>{ozi ? t('Olib chiqish') : t('Topshirib chiqish')}</button>
    </div>
  )
}

// Farq — pul sanashdagi eng muhim raqam: yirik, kamomad qizil, ortiqcha sariq, farqsiz yashil
function Farq({ farq }) {
  if (farq === null) return null
  return (
    <p className={`pos-farq ${farq < 0 ? 'kam' : farq > 0 ? 'ortiq' : 'teng'}`} aria-live="polite">
      {farq === 0 ? t("Farq yo'q") : belgili(t('Farq: *{s}*', { s: som(farq) }))}
    </p>
  )
}

// Raqamli klaviatura: barmoq bilan summa kiritish (kompyuter klaviaturasi ham ishlaydi — maydon fokusda bo'lmasa)
function Klaviatura({ qiymat, onOzgar }) {
  const joy = useRef(null)
  const bos = (k) => {
    if (k === '⌫') return onOzgar(qiymat.slice(0, -1))
    if (k === 'C') return onOzgar('')
    const yangi = (qiymat + k).replace(/^0+(?=\d)/, '')
    if (yangi.length <= 10) onOzgar(yangi)
  }
  useEffect(() => {
    const h = (e) => {
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName)) return
      // oyna ochiq bo'lsa — faqat oyna ichidagi klaviatura tinglaydi (orqadagi ekran summasi o'zgarmasin)
      const oyna = document.querySelector('.oyna')
      if (oyna && !oyna.contains(joy.current)) return
      if (/^\d$/.test(e.key)) bos(e.key)
      else if (e.key === 'Backspace') bos('⌫')
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  })
  return (
    <div className="klaviatura" role="group" aria-label={t('Raqamli klaviatura')} ref={joy}>
      {['1', '2', '3', '4', '5', '6', '7', '8', '9', '000', '0', '⌫'].map((k) => (
        <button key={k} type="button" className="ikkinchi" aria-label={k === '⌫' ? t("O'chirish") : k} onClick={() => bos(k)}>{k}</button>
      ))}
    </div>
  )
}

const Summa = ({ qiymat, izoh }) => (
  <div className="pos-summa" aria-live="polite">
    <b>{guruhla(qiymat)}</b><span>{t("so'm")}</span>
    {izoh && <small>{izoh}</small>}
  </div>
)

// Smenani ochish (C-11): seyfdagi naqd sanaladi; oldingi smena qoldirgan summadan farq jonli ko'rinadi,
// farq bo'lsa sababi yoziladi (smenada saqlanadi, hisobotlarda va rahbar xabarida chiqadi)
function SmenaOchish({ seyfda, avto, xato, onYuborish }) {
  const [summa, setSumma] = useState('')
  const [izoh, setIzoh] = useState('')
  const farq = summa === '' || seyfda == null ? null : Number(summa) - seyfda
  const [band, ishla] = useBand()
  return (
    <div className="stack">
      <span className="malumot">{avto && seyfda != null
        ? belgili(t("Oldingi smena yopilmay qolgan va o'zi yopilgan, pul sanalmagan. Hisob bo'yicha seyfda *{s}* bo'lishi kerak. Seyfdagi naqd pulni sanab kiriting — farq bo'lsa, rahbar biladi.", { s: som(seyfda) }))
        : seyfda != null
        ? belgili(t('Oldingi smena yopilganda seyfda *{s}* qolgan. Seyfdagi naqd pulni sanab kiriting.', { s: som(seyfda) }))
        : t("Boshlang'ich qoldiq — seyfdagi naqd pul")}</span>
      <Summa qiymat={summa} />
      <Farq farq={farq} />
      <Klaviatura qiymat={summa} onOzgar={setSumma} />
      {!!farq && <label>{t('Izoh (farq sababi — majburiy)')}<input value={izoh} maxLength={300} onChange={(e) => setIzoh(e.target.value)} /></label>}
      <OynaXato matn={xato} />
      <button className="pos-tugma" disabled={band || summa === '' || (!!farq && !izoh.trim())}
        onClick={() => ishla(() => onYuborish(Number(summa), farq ? izoh.trim() : ''))}>{t('Smenani ochish')}</button>
    </div>
  )
}

// Kanvas (KassaYopishShisha): chapda tizimdagi summa, sanalgan naqd, farq, «Pul qayerda qoladi?», izoh;
// o'ngda raqamli klaviatura va «Smenani yopish» / «Qaytish». Yopilgan smena o'zgartirilmaydi.
function SmenaYopish({ hisobda, tekshirilmagan, rahbarlar, ozim, pulGarov, terminalda, xato, onYuborish, onQaytish }) {
  const [summa, setSumma] = useState('')
  const [izoh, setIzoh] = useState('')
  const [surov, setSurov] = useState(false)
  const [rahbar, setRahbar] = useState('')  // bo'sh — pul seyfda qoladi
  const [terminal, setTerminal] = useState('')  // terminal hisobotidagi (kun yakuni chekidagi) summa (terminal orqali to'lov bo'lsa majburiy)
  const farq = summa === '' ? null : Number(summa) - hisobda
  const tFarq = terminal === '' ? null : Number(terminal) - terminalda
  const izohKerak = (farq !== null && farq !== 0) || (tFarq !== null && tFarq !== 0)
  // rahbar o'zi yopsa — «O'zim olaman»: pul seyfda qolmaydi, tasdiq kerak emas (ertasi kuni «seyf farqi» chiqmaydi)
  const joylar = [['', t('Seyfda — ertangi smenaga')], ...(ozim ? [[String(ozim.id), t("O'zim olaman")]] : []),
    ...rahbarlar.map((r) => [String(r.id), t('Rahbarga: {ism}', { ism: r.ism })])]
  const ozi = Boolean(ozim) && rahbar === String(ozim.id)
  return (
    <div className="smena-yopish">
      <div className="smena-yopish-chap">
        <div className="sy-tizim"><span>{t("Tizim bo'yicha kassada")}</span><b>{som(hisobda)}</b></div>
        <div className="sy-maydon">
          <span className="sy-yorliq">{t('Sanalgan naqd')}</span>
          <div className="sy-summa" aria-live="polite"><b>{summa === '' ? '0' : guruhla(summa)}</b><span>{t("so'm")}</span></div>
        </div>
        {farq !== null && (
          <p className={`sy-farq ${farq < 0 ? 'kam' : farq > 0 ? 'ortiq' : 'teng'}`} aria-live="polite">
            <span>{t('Farq')}</span><b>{farq === 0 ? t("Farq yo'q") : som(farq)}</b>
          </p>
        )}
        {tekshirilmagan > 0 && <p className="ogohlantirish">{tn(tekshirilmagan, "{n} ta garov tekshirilmagan — yopishdan oldin «Garovlar» bo'limida belgilang.")}</p>}
        <div className="sy-maydon">
          <span className="sy-yorliq" id="sy-joy">{t('Pul qayerda qoladi?')}</span>
          <div className="sy-joylar" role="radiogroup" aria-labelledby="sy-joy">
            {joylar.map(([v, nom]) => (
              <label key={v || 'seyf'} className={`sy-joy${rahbar === v ? ' on' : ''}`}>
                <input type="radio" className="ustki-input" name="sy-joy" checked={rahbar === v} onChange={() => setRahbar(v)} />{nom}
              </label>
            ))}
          </div>
          <small className="soz-mute">{ozi ? t('Pul sizda — seyfda qolmaydi, tasdiq kerak emas.') : rahbar ? t('Rahbar Telegramda (yoki ilovada) qabul qilganini tasdiqlaydi.') : t('Ertaga smenani ochgan xodim sanab qabul qiladi.')}</small>
          {/* pul garov — mijozning puli: hammasi olib ketilsa, libos qaytgan kuni qaytarishga kassada naqd bo'lmaydi */}
          {rahbar && pulGarov?.jami > 0 && <GarovEslatma g={pulGarov} />}
        </div>
        {terminalda > 0 && (
          <label className="sy-maydon">
            <span className="sy-yorliq">{t('Terminal hisoboti — kun yakuni chekidagi summa (tizimda {s})', { s: som(terminalda) })}
              <Info nom={t('Terminal hisoboti')}>{t("Kun oxirida terminaldan chiqariladigan yakuniy chekdagi jami summa. Tizimga yozilgan karta to'lovlari bilan solishtiriladi: farq bo'lsa — terminaldan o'tgan, lekin tizimga yozilmagan (yoki aksincha) to'lov bor.")}</Info></span>
            <SummaInput aria-label={t('Terminal hisoboti')} value={terminal} onChange={(e) => setTerminal(e.target.value)} />
            {tFarq !== null && <small className={tFarq ? 'qizil' : 'soz-mute'}>{tFarq ? t('Terminal farqi: {s}', { s: som(tFarq) }) : t("Terminal bo'yicha farq yo'q")}</small>}
          </label>
        )}
        <label className="sy-maydon">
          <span className="sy-yorliq">{izohKerak ? t('Izoh (farq sababi — majburiy)') : t('Izoh (ixtiyoriy)')}</span>
          <textarea rows={2} value={izoh} maxLength={300} placeholder={t('Masalan: 50 000 — taksi, chek seyfda')} onChange={(e) => setIzoh(e.target.value)} />
        </label>
      </div>
      <div className="smena-yopish-ong">
        <Klaviatura qiymat={summa} onOzgar={setSumma} />
        <OynaXato matn={xato} />
        <div className="sy-tugmalar">
          <button className="pos-tugma" disabled={summa === '' || (terminalda > 0 && terminal === '') || (izohKerak && !izoh.trim())} onClick={() => setSurov(true)}>
            <NavIkona nom="chiqish" className="tugma-ikon" />{t('Smenani yopish')}
          </button>
          {onQaytish && <button type="button" className="ikkinchi sy-qaytish" onClick={onQaytish}>{t('Qaytish')}</button>}
        </div>
      </div>
      <p className="sy-izoh">{t("Yopilgan smenani o'zgartirib bo'lmaydi: avval hisobni tekshiring, farq bo'lsa sababini yozing.")}</p>
      {surov && (
        <Tasdiq sarlavha={t('Smenani yopasizmi?')} tugma={t('Smenani yopish')}
          matn={`${t("Smena yopiladi, keyin to'lov qabul qilib bo'lmaydi. Sanalgan naqd: {s}", { s: som(Number(summa)) })}${ozi ? t(" — o'zingiz olasiz, seyfda qolmaydi")
            : rahbar ? t(' — {ism}ga topshiriladi, u Telegramda tasdiqlaydi', { ism: rahbarlar.find((r) => String(r.id) === rahbar)?.ism }) : t(' — seyfda qoladi')}.`}
          onYop={() => setSurov(false)} onTasdiq={() => { setSurov(false); onYuborish(Number(summa), izoh.trim(), rahbar ? Number(rahbar) : undefined, terminal === '' ? undefined : Number(terminal)) }} />
      )}
    </div>
  )
}

// To'lov qabul qilish — POS ekrani: chapda to'lov kutayotgan zakazlar, o'ngda chek (summa, klaviatura, usul)
function TolovPOS({ boshZakaz, onTolandi, onSmenaOchish, onZakaz }) {
  const [royxat, setRoyxat] = useState(null)
  const [q, setQ] = useState('')
  const [tanlangan, setTanlangan] = useState(boshZakaz || null)
  const [summa, setSumma] = useState('')
  const [usul, setUsul] = useState('naqd')
  const [otkazmaCheki, setOtkazmaCheki] = useState(null)  // o'tkazmada majburiy
  const [xato, setXato] = useState('')
  const [xatoKod, setXatoKod] = useState('')  // serverdan: smena_qoshilish | smena_yoq — xato yonida mos tugma
  const [qoshildi, setQoshildi] = useState(false)
  const [band, setBand] = useState(false)
  const [tolandi, setTolandi] = useState(null) // { zakaz, summa, usul, berish }
  const [chek, setChek] = useState(null)
  const [soz, setSoz] = useState(null)
  const [hozir] = useState(() => Date.now())  // avanssiz bron «N soatda bo'shaydi» hisobi uchun (render ichida Date.now emas)
  useEffect(() => { sozlamalar().then(setSoz).catch(() => {}) }, [])
  const chekRef = useRef(null)

  // Bitta so'rov, kesimsiz: vaqtinchalik va bron, qoldig'i bor (yoki 0 so'mlik vaqtinchalik — kassir uni «to'lovsiz»
  // tasdiqlaydi), olib ketish sanasi bo'yicha — filtr va tartib serverda
  const oxirgi = useOxirgi()
  const yukla = useCallback(() => oxirgi(tolovKutayotganlar(q), setRoyxat)
    .catch((e) => setXato(xatoMatni(e))), [oxirgi, q])
  useEffect(() => { const taymer = setTimeout(yukla, q ? 300 : 0); return () => clearTimeout(taymer) }, [yukla, q])

  // Kanvas: keng ekranda ro'yxatdagi birinchi zakaz (ko'rinish tartibida) o'zi tanlangan — chek darhol to'la turadi.
  // Telefon va planshetda tanlanmaydi: u yerda chek ro'yxat ostida va tanlov ro'yxatni yig'ib qo'yadi.
  const [keng, setKeng] = useState(() => window.matchMedia('(min-width: 1024px)').matches)
  useEffect(() => {
    const m = window.matchMedia('(min-width: 1024px)')
    const h = (e) => setKeng(e.matches)
    m.addEventListener('change', h)
    return () => m.removeEventListener('change', h)
  }, [])
  const birinchi = royxat && POS_GURUHLAR.flatMap(([g]) => royxat.filter((x) => posGuruhi(x, bugunIso()) === g))[0]
  const joriyId = tanlangan ?? (keng && !tolandi ? birinchi?.id : null)
  const z = royxat?.find((x) => x.id === joriyId)
  const qoldiq = z ? z.jami - z.tolangan : 0
  const avans = z?.holat === 'vaqtinchalik'
  // Maket: zakaz tanlanganda summa qoldiq bilan to'ldirilgan turadi (`avto`); klaviaturadagi birinchi raqam uni almashtiradi
  const [avto, setAvto] = useState(true)
  const kiritilgan = avto ? (qoldiq > 0 ? String(qoldiq) : '') : summa
  // Summa yozilishi bilan zakaz qotiriladi: o'zi tanlangan birinchi zakaz qidiruvda almashsa, yozilgan summa (va o'tkazma cheki)
  // boshqa mijozning zakaziga o'tib qolardi (2026-12-13)
  const yoz = (v) => { setTanlangan(joriyId); setAvto(false); setSumma(v) }
  const tanla = (id) => { setTanlangan(id); setSumma(''); setAvto(true); setXato(''); setXatoKod(''); setQoshildi(false); setTolandi(null); setOtkazmaCheki(null) }
  // Bir ustunli ekranda (telefon, planshet) chek ro'yxat ostida: zakaz tanlansa yoki to'lov o'tsa ro'yxat yig'iladi
  // (faqat tanlangan qator qoladi) va chek ko'rinadigan joyga suriladi
  const yigilgan = Boolean(z || tolandi)
  useEffect(() => {
    if (!yigilgan || !window.matchMedia('(max-width: 1023px)').matches) return
    const harakat = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
    chekRef.current?.scrollIntoView({ block: 'start', behavior: harakat })
  }, [yigilgan, z?.id])
  const qabul = async () => {
    setXato(''); setXatoKod(''); setQoshildi(false); setBand(true)
    try {
      const javob = await tolovQabul({ zakaz: z.id, tur: avans ? 'avans' : 'qoldiq', summa: Number(kiritilgan), usul,
        chek: usul === 'otkazma' ? otkazmaCheki : undefined })
      // To'liq to'landi va olib ketish kuni keldi — zakaz endi bron, keyingi qadam libosni berish
      // QA-16: faqat hali berilmagan zakaz (to'lovdan keyin «Bron»: vaqtinchalik avans bilan bronga o'tadi);
      // berilgan/qaytarilgan zakazning qoldig'i («kelmadi» o'tkazma) to'langanda berish yo'q
      // rahbar tasdig'ini kutayotgan o'tkazma bo'lsa libos berilmaydi — «Libosni berish →» xatoga olib borardi
      setTolandi({ zakaz: z, summa: Number(kiritilgan), usul,
        berish: ['vaqtinchalik', 'bron'].includes(z.holat) && qoldiq - Number(kiritilgan) === 0 && String(z.olib_ketish) <= bugunIso()
          && !javob?.tasdiq_kutilmoqda })
      setTanlangan(null); setSumma(''); setAvto(true); setOtkazmaCheki(null)
      // (747) to'lov yozildi: ro'yxatni yangilash xatosi «xato» chiqarmasin — kassir eski qoldiq ustidan qayta to'lov olardi
      await Promise.all([yukla(), onTolandi?.()]).catch(() => {})
    } catch (e) { setXato(xatoMatni(e)); setXatoKod(e.response?.data?.kod || '') } finally { setBand(false) }
  }

  if (chek) return <Hujjat zakazId={chek} tur="kvitansiya" onYop={() => setChek(null)} />

  return (
    <div className="pos-ish">
      <section className={`blok jadval-panel pos-royxat${yigilgan ? ' yigilgan' : ''}`}>
        {/* Maket (KassaShisha): sarlavha belgi bilan, ostida butun enli qidiruv; ustunlar — Zakaz, Mijoz, Libos, Qoldiq */}
        <div className="jadval-asboblar pos-asboblar">
          <h3 className="panel-nom"><NavIkona nom="katalog" className="tugma-ikon" />{t("To'lov kutayotgan zakazlar")}{royxat?.length > 0 && <span className="tab-son">{royxat.length}</span>}</h3>
          {/* faqat bir ustunli ekranda: yig'ilgan ro'yxatni qayta ochadi */}
          {z && <button type="button" className="ikkinchi kichik pos-boshqa" onClick={() => tanla(null)}>{t('Boshqa zakaz')}</button>}
          <label className="qidiruv-maydon pos-qidiruv">
            <NavIkona nom="qidiruv" className="tugma-ikon" />
            <input type="search" className="jadval-qidiruv" placeholder={t("Zakaz raqami, mijoz ismi yoki telefon bo'yicha qidirish…")} aria-label={t('Zakaz qidirish')} value={q} onChange={(e) => setQ(e.target.value)} />
          </label>
        </div>
        {royxat === null && <p className="malumot jadval-bosh">{t('Yuklanmoqda…')}</p>}
        {royxat && royxat.length === 0 && <p className="malumot jadval-bosh">{q ? t("«{q}» bo'yicha zakaz topilmadi.", { q }) : t("To'lov kutayotgan zakaz yo'q.")}</p>}
        {royxat?.length > 0 && (
          <Tasma className="pos-zakazlar" pastki={40}>
            <div className="pos-jadval-bosh" aria-hidden="true"><span>{t('Zakaz')}</span><span>{t('Mijoz')}</span><span>{t('Libos')}</span><span>{t('Qoldiq')}</span></div>
            {POS_GURUHLAR.map(([g, nom]) => {
              const qatorlar = royxat.filter((x) => posGuruhi(x, bugunIso()) === g)
              if (!qatorlar.length) return null
              return (
                <div key={g} className="pos-guruh" role="group" aria-label={nom}>
                  <p className="pos-guruh-nom">{nom}<span className="tab-son">{qatorlar.length}</span></p>
                  {qatorlar.map((x) => {
                    const iz = posIzoh(x, g, bugunIso(), hozir)
                    return (
                      <button key={x.id} type="button" className={`pos-zakaz${x.id === joriyId ? ' tanlandi' : ''}${g === 'qarz' ? ' qarz' : ''}`} aria-pressed={x.id === joriyId} onClick={() => tanla(x.id)}
                        title={x.sotuvchi ? t('Sotuvchi: {ism}', { ism: x.sotuvchi }) : undefined}>
                        <span className="pos-zakaz-raqam">#{x.raqam}</span>
                        <span className="pos-zakaz-mijoz"><b>{x.mijoz}</b><small>{telefonYashir(x.telefon)}</small></span>
                        <span className="pos-zakaz-libos">
                          <span className="zakaz-eskiz">{x.rasm ? <img src={x.rasm} alt="" loading="lazy" /> : <StandartRasm />}</span>
                          <span><b>{x.liboslar.join(', ') || '—'}</b>
                            <small className={iz.tur || undefined}>{iz.matn ?? <><IjaraSana dan={x.olib_ketish} gacha={x.qaytarish} />{iz.bugun && ` · ${t('bugun')}`}</>}</small></span>
                        </span>
                        <span className={`pos-zakaz-summa${g === 'qarz' ? ' qarz' : ''}`}><small>{x.holat === 'vaqtinchalik' ? t('Avans kerak') : g === 'qarz' ? t('Qarz') : t('Qoldiq')}</small><b>{som(x.jami - x.tolangan)}</b></span>
                      </button>
                    )
                  })}
                </div>
              )
            })}
          </Tasma>
        )}
      </section>

      {/* Chek — zakaz varaqasi uslubida: mijoz ismi qo'lyozmada, hisob va summa serif raqamlarda; to'langach muhr bosiladi */}
      {/* tanlanmaguncha bo'sh: bir ustunli ekranda yashirin (ro'yxat ostida ma'nosiz) */}
      <section className={`blok pos-chek varaq${!z && !tolandi ? ' bosh' : ''}`} aria-label={t("To'lov")} ref={chekRef}>
        {tolandi && !z && (
          <div className="pos-tayyor">
            <Muhr raqam={tolandi.zakaz.raqam} />
            <h3>{t("To'lov qabul qilindi")}</h3>
            <p>#{tolandi.zakaz.raqam} {tolandi.zakaz.mijoz} · <b>{som(tolandi.summa)}</b> · {USUL_NOMI[tolandi.usul]}</p>
            {/* C-03: o'tkazma rahbar «keldi» demaguncha hisobga olingan, lekin tasdiqlanmagan */}
            {tolandi.usul === 'otkazma' && soz?.otkazma_tasdigi !== false && (
              <p className="ogohlantirish">{t("{s} o'tkazma rahbar tasdig'ini kutmoqda.", { s: som(tolandi.summa) })}</p>
            )}
            {onZakaz && tolandi.berish && (
              <button className="pos-tugma" onClick={() => onZakaz(tolandi.zakaz.id, 'berish')}>{t('Libosni berish →')}</button>
            )}
            <div className="qator">
              <button className="ikkinchi" onClick={() => setChek(tolandi.zakaz.id)}>{t('Kvitansiya')}</button>
              <button className={onZakaz && tolandi.berish ? 'ikkinchi' : ''} onClick={() => setTolandi(null)}>{t("Keyingi to'lov")}</button>
            </div>
          </div>
        )}
        {!z && !tolandi && (
          <div className="pos-bosh-matn">
            <Bezak />
            <p className="varaq-izoh">{t("Ro'yxatdan zakazni tanlang — to'lov shu yerda qabul qilinadi.")}</p>
          </div>
        )}
        {z && (
          <>
            {/* Maket: «#13 · Ism» serif sarlavha, ostida artikul, keyin libos · o'lcham · holat */}
            <div className="pos-chek-bosh">
              <span className="pos-chek-rasm" aria-hidden="true">{z.rasm ? <img src={z.rasm} alt="" /> : <StandartRasm />}</span>
              <div className="pos-chek-matn">
                <p className="varaq-kimga">#{z.raqam} · {z.mijoz}</p>
                {z.artikul && <small>{z.artikul}</small>}
                <span>{[z.liboslar.join(', '), z.olcham && t("{o} o'lcham", { o: z.olcham }), POS_HOLAT[z.holat] || z.holat].filter(Boolean).join(' · ')}</span>
              </div>
            </div>
            <table className="pos-hisob"><tbody>
              <tr><td>{t('Ijara summasi:')}</td><td>{som(z.jami)}</td></tr>
              <tr><td>{t("To'langan:")}</td><td>{som(z.tolangan)}</td></tr>
              <tr><td><b>{avans ? t('Avans (qoldiq):') : t('Qoldiq:')}</b></td><td><b>{som(qoldiq)}</b></td></tr>
            </tbody></table>
            {z.jami === 0 ? (
              <button className="pos-tugma" disabled={band} onClick={async () => {
                setXato(''); setBand(true)
                try { await tolovQabul({ zakaz: z.id, tur: 'avans', summa: 0, usul: 'naqd' }); setTanlangan(null); await Promise.all([yukla(), onTolandi?.()]).catch(() => {}) } catch (e) { setXato(xatoMatni(e)) } finally { setBand(false) }
              }}>{t("Bronni tasdiqlash (to'liq chegirma — to'lov yo'q)")}</button>
            ) : null}
            {z.jami === 0 && xato && <p className="xato">{xato}</p>}
            {z.jami !== 0 && (<>
            {/* summa va «To'liq» bir qatorda (maket) */}
            <div className="pos-summa-qator">
              <Summa qiymat={kiritilgan} izoh={Number(kiritilgan) > qoldiq ? t('Qoldiqdan oshib ketdi ({s})', { s: som(qoldiq) }) : null} />
              <div className="pos-tez">
                <button type="button" className="ikkinchi kichik" onClick={() => yoz(String(qoldiq))}>{t("To'liq")} {guruhla(String(qoldiq))}</button>
                {avans && [50, 30].map((f) => (
                  <button key={f} type="button" className="ikkinchi kichik" onClick={() => yoz(String(Math.round((qoldiq * f) / 100 / 1000) * 1000))}>{f}%</button>
                ))}
              </div>
            </div>
            {/* oldindan to'ldirilgan summa ustiga yozilmaydi: birinchi raqam yangi summani boshlaydi */}
            <Klaviatura qiymat={avto ? '' : summa} onOzgar={yoz} />
            <p className="pos-yorliq" id="tolov-usuli-nom">{t("To'lov usuli")}</p>
            <div className="pos-usullar" role="radiogroup" aria-labelledby="tolov-usuli-nom">
              {USULLAR.map(([k, nom]) => (
                <button key={k} type="button" role="radio" aria-checked={usul === k} className={usul === k ? 'tanlandi' : ''} onClick={() => setUsul(k)}>
                  <svg className="tugma-ikon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={USUL_IKON[k]} /></svg>{nom}
                </button>
              ))}
            </div>
            {usul === 'otkazma' && <ChekMaydoni chek={otkazmaCheki} onChek={(c) => { setTanlangan(joriyId); setOtkazmaCheki(c) }} />}
            {xato && (
              <p className="xato">
                {xato}{' '}
                <SmenaTugma kod={xatoKod} onKassa={onSmenaOchish}
                  onTayyor={() => { setXato(''); setXatoKod(''); setQoshildi(true); onTolandi?.() }} />
              </p>
            )}
            {qoshildi && <p className="malumot">{t("Smenaga qo'shildingiz — «Qabul qilish» ni qayta bosing.")}</p>}
            <button className="pos-tugma" disabled={band || !(Number(kiritilgan) > 0) || Number(kiritilgan) > qoldiq || (usul === 'otkazma' && !otkazmaCheki)} onClick={qabul}>
              {!band && Number(kiritilgan) > 0 && <svg className="tugma-ikon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5" /></svg>}
              {band ? t('Qabul qilinmoqda…') : Number(kiritilgan) > 0 ? t('{s} qabul qilish', { s: som(Number(kiritilgan)) }) : t('Qabul qilish')}
            </button>
            <p className="pos-chek-izoh"><NavIkona nom="hujjat" className="tugma-ikon" />{t('Qabul qilingach kvitansiya yaratiladi')}</p>
            </>)}
          </>
        )}
      </section>
    </div>
  )
}

// Smena hisoboti tepasida — maket uslubidagi 4 ko'rsatkich (bosilmaydi): batafsili ostidagi «Naqd pul hisobi»da.
// Kassada summa yaxlitlanmaydi («2 mln» 1 990 000 ni yashirardi) — so'mgacha aniq
function SmenaKorsatkichlari({ s }) {
  const h = s.hisobot
  const chiqim = h.xarajatlar + h.vozvrat_va_inkassatsiya
  // izoh ikki qatorga o'tsa summa o'rtasidan bo'linmasin («4 050 / 000 so'm») — summa ichida bo'linmaydigan bo'shliq
  const butun = (n) => som(n).replace(/ /g, ' ')
  return (
    <section className="dash-kpi kpi-filtrlar smena-kpi" aria-label={t("Smena ko'rsatkichlari")}>
      <KpiFiltr nom={t('Kassada naqd')} son={som(h.hisobdagi_qoldiq)} ikon="kassa" rang="tilla" izoh={t('kun boshida {s}', { s: butun(h.kun_boshidagi_qoldiq) })} />
      <KpiFiltr nom={t('Kirgan naqd')} son={som(h.tushum)} ikon="tushum" rang="yashil" izoh={t('avans + qoldiq + jarima')} />
      <KpiFiltr nom={t('Terminal')} son={som(s.terminal_tizimda || 0)} ikon="terminal" rang="kok" izoh={t('chek bilan solishtiring')} />
      <KpiFiltr nom={t('Chiqim')} son={som(chiqim)} ikon="hamyon" rang="pushti"
        izoh={chiqim ? t('xarajat {x} · topshirildi {y}', { x: butun(h.xarajatlar), y: butun(h.vozvrat_va_inkassatsiya) }) : t("bugun chiqim yo'q")} />
    </section>
  )
}

// Kanvas «Naqd pul hisobi»: har qator + yoki − belgisi bilan, kirim yashil, chiqim qizil; pastda «Hisobdagi qoldiq»
function Hisobot({ h, ochilgan }) {
  const qatorlar = [
    [t('Kun boshidagi qoldiq'), h.kun_boshidagi_qoldiq, ''],
    [t('+ Kirgan pul (avans, qoldiq, jarima)'), h.tushum, '+'], [t('+ Olingan pul garovlar'), h.olingan_zaloglar, '+'],
    ...(h.kassaga_qoshilgan ? [[t("+ Kassaga qo'shilgan pul"), h.kassaga_qoshilgan, '+']] : []),
    [t('− Qaytarilgan garovlar'), h.qaytarilgan_zaloglar, '−'], [t('− Xarajatlar'), h.xarajatlar, '−'],
    [t('− Pulni qaytarish va topshirish'), h.vozvrat_va_inkassatsiya, '−'],
    // kun o'rtasida pulini topshirgan xodimda kam (yoki ortiq) chiqqani — u pul kassada yo'q
    ...(h.topshirish_farqi ? [[h.topshirish_farqi < 0 ? t('− Topshirishda kam chiqqani') : t('+ Topshirishda ortiq chiqqani'),
      Math.abs(h.topshirish_farqi), h.topshirish_farqi < 0 ? '−' : '+']] : []),
  ]
  return (
    <section className="blok kassa-panel kassa-daftar" aria-label={t('Naqd pul hisobi')}>
      <div className="kassa-panel-bosh"><h3><NavIkona nom="hujjat" className="tugma-ikon" />{t('Naqd pul hisobi')}</h3>
        {ochilgan && <span className="malumot">{t('smena {v} dan', { v: kunliSoat(ochilgan) })}</span>}</div>
      {qatorlar.map(([n, v, b]) => (
        <div key={n} className="kassa-satr"><span>{n}</span>
          <span className={v && b === '+' ? 'kassa-kirim' : v && b === '−' ? 'kassa-chiqim' : undefined}>{v && b ? `${b}${guruhla(v)}` : guruhla(v)}</span></div>
      ))}
      <div className="kassa-final"><span>{t('Hisobdagi qoldiq')}</span><b>{som(h.hisobdagi_qoldiq)}</b></div>
      {Object.keys(h.sotuvchilar).length > 0 && (
        <p className="kassa-kirimlar">{t('Kirimlar:')} {Object.entries(h.sotuvchilar).map(([k, v]) => <span key={k}>{k} <b>{som(v)}</b></span>)}</p>
      )}
      <p className="malumot">{t("Terminal va o'tkazma kassadagi naqdga kirmaydi — ular bank orqali keladi.")}</p>
    </section>
  )
}

// Kanvas «Pul harakatlari»: smenadagi har bir to'lov — vaqt, tavsif (kim, holat), usul, summa (+ kirim / − chiqim)
// Smena bir necha kun ochiq qolishi mumkin: soat ostida kuni (egasi, 2026-12-08: «sana yetishmayapti» — kechagi 17:08 bugungi
// 10:05 dan keyin turgani tushunarsiz edi)
const kunYozuvi = (v) => {
  if (!v) return ''
  const kun = new Date(v).toLocaleDateString('sv-SE')
  return kun === kunIso(0) ? t('Bugun') : kun === kunIso(-1) ? t('Kecha') : sanaMatni(kun)
}
// smena qancha vaqtdan beri ochiq: «45 daq», «9 soat 10 daq», «31 kun 9 soat»
const davomiylik = (v) => {
  const daq = Math.max(0, Math.floor((Date.now() - new Date(v).getTime()) / 60000))
  const kun = Math.floor(daq / 1440), soat = Math.floor((daq % 1440) / 60), qolgan = daq % 60
  if (kun) return soat ? t('{k} kun {s} soat', { k: kun, s: soat }) : t('{k} kun', { k: kun })
  if (soat) return qolgan ? t('{s} soat {d} daq', { s: soat, d: qolgan }) : t('{s} soat', { s: soat })
  return t('{d} daq', { d: qolgan })
}
// bugungi bo'lsa faqat soat, aks holda «Kecha 17:08» / «05.12.2026 17:08»
const kunliSoat = (v) => (kunYozuvi(v) === t('Bugun') ? soatMatni(v) : `${kunYozuvi(v)} ${soatMatni(v)}`)
function PulHarakatlari({ royxat }) {
  return (
    <section className="blok kassa-panel kassa-harakat" aria-label={t('Pul harakatlari')}>
      <div className="kassa-panel-bosh"><h3><NavIkona nom="almashtir" className="tugma-ikon" />{t('Pul harakatlari')}</h3><span className="malumot">{tn(royxat.length, '{n} ta')}</span></div>
      {royxat.length === 0 ? <p className="malumot">{t("Bu smenada hali pul harakati yo'q.")}</p> : (
        <Sahifali royxat={royxat} hajm={8}>{(qism) => (
          <div className="hisobot-ora">
            <table className="kassa-jadval harakat-jadval">
              <thead><tr><th>{t('Vaqt')}</th><th>{t('Tavsif')}</th><th>{t('Turi')}</th><th className="ong">{t('Summa')}</th></tr></thead>
              <tbody>
                {qism.map((x) => (
                  <tr key={x.id}>
                    <td><span className="kassa-ikki-qator"><b>{soatMatni(x.vaqt)}</b><small>{kunYozuvi(x.vaqt)}</small></span></td>
                    <td><span className="kassa-ikki-qator"><span>{harakatTavsifi(x.tavsif)}</span><small>{x.xodim}{x.holat ? ` · ${serverNomi(x.holat)}` : ''}</small></span></td>
                    <td><span className="kassa-tur">{serverNomi(x.usul_nomi)}</span></td>
                    <td className={`ong ${x.usul === 'naqd' ? (x.summa < 0 ? 'kassa-chiqim' : 'kassa-kirim') : ''}`}><b>{x.summa > 0 ? '+' : '−'}{guruhla(Math.abs(x.summa))}</b></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}</Sahifali>
      )}
    </section>
  )
}

// Xarajat moddalari belgilari (kanvas): tozalash — tomchi, ta'mir — kalit, kommunal — chaqmoq, reklama — karnay,
// transport — yuk mashinasi, boshqa — uch nuqta; salonning o'z moddasi — yorliq
const MODDA_IKON = {
  tozalash: 'M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z',
  tamir: 'M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9Z',
  kommunal: 'M13 2 4 14h7l-1 8 9-12h-7l1-8Z',
  reklama: 'M3 11v2a1 1 0 0 0 1 1h2l5 4V6l-5 4H4a1 1 0 0 0-1 1ZM15 9a3 3 0 0 1 0 6M18 6a7 7 0 0 1 0 12',
  transport: 'M3 6h11v9H3zM14 9h4l3 3v3h-7M7 19a1.5 1.5 0 1 0 0-3a1.5 1.5 0 0 0 0 3M17 19a1.5 1.5 0 1 0 0-3a1.5 1.5 0 0 0 0 3',
  boshqa: 'M6 12h.01M12 12h.01M18 12h.01',
}
const ModdaBelgi = ({ kod }) => (
  <svg className="modda-belgi" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={MODDA_IKON[kod] || 'M3 12V4h8l10 10-8 8ZM7.5 7.5h.01'} />
  </svg>
)
const soatMatni = (v) => (v ? new Date(v).toTimeString().slice(0, 5) : '')
const bosHarf = (ism) => String(ism || '?').trim().split(/\s+/).slice(0, 2).map((x) => x[0]).join('').toUpperCase()
// Kanvas «hisob» bloki: chapda nom, o'ngda summa; oxirgisi tilla
function HisobSatrlari({ qatorlar }) {
  return (
    <div className="kassa-hisob">
      {qatorlar.map(([nom, v, urg], i) => (
        <div key={nom} className="kassa-satr"><span>{nom}</span>{urg || i === qatorlar.length - 1 ? <b className="kassa-tilla">{som(v)}</b> : <span>{som(v)}</span>}</div>
      ))}
    </div>
  )
}

// Xarajat (egasining maketi, 2026-12-08): «Xarajat kiritish» — 1) modda plitkalari (asosiy oltitasi, qolgani «Barchasi»da),
// 2) summa va klaviatura, 3) izoh; keng ekranda (≥1024) 1 va 3 chapda, 2 o'ngda; yonida «Bugungi xarajatlar» (kecha bilan
// taqqoslash, 7 kunlik chiziq) va «So'nggi xarajatlar». Sotuvchi xarajati doim kassadan; rahbar «Kartadan to'landi»ni ham
// tanlay oladi (kassadagi naqdga tegmaydi). Kassadan chiqadigan summa kassadagi naqddan oshsa — yozib bo'lmaydi.
const TANGA = 'M12 7c4.4 0 8-1.3 8-3s-3.6-3-8-3-8 1.3-8 3 3.6 3 8 3ZM4 4v4c0 1.7 3.6 3 8 3s8-1.3 8-3V4M4 8v4c0 1.7 3.6 3 8 3s8-1.3 8-3V8M4 12v4c0 1.7 3.6 3 8 3s8-1.3 8-3v-4'
const QALAM = 'M4 20h4L19 9a2.8 2.8 0 0 0-4-4L4 16v4ZM13.5 6.5l4 4'
const OCHIR = 'M21 5H9l-6 7 6 7h12a1 1 0 0 0 1-1V6a1 1 0 0 0-1-1ZM17 9l-6 6M11 9l6 6'
const BELGI = 'M5 12.5l4.5 4.5L19 7.5'
const PASTGA = 'm6 9 6 6 6-6'
const Chiz = ({ d, className = 'tugma-ikon' }) => (
  <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>
)
const kunIso = (siljish) => { const d = new Date(); d.setDate(d.getDate() + siljish); return d.toLocaleDateString('sv-SE') }
// doimiy xarajat qoralamasi (rahbar hali tasdiqlamagan oylik ijara va h.k.) — haqiqiy chiqim emas; rad etilgani ham
const haqiqiy = (x) => x.holat !== 'rad' && !(x.doimiy && x.holat === 'kutilmoqda')

function XarajatPOS({ s, rahbar, onYuborish, onBarchasi }) {
  // modda oldindan tanlanmaydi: «Transport» tanlangan holda ochilardi va xodim tanlamay yozsa noto'g'ri moddaga tushardi
  const [modda, setModda] = useState('')
  const [moddalar, setModdalar] = useState([])
  const [hammasi, setHammasi] = useState(false)
  useEffect(() => {
    // sotuvchiga ijara, oylik va bank kabi rahbar moddalari ko'rinmaydi; salonning o'z moddalari hammaga
    xarajatModdalari().then((m) => setModdalar(m.filter((x) => rahbar || !x.standart || KASSA_MODDALARI.includes(x.kod)))).catch(() => {})
  }, [rahbar])
  const asosiy = KASSA_MODDALARI.map((k) => moddalar.find((m) => m.kod === k)).filter(Boolean)
  const qolgan = moddalar.filter((m) => !KASSA_MODDALARI.includes(m.kod))
  const korinadi = hammasi || qolgan.some((m) => m.kod === modda) ? [...asosiy, ...qolgan] : asosiy
  const [royxat, setRoyxat] = useState(null)
  const yukla = useCallback(() => xarajatlar().then(setRoyxat).catch(() => setRoyxat([])), [])
  useEffect(() => { yukla() }, [yukla])
  const [summa, setSumma] = useState('')
  const [izoh, setIzoh] = useState('')
  const [kassadan, setKassadan] = useState(true)
  const naqd = s.mening_hisobim ?? s.hisobot.hisobdagi_qoldiq
  const n = Number(summa) || 0
  const kop = kassadan && n > naqd
  // 5 so'm kabi summa — deyarli doim nollar tushib qolgani (jonli salonda «ximchistka 5 so'm» yozilgan; kassadan chiqqan
  // xarajatni keyin bekor qilib bo'lmaydi). So'mda 1 000 dan kam xarajat amalda bo'lmaydi.
  const kichik = n > 0 && n < 1000
  const yetishmaydi = [!modda && t('modda'), !(n > 0) && t('summa')].filter(Boolean)
  const [band, ishla] = useBand()
  const saqla = () => ishla(() => onYuborish({ modda, summa: n, izoh, kassadan, usul: kassadan ? 'naqd' : 'karta' }))
    .then((ok) => { if (ok) { setSumma(''); setIzoh(''); setModda(''); yukla() } })
  return (
    <div className="xr-tor">
      <section className="blok kassa-panel xr-kirit" aria-label={t('Xarajat kiritish')}>
        <div className="kassa-panel-bosh">
          <h3><NavIkona nom="hamyon" className="tugma-ikon" />{t('Xarajat kiritish')}</h3>
          {rahbar ? (
            <label className="xr-manba">
              <select aria-label={t('Pul qayerdan')} value={kassadan ? 'kassa' : 'karta'} onChange={(e) => setKassadan(e.target.value === 'kassa')}>
                <option value="kassa">{t('Kassadan chiqadi')}</option>
                <option value="karta">{t("Kartadan to'landi")}</option>
              </select>
              <Chiz d={PASTGA} />
            </label>
          ) : <span className="xr-manba">{t('Kassadan chiqadi')}</span>}
        </div>
        <div className="xr-ich">
          <div className="xr-blok xr-modda-blok">
            <div className="xr-qadam">
              <span className="xr-raqam" aria-hidden="true">1</span><h4 id="xr-modda-nom">{t('Moddani tanlang')}</h4>
              {qolgan.length > 0 && (
                <button type="button" className="xr-barchasi" aria-expanded={korinadi.length > asosiy.length} onClick={() => setHammasi((h) => !h)}>
                  {korinadi.length > asosiy.length ? t('Kamroq') : t('Barchasi')}<NavIkona nom={korinadi.length > asosiy.length ? 'chap' : 'ong'} className="tugma-ikon" />
                </button>
              )}
            </div>
            <div className="kassa-moddalar xr-moddalar" role="radiogroup" aria-labelledby="xr-modda-nom">
              {korinadi.map((m) => (
                <button key={m.kod} type="button" role="radio" aria-checked={modda === m.kod} className={modda === m.kod ? 'tanlandi' : ''} onClick={() => setModda(m.kod)}>
                  <ModdaBelgi kod={m.kod} /><span>{serverNomi(m.nomi)}</span>
                  {modda === m.kod && <span className="xr-belgi" aria-hidden="true"><Chiz d={BELGI} /></span>}
                </button>
              ))}
            </div>
          </div>
          <div className="xr-blok xr-summa-blok">
            <div className="xr-qadam"><span className="xr-raqam" aria-hidden="true">2</span><h4>{t('Summani kiriting')}</h4></div>
            <div className={`xr-summa${n > 0 ? ' bor' : ''}`}>
              <Chiz d={TANGA} className="xr-tanga" />
              <output aria-live="polite"><b>{guruhla(summa || 0)}</b> {t("so'm")}</output>
              <button type="button" className="xr-ochir" aria-label={t("O'chirish")} disabled={!summa} onClick={() => setSumma(summa.slice(0, -1))}><Chiz d={OCHIR} /></button>
            </div>
            <Klaviatura qiymat={summa} onOzgar={setSumma} />
          </div>
          <div className="xr-blok xr-izoh-blok">
            <label className="xr-qadam" htmlFor="xr-izoh"><span className="xr-raqam" aria-hidden="true">3</span><h4>{t('Izoh')} <small>({t('ixtiyoriy')})</small></h4></label>
            <div className="xr-izoh">
              <Chiz d={QALAM} />
              <textarea id="xr-izoh" rows={2} value={izoh} maxLength={300} placeholder={t('Nima uchun? Masalan: Bella ustaxonaga olib borildi')} onChange={(e) => setIzoh(e.target.value)} />
              <small aria-hidden="true">{izoh.length} / 300</small>
            </div>
          </div>
        </div>
        {kop && <p className="xato">{t("Kassadagi naqddan ko'p bo'lishi mumkin emas.")} {t('Kassada: {s}', { s: som(naqd) })}</p>}
        {kichik && <p className="xato">{t("Summa juda kichik — kamida 1 000 so'm. Nol tushib qolmadimi?")}</p>}
        <button className="pos-tugma xr-saqla" disabled={band || yetishmaydi.length > 0 || kop || kichik} onClick={saqla}>
          <Chiz d={BELGI} />{t('Xarajatni saqlash')}
        </button>
        {!kop && yetishmaydi.length > 0 && <p className="malumot r2-sabab xr-sabab">{t('Tanlang: {nima}', { nima: yetishmaydi.join(', ') })}</p>}
        {!rahbar && <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{t("Xodim yozgan xarajat rahbar tasdiqlaguncha «kutilmoqda» bo'lib turadi.")}</span></p>}
      </section>
      <div className="xr-yon">
        <BugungiXarajat royxat={royxat} rahbar={rahbar} />
        <SonggiXarajatlar royxat={royxat} onBarchasi={onBarchasi} />
      </div>
    </div>
  )
}

// Bugungi xarajatlar: jami, kechagi bilan farq (xarajat oshsa — qizil), oxirgi 7 kun chizig'i
function BugungiXarajat({ royxat, rahbar }) {
  const kunlar = [-6, -5, -4, -3, -2, -1, 0].map(kunIso)
  const jami = Object.fromEntries(kunlar.map((k) => [k, 0]))
  for (const x of royxat || []) if (haqiqiy(x) && x.sana in jami) jami[x.sana] += x.summa
  const qiymat = kunlar.map((k) => jami[k])
  const [kecha, bugun] = qiymat.slice(-2)
  const farq = kecha > 0 ? Math.round(((bugun - kecha) / kecha) * 100) : null
  const eng = Math.max(...qiymat, 1)
  const nuqta = qiymat.map((v, i) => [(i / 6) * 200, 58 - (v / eng) * 50])
  const chiziq = nuqta.map(([x, y], i) => `${i ? 'L' : 'M'}${x.toFixed(1)} ${y.toFixed(1)}`).join(' ')
  return (
    <section className="blok kassa-panel xr-bugun" aria-label={t('Bugungi xarajatlar')}>
      <div className="kassa-panel-bosh"><h3><NavIkona nom="tarix" className="tugma-ikon" />{t('Bugungi xarajatlar')}</h3>
        {!rahbar && <span className="malumot">{t('siz yozganlar')}</span>}</div>
      <p className="xr-jami"><b>{guruhla(bugun)}</b> {t("so'm")}</p>
      <div className="xr-taqqos">
        {farq !== null && farq !== 0 && (
          <span className={`xr-farq ${farq > 0 ? 'oshdi' : 'kamaydi'}`}>{farq > 0 ? '↑' : '↓'} {farq > 0 ? '+' : '−'}{Math.abs(farq)}%</span>
        )}
        <span>{t('Kecha: {s}', { s: som(kecha) })}</span>
      </div>
      <div className="xr-chiziq">
        <svg viewBox="0 0 200 60" preserveAspectRatio="none" role="img"
          aria-label={t('Oxirgi 7 kun: {q}', { q: kunlar.map((k, i) => `${k.slice(8)}.${k.slice(5, 7)} — ${som(qiymat[i])}`).join('; ') })}>
          <defs><linearGradient id="xr-chiziq-fon" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="var(--tilla)" stopOpacity=".38" /><stop offset="1" stopColor="var(--tilla)" stopOpacity="0" /></linearGradient></defs>
          <path d={`${chiziq} L200 60 L0 60 Z`} fill="url(#xr-chiziq-fon)" />
          <path d={chiziq} fill="none" stroke="var(--tilla)" strokeWidth="2" vectorEffect="non-scaling-stroke" strokeLinejoin="round" strokeLinecap="round" />
        </svg>
        <span className="xr-nuqta" style={{ top: `${(nuqta[6][1] / 60) * 100}%` }} aria-hidden="true" />
      </div>
    </section>
  )
}

const vaqtYozuvi = (x) => {
  const soat = soatMatni(x.yaratilgan)
  const kun = x.sana === kunIso(0) ? t('Bugun') : x.sana === kunIso(-1) ? t('Kecha') : sanaMatni(x.sana)
  return soat && x.sana >= kunIso(-1) ? `${kun}, ${soat}` : kun
}

function SonggiXarajatlar({ royxat, onBarchasi }) {
  const oxirgi = (royxat || []).filter((x) => !(x.doimiy && x.holat === 'kutilmoqda')).slice(0, 3)
  return (
    <section className="blok kassa-panel xr-songgi" aria-label={t("So'nggi xarajatlar")}>
      <div className="kassa-panel-bosh"><h3><NavIkona nom="tarix" className="tugma-ikon" />{t("So'nggi xarajatlar")}</h3>
        {onBarchasi && <button type="button" className="xr-barchasi" onClick={onBarchasi}>{t('Barchasi')}<NavIkona nom="ong" className="tugma-ikon" /></button>}</div>
      {royxat === null ? <p className="malumot">{t('Yuklanmoqda…')}</p> : oxirgi.length === 0 ? <p className="malumot">{t('Hali xarajat yozilmagan.')}</p> : (
        <ul className="xr-qatorlar">
          {oxirgi.map((x) => (
            <li key={x.id} className={x.holat === 'rad' ? 'rad' : ''}>
              <span className="xr-katak"><ModdaBelgi kod={x.modda} /></span>
              <span className="xr-nom"><b>{serverNomi(x.modda_nomi)}</b><small>{x.izoh || x.kiritgan || '—'}</small></span>
              <span className="xr-pul"><b>−{som(x.summa)}</b><small>{x.holat === 'kutilmoqda' ? t('kutilmoqda') : x.holat === 'rad' ? t('rad etildi') : vaqtYozuvi(x)}</small></span>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

// FT-12.6: rahbarga topshirilgan naqd pul — alohida chiqim, tushum va xarajatga kirmaydi. Rahbar Telegramda tasdiqlaydi.
// Smenadagi hamkasbga ham berish mumkin: pul kassada qoladi, faqat uning hisobiga o'tadi (u sanab qabul qiladi).
// Rahbar kassada o'zi ishlasa — birinchi va tanlangan band «O'zim olaman» (`s.ozim`): pul kassadan darhol chiqadi, tasdiq
// kerak emas; avval bunday band yo'q edi va olgan puli smena yopilganda kamomad bo'lib chiqardi (egasi, 2026-12-05).
// Kanvas: qabul qiluvchilar avatar va roli bilan ro'yxatda; o'ngda «Hammasi» tugmasi va «Sizda / Topshiriladi / Keyin sizda»;
// ostida oxirgi topshirishning qadamlari (so'rov → sanaldi → tasdiqlandi).
// Kassadagi naqdning bir qismi — mijozlarning pul garovi: libos qaytganda naqd qaytariladi. Pul kassadan olib ketilayotganda
// eslatiladi (egasi, 2026-12-05: hamma naqd olib ketilgach garov qaytarilganda «hisob minusga tushdi» degan xabar kelgan)
const GarovEslatma = ({ g }) => (
  <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{belgili(tn(g.soni, 'Kassada mijozlarning *{s}* pul garovi bor ({n} ta zakaz) — libos qaytganda naqd qaytariladi. Shuncha pulni kassada qoldiring yoki qaytarish kuni olib keling.', { s: som(g.jami) }))}</span></p>
)

function InkassatsiyaPOS({ s, rahbarlar, hamkasblar, smenada, onYuborish }) {
  const rahbarIdlar = new Set(rahbarlar.map((r) => r.id))
  const tanlov = [...(s.ozim ? [{ ...s.ozim, rahbar: true, ozi: true, kalit: `o:${s.ozim.id}` }] : []),
    ...rahbarlar.map((r) => ({ ...r, rahbar: true, kalit: `r:${r.id}` })),
    ...hamkasblar.filter((x) => !rahbarIdlar.has(x.id)).map((x) => ({ ...x, rahbar: false, kalit: `x:${x.id}` }))]
  // (304) «Kassaga pul qo'shaman» (288) olib tashlandi — egasi, 2026-12-10: «bu funksiya kerak emas». Backend va eski
  // yozuvlar (smena hisobotidagi «+ Kassaga qo'shilgan pul») qoladi — o'tgan smenalar hisobi buzilmasin
  // rahbarning o'zi — «O'zim olaman»; bitta rahbar bo'lsa — odatdagidek o'sha tanlangan (inkassatsiya)
  const [kalit, setKalit] = useState(s.ozim ? `o:${s.ozim.id}` : rahbarlar.length === 1 ? `r:${rahbarlar[0].id}` : tanlov.length === 1 ? tanlov[0].kalit : '')
  const [summa, setSumma] = useState('')
  const [izoh, setIzoh] = useState('')
  const kimga = tanlov.find((x) => x.kalit === kalit)
  const sizda = s.mening_hisobim ?? s.hisobot.hisobdagi_qoldiq
  const n = Number(summa) || 0
  const kop = n > sizda
  const [band, ishla] = useBand()
  const oxirgi = s.topshiriqlarim?.[0]
  return (
    <>
      <div className="kassa-ikki">
        {/* chap ustun: kimga va (bo'lsa) oxirgi topshirish holati — planshetda bitta ekranga sig'adi; telefonda tartib o'zgarmaydi */}
        <div className="kassa-chap">
        <section className="blok kassa-panel" aria-label={t('Kimga topshirasiz?')}>
          <div className="kassa-panel-bosh"><h3><NavIkona nom="mijozlar" className="tugma-ikon" />{t('Kimga topshirasiz?')}</h3></div>
          <div className="kassa-oluvchilar" role="radiogroup" aria-label={t('Kimga')}>
            {tanlov.map((x) => (
              <button key={x.kalit} type="button" role="radio" aria-checked={kalit === x.kalit} className={`oluvchi${kalit === x.kalit ? ' tanlandi' : ''}`}
                onClick={() => setKalit(x.kalit)}>
                <span className="oluvchi-radio" aria-hidden="true" />
                <span className="oluvchi-avatar" aria-hidden="true">{bosHarf(x.ism)}</span>
                <span className="oluvchi-matn"><b>{x.ozi ? t("O'zim olaman") : x.ism}</b>
                  <small>{x.ozi ? t('Rahbar · tasdiq kerak emas') : x.rahbar ? t('Rahbar · Telegram orqali tasdiqlaydi') : smenada.includes(x.id) ? t('Smenada · pul kassada qoladi') : t("Hamkasb · berilganda smenaga qo'shiladi")}</small></span>
              </button>
            ))}
          </div>
          {kimga && (
            <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{kimga.ozi
              ? t("Pul kassadan chiqadi va darhol hisobingizdan ayiriladi — siz rahbarsiz, tasdiq kerak emas. Smena yopilganda kamomad bo'lib chiqmaydi.")
              : kimga.rahbar
              ? t('Pul kassadan chiqadi — rahbar sanab, Telegramda tasdiqlaydi; shundan keyin smenangizdan ayiriladi.')
              : smenada.includes(kimga.id) ? t("Pul kassada qoladi: sizning hisobingizdan {ism}ning hisobiga o'tadi. {ism} sanab, «Qabul qildim»ni bosadi.", { ism: kimga.ism })
              : t("Pul kassada qoladi: sizning hisobingizdan {ism}ning hisobiga o'tadi ({ism} smenaga qo'shiladi). {ism} sanab, «Qabul qildim»ni bosadi.", { ism: kimga.ism })}</span></p>
          )}
          <label className="kassa-yorliq">{t('Izoh')}
            <textarea className="kassa-maydon kichik" value={izoh} maxLength={300} placeholder={t('Masalan: kunduzgi naqdni rahbarga topshirish')} onChange={(e) => setIzoh(e.target.value)} />
          </label>
        </section>
          {oxirgi && (
            <section className="blok kassa-panel kassa-oxirgi" aria-label={t('Oxirgi topshirish')}>
              <div className="kassa-panel-bosh"><h3><NavIkona nom="bajarildi" className="tugma-ikon" />{t('Oxirgi topshirish')}</h3>
                <span className="malumot">{som(oxirgi.summa)} · {oxirgi.ozi ? t("o'zingiz oldingiz") : t('{ism}ga', { ism: oxirgi.kimga })}</span></div>
              {oxirgi.ozi ? (
                <ol className="kassa-qadamlar">
                  <li className="bajarildi"><span className="qadam-doira" aria-hidden="true"><NavIkona nom="bajarildi" /></span>
                    <span><b>{t('Kassadan olindi')}</b><small>{soatMatni(oxirgi.vaqt)} · {t('smenangizdan ayirildi')}</small></span></li>
                </ol>
              ) : (
              <ol className="kassa-qadamlar">
                <li className="bajarildi"><span className="qadam-doira" aria-hidden="true"><NavIkona nom="xabar" /></span>
                  <span><b>{t("So'rov")}</b><small>{t('{ism} yubordi', { ism: oxirgi.kimdan })} · {soatMatni(oxirgi.vaqt)}</small></span></li>
                <li className={oxirgi.holat === 'qabul' ? 'bajarildi' : ''}><span className="qadam-doira" aria-hidden="true"><NavIkona nom="kassa" /></span>
                  <span><b>{t('Sanaldi')}</b><small>{oxirgi.holat === 'qabul' ? `${oxirgi.kimga}: ${som(oxirgi.qabul_summa)}` : t('{ism} sanamoqda', { ism: oxirgi.kimga })}</small></span></li>
                <li className={oxirgi.holat === 'qabul' ? 'bajarildi' : ''}><span className="qadam-doira" aria-hidden="true"><NavIkona nom="bajarildi" /></span>
                  <span><b>{t('Tasdiqlandi')}</b><small>{oxirgi.holat === 'qabul' ? t('smenangizdan ayirildi') : t('kutilmoqda')}</small></span></li>
              </ol>
              )}
            </section>
          )}
        </div>
        <section className="blok kassa-panel kassa-summa-panel" aria-label={t('Topshiriladigan summa')}>
          <div className="kassa-panel-bosh"><h3><NavIkona nom="almashtir" className="tugma-ikon" />{t('Topshiriladigan summa')}</h3>
            {sizda > 0 && <button type="button" className="ikkinchi kichik" onClick={() => setSumma(String(sizda))}>{t('Hammasi')} · {guruhla(sizda)}</button>}</div>
          <Summa qiymat={summa} />
          <Klaviatura qiymat={summa} onOzgar={setSumma} />
          <HisobSatrlari qatorlar={[[t('Sizda'), sizda], [kimga?.ozi ? t('Olinadi') : t('Topshiriladi'), n], [t('Keyin sizda'), sizda - n]]} />
          {kop && <p className="xato">{t("Sizdagi naqddan ko'p topshirib bo'lmaydi.")}</p>}
          {!kop && n > 0 && kimga?.rahbar && s.pul_garov?.jami > 0 && sizda - n < s.pul_garov.jami && <GarovEslatma g={s.pul_garov} />}
          <button className="pos-tugma" disabled={band || !kimga || !(n > 0) || kop}
            onClick={() => ishla(() => onYuborish(n, izoh, kimga)).then((ok) => ok && (setSumma(''), setIzoh('')))}>
            {/* C-27: hamkasbga berish inkassatsiya emas — pul kassada qoladi */}
            {!kimga ? t('Topshirish') : kimga.ozi ? t('Kassadan olish') : kimga.rahbar ? t("{ism}ga topshirish so'rovini yuborish", { ism: kimga.ism }) : t('{ism}ga berish', { ism: kimga.ism })}
          </button>
        </section>
      </div>
    </>
  )
}

// FT-12.5: kun oxirida salonda saqlanayotgan hujjat va tillo garovlar «joyida» deb belgilanadi.
// Kanvas: tepada 3 ko'rsatkich (pul, hujjat, buyum), chapda jadval (belgilash katakchasi, zakaz, garov, qaytarish sharti,
// tekshiruv), o'ngda tanlangan garov tafsiloti va «joyida emas» (izoh bilan).
const ZALOG_TEKSHIRUV = { true: [t('joyida ✓'), 'yashil'], false: [t('joyida emas'), 'qizil'], null: [t('tekshirilmagan'), 'ogoh'] }
function ZalogTekshiruvi({ onOzgardi, onZakaz }) {
  const [royxat, setRoyxat] = useState(null)
  const [pul, setPul] = useState(null)
  const [tanlangan, setTanlangan] = useState(null)
  const [izoh, setIzoh] = useState('')
  const [xato, setXato] = useState('')
  useEffect(() => { kassaZaloglar().then((r) => { setRoyxat(r.zaloglar); setPul(r.pul || null) }).catch((e) => setXato(xatoMatni(e))) }, [])
  const belgila = async (z, joyida) => {
    setXato('')
    try {
      setRoyxat((await zalogBelgila({ zalog: z.id, joyida, izoh: joyida ? '' : izoh })).zaloglar)
      if (!joyida) setIzoh('')
      onOzgardi?.()
    } catch (e) { setXato(xatoMatni(e)) }
  }
  const hujjat = (royxat || []).filter((z) => z.turi === 'hujjat')
  const tillo = (royxat || []).filter((z) => z.turi === 'tillo')
  const tekshirildi = (royxat || []).filter((z) => z.joyida === true).length
  const z = (royxat || []).find((x) => x.id === tanlangan) || royxat?.[0]
  const tekshiruv = (x) => ZALOG_TEKSHIRUV[String(x.joyida ?? null)]
  return (
    <>
      <section className="dash-kpi kpi-filtrlar zalog-kpi" aria-label={t("Garov ko'rsatkichlari")}>
        <KpiFiltr nom={t('Pul garovlar')} son={som(pul?.jami || 0)} ikon="hamyon" rang="tilla" izoh={`${tn(pul?.soni || 0, '{n} ta')} · ${t('seyfda')}`} />
        <KpiFiltr nom={t('Hujjatlar')} son={hujjat.length} ikon="hujjat" rang="kok" izoh={t('pasport, guvohnoma')} />
        <KpiFiltr nom={t('Buyumlar')} son={tillo.length} ikon="uzuk" rang="pushti" izoh={t('tillo buyumlar')} />
      </section>
      <div className={`kassa-asosiy${z ? '' : ' bitta'}`}>
        <section className="blok kassa-panel" aria-label={t('Saqlanayotgan garovlar')}>
          <div className="kassa-panel-bosh"><h3><NavIkona nom="qalqon" className="tugma-ikon" />{t('Saqlanayotgan garovlar')}</h3>
            {royxat?.length > 0 && <span className={`holat ${tekshirildi === royxat.length ? 'bron' : 'vaqtinchalik'}`}>{t('joyida tekshirildi: {a} / {b}', { a: tekshirildi, b: royxat.length })}</span>}</div>
          {xato && <p className="xato">{xato}</p>}
          {royxat === null && !xato && <p className="malumot">{t('Yuklanmoqda…')}</p>}
          {royxat && royxat.length === 0 && <p className="malumot">{t("Salonda saqlanayotgan hujjat yoki tillo garov yo'q.")}</p>}
          {royxat?.length > 0 && (
            <Sahifali royxat={royxat} hajm={10}>{(qism) => (
              <div className="hisobot-ora">
                <table className="kassa-jadval zalog-jadval">
                  <thead><tr><th><span className="sr-only">{t('Joyida')}</span></th><th>{t('Zakaz · mijoz')}</th><th>{t('Garov')}</th><th>{t('Qaytarish sharti')}</th><th>{t('Tekshirildi')}</th></tr></thead>
                  <tbody>
                    {qism.map((x) => (
                      <tr key={x.id} className={z?.id === x.id ? 'tanlandi' : undefined}>
                        <td><input type="checkbox" className="zalog-belgi" checked={x.joyida === true} aria-label={`#${x.zakaz_raqami} ${x.mijoz} — ${t('joyida')}`}
                          onChange={() => (x.joyida === true ? setTanlangan(x.id) : belgila(x, true))} /></td>
                        <td><button type="button" className="zalog-tugma" onClick={() => setTanlangan(x.id)}><b>#{x.zakaz_raqami}</b><span>{x.mijoz}</span></button></td>
                        <td><span className="kassa-ikki-qator"><span>{serverNomi(x.turi_nomi) || x.turi}</span><small>{x.tavsif}</small></span></td>
                        <td className="zalog-shart">{shartMatni(x)}</td>
                        <td><span className={`zalog-tek ${tekshiruv(x)[1]}`}>{tekshiruv(x)[0]}</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}</Sahifali>
          )}
          <p className="izoh-q"><NavIkona nom="yordam" className="tugma-ikon" /><span>{t("Smena yopilishidan oldin har bir garovni seyfda ko'rib, «joyida» deb belgilang. Garov ijara tushumiga kirmaydi — u mijozning puli yoki buyumi.")}</span></p>
        </section>
        {z && (
          <section className="blok kassa-panel" aria-label={t('Garov tafsiloti')}>
            <div className="kassa-panel-bosh"><h3><NavIkona nom="qalqon" className="tugma-ikon" />{t('#{n} garov', { n: z.zakaz_raqami })}</h3>
              <span className={`zalog-tek ${tekshiruv(z)[1]}`}>{tekshiruv(z)[0]}</span></div>
            <div className="kassa-satr"><span>{t('Mijoz')}</span><span>{z.mijoz}</span></div>
            <div className="kassa-satr"><span>{t('Turi')}</span><span>{serverNomi(z.turi_nomi) || z.turi}</span></div>
            <div className="kassa-satr"><span>{t('Tavsif')}</span><span>{z.tavsif}</span></div>
            {z.olingan && <div className="kassa-satr"><span>{t('Olingan')}</span><span>{mahalliyVaqt(z.olingan)}</span></div>}
            <div className="kassa-satr"><span>{t('Saqlanadi')}</span><span>{z.yorliq ? `${t('Seyf')} · ${z.yorliq}` : t('Seyf (kassa)')}</span></div>
            <div className="kassa-ajratgich" role="separator" />
            <div className="kassa-satr"><span>{t('Qaytarish sharti')}</span><span>{shartMatni(z)}</span></div>
            <div className="zalog-amallar">
              <button type="button" className={z.joyida === true ? 'kichik' : 'ikkinchi kichik'} onClick={() => belgila(z, true)}>{t('Joyida')}</button>
              <input placeholder={t("Yo'q bo'lsa izoh")} aria-label={t("Yo'q bo'lsa izoh")} value={izoh} maxLength={300} onChange={(e) => setIzoh(e.target.value)} />
              <button type="button" className="ikkinchi kichik" disabled={!izoh.trim()} onClick={() => belgila(z, false)}>{t("Yo'q")}</button>
            </div>
            {onZakaz && <button type="button" className="ikkinchi kassa-toliq" onClick={() => onZakaz(z.zakaz_id)}>{t('Zakazni ochish')}</button>}
          </section>
        )}
      </div>
    </>
  )
}

// FT-12.11: yopilgan smenani faqat rahbar o'zgartiradi (qayta sanash natijasi); o'zgarish jurnalga yoziladi.
// Kanvas: chapda jadval (sana, xodim, vaqt, hisobda, sanaldi, farq, holat), o'ngda tanlangan smena tafsiloti (faqat ko'rish).
// «Faqat farqlilar» — kassa, terminal yoki seyf farqi bilan yopilgan smenalar (serverda); xodim bo'yicha — sahifada.
const farqBelgi = (f) => (f == null ? ['—', ''] : f === 0 ? [t("Farq yo'q"), 'yashil'] : f < 0 ? [som(f), 'qizil'] : [`+${som(f)}`, 'ogoh'])
// «7 noyabr» (shu yil), «30 dekabr 2025» (boshqa yil)
const kunOyMatni = (iso) => { const [y, m, d] = String(iso).split('-').map(Number); return `${d} ${oyKunli(m - 1)}${y !== new Date().getFullYear() ? ` ${y}` : ''}` }
// Tizim o'zi yopgan smena (335): pul sanalmagan, farqi keyingi ochishda chiqadi (`keyin`)
const sanalmagan = (s) => s.avtomatik && s.fakt_qoldiq == null
function YopilganSmenalar() {
  const [royxat, setRoyxat] = useState(null)
  const [farqli, setFarqli] = useState(false)
  const [xodim, setXodim] = useState('')
  const [tanlangan, setTanlangan] = useState(null)
  const [xabar, setXabar] = useState({ turi: '', matn: '' })
  const oxirgi = useOxirgi()
  const yukla = useCallback(() => oxirgi(smenalarRoyxat(farqli ? { farqli: 1 } : undefined), setRoyxat)
    .catch((e) => setXabar({ turi: 'xato', matn: xatoMatni(e) })), [oxirgi, farqli])
  useEffect(() => { yukla() }, [yukla])
  const xodimlar = [...new Set((royxat || []).map((s) => s.ochgan))]
  const korinadi = (royxat || []).filter((s) => !xodim || s.ochgan === xodim)
  const sm = korinadi.find((s) => s.id === tanlangan) || korinadi.find((s) => s.yopilgan) || korinadi[0]
  return (
    <>
      <div className="kassa-asosiy">
        <section className="blok kassa-panel" aria-label={t('Smenalar tarixi')}>
          <div className="kassa-panel-bosh"><h3><NavIkona nom="tarix" className="tugma-ikon" />{t('Smenalar')}</h3>
            <div className="kassa-filtr">
              <button type="button" className="bugun-chip" aria-pressed={farqli} onClick={() => { setXabar({ turi: '', matn: '' }); setFarqli(!farqli) }}>{t('Faqat farqlilar')}</button>
              {xodimlar.length > 1 && (
                <select className="kichik-tanlov" aria-label={t('Xodim')} value={xodim} onChange={(e) => setXodim(e.target.value)}>
                  <option value="">{t('Xodim: hammasi')}</option>
                  {xodimlar.map((x) => <option key={x} value={x}>{x}</option>)}
                </select>
              )}
            </div>
          </div>
          {xabar.matn && <p className={`amal-xabar${xabar.turi === 'xato' ? ' xato' : ''}`} role="status">{xabar.matn}</p>}
          {royxat && korinadi.length === 0 && <p className="malumot">{farqli ? t("Farq bilan yopilgan smena yo'q.") : t("Smena yo'q.")}</p>}
          {korinadi.length > 0 && (
            <Sahifali royxat={korinadi} hajm={10} kalit={`${farqli}|${xodim}`}>{(qism) => (
              <div className="hisobot-ora">
                <table className="kassa-jadval tarix-jadval">
                  <thead><tr><th>{t('Sana')}</th><th>{t('Xodim')}</th><th>{t('Vaqt')}</th><th className="ong">{t('Hisobda')}</th><th className="ong">{t('Sanaldi')}</th><th>{t('Farq')}</th><th>{t('Holat')}</th></tr></thead>
                  <tbody>
                    {qism.map((s) => {
                      const [fm, fc] = sanalmagan(s) ? (s.keyin ? farqBelgi(s.keyin.farq) : [t('Sanalmagan'), 'ogoh'])
                        : farqBelgi(s.yopilgan || s.jami_farq ? s.jami_farq : null)
                      return (
                        <tr key={s.id} className={`bosiladi${sm?.id === s.id ? ' tanlandi' : ''}`} onClick={() => setTanlangan(s.id)}>
                          <td><button type="button" className="tarix-sana" aria-pressed={sm?.id === s.id}>{kunOyMatni(s.sana)}</button></td>
                          <td>{s.ochgan}{s.filial ? <small className="malumot"> · {s.filial}</small> : ''}</td>
                          <td className="malumot">{soatMatni(s.ochilgan)} – {s.yopilgan ? soatMatni(s.yopilgan) : ''}</td>
                          <td className="ong">{s.hisobdagi_qoldiq == null ? '—' : guruhla(s.hisobdagi_qoldiq)}</td>
                          <td className="ong">{s.fakt_qoldiq == null ? '—' : guruhla(s.fakt_qoldiq)}</td>
                          <td>{fc ? <span className={`kassa-pill ${fc}`}>{fm}</span> : <span className="malumot">—</span>}</td>
                          <td><span className={`holat ${s.yopilgan ? 'yopilgan' : 'vaqtinchalik'}`}>{sanalmagan(s) ? t("O'zi yopilgan") : s.yopilgan ? t('Yopilgan') : t('Ochiq')}</span></td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}</Sahifali>
          )}
        </section>
        {sm && (
          <section className="blok kassa-panel" aria-label={t('Smena tafsiloti')}>
            <div className="kassa-panel-bosh"><h3><NavIkona nom="kalendar" className="tugma-ikon" />{kunOyMatni(sm.sana)} · {sm.ochgan}</h3>
              <span className={`holat ${sm.yopilgan ? 'yopilgan' : 'vaqtinchalik'}`}>{sanalmagan(sm) ? t("O'zi yopilgan") : sm.yopilgan ? t('Yopilgan') : t('Ochiq')}</span></div>
            <div className="kassa-satr"><span>{t('Vaqt')}</span><b>{soatMatni(sm.ochilgan)} – {sm.yopilgan ? soatMatni(sm.yopilgan) : t('hozir')}</b></div>
            <div className="kassa-satr"><span>{t('Kun boshida')}</span><b>{som(sm.boshlangich_qoldiq)}</b></div>
            {sm.yopilgan && <>
              <div className="kassa-satr"><span>{t('Hisobda')}</span><b>{som(sm.hisobdagi_qoldiq)}</b></div>
              {sanalmagan(sm) ? <>
                <div className="kassa-satr"><span>{t('Yopishda sanaldi')}</span><b className="kassa-ogoh">{t('sanalmagan')}</b></div>
                <div className="kassa-satr"><span>{sm.keyin ? t('Ertasiga {ism} sanadi', { ism: sm.keyin.kim }) : t('Keyingi ochishda')}</span><b>{sm.keyin ? som(sm.keyin.sanaldi) : t('hali sanalmagan')}</b></div>
                {sm.keyin?.farq != null && <div className="kassa-satr"><span>{t('Farq')}</span><b className={sm.keyin.farq < 0 ? 'kassa-chiqim' : sm.keyin.farq > 0 ? 'kassa-ogoh' : 'kassa-kirim'}>{sm.keyin.farq ? som(sm.keyin.farq) : t("farq yo'q")}</b></div>}
              </> : <>
              <div className="kassa-satr"><span>{t('Sanaldi')}</span><b>{som(sm.fakt_qoldiq)}</b></div>
              <div className="kassa-satr"><span>{t('Farq')}</span><b className={sm.farq < 0 ? 'kassa-chiqim' : sm.farq > 0 ? 'kassa-ogoh' : 'kassa-kirim'}>{sm.farq ? som(sm.farq) : t("farq yo'q")}</b></div>
              </>}
            </>}
            {sm.olingan > 0 && <div className="kassa-satr"><span>{t('Rahbar kassadan oldi')}</span><b>{som(sm.olingan)}</b></div>}
            {(sm.chiqqanlar || []).map((c, i) => (
              <div key={i} className="kassa-satr"><span>{t('{ism} topshirishda', { ism: c.xodim })}</span><b className={c.farq < 0 ? 'kassa-chiqim' : 'kassa-ogoh'}>{som(c.farq)}</b></div>
            ))}
            {!!sm.terminal_farq && <div className="kassa-satr"><span>{t('Terminal farqi')}</span><b className="kassa-chiqim">{som(sm.terminal_farq)}</b></div>}
            {!!sm.seyf_farq && <div className="kassa-satr"><span>{t('Seyf farqi (ochishda)')}</span><b className="kassa-chiqim">{som(sm.seyf_farq)}</b></div>}
            {sm.zalog_tekshirilmagan > 0 && <div className="kassa-satr"><span>{t('Garov tekshirilmagan')}</span><b className="kassa-ogoh">{tn(sm.zalog_tekshirilmagan, '{n} ta')}</b></div>}
            {sm.zalog_yoq > 0 && <div className="kassa-satr"><span>{t('Garov joyida emas')}</span><b className="kassa-chiqim">{tn(sm.zalog_yoq, '{n} ta')}</b></div>}
            {(sm.izoh || sm.ochish_izohi) && (
              <p className="izoh-q kassa-izoh-blok"><NavIkona nom="yordam" className="tugma-ikon" /><span>{sm.izoh}{sm.izoh && sm.ochish_izohi ? ' · ' : ''}{sm.ochish_izohi && t('ochishda: {izoh}', { izoh: sm.ochish_izohi })}</span></p>
            )}
            {!sm.yopilgan && <p className="malumot">{t('Smena hali ochiq — yopilganda sanalgan summa va farq shu yerda chiqadi.')}</p>}
          </section>
        )}
      </div>
    </>
  )
}
