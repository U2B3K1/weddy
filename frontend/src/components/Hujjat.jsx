import { useEffect, useState } from 'react'
import { guruhla, hujjat, hujjatTili, sanaMatni, telefonMatni, xatoMatni } from '../api'
import { useBrend } from '../brend'
import { qogozRangi, shriftOilasi } from '../brendRang'
import { t } from '../lugat'

// Hujjat tili tanlagichi: til nomi o'z tilida yoziladi (mijoz tilini tanlash uchun)
const HUJJAT_TILLARI = [['uz', "O'zbekcha"], ['ru', 'Русский']]

// Shartnoma, kvitansiya va garov dalolatnomasi (FT-10.2, FT-7.4). «Chop etish» brauzerning chop etish oynasini
// ochadi — u yerdan printerga yuborish yoki PDF sifatida saqlash mumkin.
// Hujjat matni zakazda tanlangan tilda (TIL_TZ, 4-bosqich): bandlar va sahifa yozuvlari (h.yozuv) serverdan shu tilda
// keladi; tugmalar va tanlagich — xodimning ilova tilida.
export default function Hujjat({ zakazId, tur, onYop }) {
  const [h, setH] = useState(null)
  const [xato, setXato] = useState('')
  const [band, setBand] = useState(false)
  // Premium brend (egasi, 2026-12-11, «4a»): sarlavha salon shriftida va rangining qog'ozda o'qiladigan to'q tusida.
  // Matn Times New Roman'da qoladi; fon rangi chop etilmaydi, shuning uchun faqat yozuv va chiziq
  const b = useBrend()
  const brendUslub = b?.premium ? {
    ...(b.rang ? { '--hujjat-rang': qogozRangi(b.rang) } : {}),
    ...(shriftOilasi(b.shrift) ? { '--hujjat-sarlavha': `'${shriftOilasi(b.shrift)}', 'Times New Roman', serif` } : {}),
  } : undefined

  useEffect(() => {
    hujjat(zakazId, tur).then(setH).catch((e) => setXato(xatoMatni(e)))
  }, [zakazId, tur])

  // y('Mijoz:') — hujjat tilidagi yozuv; {joy} lar qiymat bilan to'ldiriladi
  const y = (k, p = {}) => (h?.yozuv?.[k] ?? k).replace(/\{(\w+)\}/g, (m, j) => (j in p ? p[j] : m))
  const som = (n) => `${guruhla(n)} ${y("so'm")}`

  const tilniAlmashtir = (til) => {
    if (!h || til === h.til) return
    setBand(true)
    setXato('')
    hujjatTili(zakazId, til).then(() => hujjat(zakazId, tur)).then(setH)
      .catch((e) => setXato(xatoMatni(e))).finally(() => setBand(false))
  }

  return (
    <div className="hujjat-oyna">
      <div className="hujjat-tugmalar chop-etilmaydi">
        <button className="ikkinchi" onClick={onYop}>{t('← Orqaga')}</button>
        {h && <button onClick={() => window.print()}>{t('Chop etish / PDF')}</button>}
        {h && (
          <label className="hujjat-til">
            {t('Hujjat tili')}
            <select value={h.til || 'uz'} disabled={band} onChange={(e) => tilniAlmashtir(e.target.value)}>
              {HUJJAT_TILLARI.map(([k, nom]) => <option key={k} value={k}>{nom}</option>)}
            </select>
          </label>
        )}
      </div>
      {xato && <p className="xato">{xato}</p>}
      {h && (
        <article className="hujjat" style={brendUslub}>
          <header>
            <h1>{h.sarlavha}</h1>
            <p>{sanaMatni(h.sana)}</p>
          </header>

          <table className="hujjat-tomonlar"><tbody>
            <tr>
              <td>
                <b>{y('Salon:')}</b> {h.salon.yuridik_nom}<br />
                {h.salon.stir && <>{y('STIR:')} {h.salon.stir}<br /></>}
                {h.salon.manzil && <>{h.salon.manzil}<br /></>}
                {h.salon.telefon && <>{y('Tel.:')} {telefonMatni(h.salon.telefon)}<br /></>}
                {h.filial && <>{y('Filial:')} {[h.filial.nomi, h.filial.manzil].filter(Boolean).join(', ')}</>}
              </td>
              <td>
                <b>{y('Mijoz:')}</b> {h.mijoz.fio || '________________'}<br />
                {y('Tel.:')} {telefonMatni(h.mijoz.telefon)}<br />
                {y('Olib ketish:')} {sanaMatni(h.olib_ketish)}<br />
                {y('Qaytarish:')} {sanaMatni(h.qaytarish)}
              </td>
            </tr>
          </tbody></table>

          {h.pozitsiyalar && (
            <table className="hujjat-jadval">
              <thead><tr><th>№</th><th>{y('Buyum')}</th><th>{y('Ijara narxi')}</th></tr></thead>
              <tbody>
                {h.pozitsiyalar.map((p, i) => (
                  <tr key={i}><td>{i + 1}</td><td>{p.nomi}</td><td>{som(p.narx)}</td></tr>
                ))}
              </tbody>
            </table>
          )}

          {h.salonchi_xizmatlari?.length > 0 && (
            <table className="hujjat-jadval">
              <thead><tr><th>№</th><th>{y('Salonchi xizmati')}</th><th>{y('Narx')}</th></tr></thead>
              <tbody>
                {h.salonchi_xizmatlari.map((p, i) => (
                  <tr key={i}><td>{i + 1}</td><td>{p.nomi}</td><td>{som(p.narx)}</td></tr>
                ))}
              </tbody>
            </table>
          )}

          {h.tolovlar && (
            <table className="hujjat-jadval">
              <thead><tr><th>{y('Sana')}</th><th>{y("To'lov")}</th><th>{y('Usul')}</th><th>{y('Summa')}</th><th>{y('Qabul qildi')}</th></tr></thead>
              <tbody>
                {/* C-09: qaytarilgan pul manfiy; rahbar «kelmadi» degan o'tkazma chizilgan — hisobga olinmagan */}
                {h.tolovlar.map((tl, i) => (
                  <tr key={i} className={tl.kelmadi ? 'hujjat-kelmadi' : undefined}>
                    <td>{sanaMatni(tl.sana)}</td>
                    <td>{tl.tur}{tl.kelmadi && <small> ({y('kelmadi — hisobga olinmagan')})</small>}</td>
                    <td>{tl.usul}</td>
                    <td>{tl.kelmadi ? <s>{som(tl.summa)}</s> : tl.summa < 0 ? `−${som(-tl.summa)}` : som(tl.summa)}</td>
                    <td>{tl.xodim}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {h.narx && (
            <table className="hujjat-jami"><tbody>
              {h.narx.ustama > 0 && <tr><td>{y('Mavsumiy ustama')}</td><td>{som(h.narx.ustama)}</td></tr>}
              {h.narx.salonchi_xizmati > 0 && <tr><td>{y('Salonchi xizmati')}</td><td>{som(h.narx.salonchi_xizmati)}</td></tr>}
              {h.narx.chegirma > 0 && <tr><td>{y('Chegirma')}</td><td>−{som(h.narx.chegirma)}</td></tr>}
              <tr><td><b>{y('Jami')}</b></td><td><b>{som(h.narx.jami)}</b></td></tr>
              <tr><td>{y("To'langan")}</td><td>{som(h.narx.tolangan)}</td></tr>
              {h.narx.bekor ? (<>
                {/* bekor qilingan zakaz: mijoz qarzdor emas — qoldiq o'rniga qaytarilgan va ushlab qolingan */}
                <tr><td>{y('Qaytarildi')}</td><td>{h.narx.qaytarildi ? `−${som(h.narx.qaytarildi)}` : som(0)}</td></tr>
                <tr><td>{y('Ushlab qolindi')}</td><td>{som(h.narx.ushlab_qolindi)}</td></tr>
              </>) : <tr><td>{y('Qoldiq')}</td><td>{som(h.narx.qoldiq)}</td></tr>}
            </tbody></table>
          )}

          {h.zaloglar && (
            <table className="hujjat-jadval">
              <thead><tr><th>{y('Yorliq')}</th><th>{y('Turi')}</th><th>{y('Tavsif')}</th><th>{y('Olingan')}</th><th>{y('Qaytarilgan')}</th></tr></thead>
              <tbody>
                {h.zaloglar.map((z) => (
                  <tr key={z.yorliq}>
                    <td>{z.yorliq}</td><td>{z.turi}</td><td>{z.tavsif}</td><td>{sanaMatni(z.olingan)}</td>
                    {/* C-09: jarimaga ushlangan garov «qaytarildi» deb ko'rsatilmaydi */}
                    <td>{z.ushlab_qolindi ? z.holat : z.qaytarilgan ? sanaMatni(z.qaytarilgan) : z.holat}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {h.qaytarish_akti && (
            <p>
              {y('Qaytarish: {sana}. Holat tekshiruvi: {tekshiruv}.', { sana: sanaMatni(h.qaytarish_akti.sana), tekshiruv: h.qaytarish_akti.tekshiruv.toLowerCase() })}
              {h.qaytarish_akti.kechikish_kunlari > 0 && y(' Kechikish: {kun} kun.', { kun: h.qaytarish_akti.kechikish_kunlari })}
              {h.qaytarish_akti.jarima > 0 && y(' Jarima: {jarima} (garovdan ushlandi: {ushlandi}, qarz: {qarz}).', { jarima: som(h.qaytarish_akti.jarima), ushlandi: som(h.qaytarish_akti.ushlab_qolingan), qarz: som(h.qaytarish_akti.qarz) })}
              {h.qaytarish_akti.tortilgan_gr != null && y(' Tillo buyum qayta tortildi: {gr} g — {mos}.', { gr: h.qaytarish_akti.tortilgan_gr, mos: y(h.qaytarish_akti.ogirlik_mos ? 'mos keldi' : 'mos kelmadi') })}
            </p>
          )}

          {h.bandlar && (
            <ol className="hujjat-bandlar">
              {h.bandlar.map((b) => <li key={b.raqam}><b>{b.sarlavha}.</b> {b.matn}</li>)}
            </ol>
          )}

          <table className="hujjat-imzolar"><tbody>
            <tr>{h.imzolar.map((i) => <td key={i}>{i}: ____________________</td>)}</tr>
          </tbody></table>
          {h.sotuvchi && <p className="hujjat-izoh">{y('Zakazni rasmiylashtirdi: {ism}', { ism: h.sotuvchi })}</p>}
        </article>
      )}
    </div>
  )
}
