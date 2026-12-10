// Navigatsiya belgilari — ixcham stroke SVG (Lucide uslubi), yangi bog'liqlik talab qilmaydi.
const YOLLAR = {
  dashbord: (<><rect x="3" y="3" width="7" height="9" rx="1" /><rect x="14" y="3" width="7" height="5" rx="1" /><rect x="14" y="12" width="7" height="9" rx="1" /><rect x="3" y="16" width="7" height="5" rx="1" /></>),
  // Asosiy bo'limlar — egasining maketidagi belgilar (2026-12-03): Dashboard — uy (ravoqli eshik), Zakazlar — belgili daftarcha,
  // Liboslar — libos, Kassa — pul qutisi, Hisobotlar — to'rt ustun; chap panel va telefon pastki paneli bir xil
  bosh: (<><path d="M2.5 10.8 12 3l9.5 7.8" /><path d="M5 9.2V19a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V9.2" /><path d="M10 21v-4.2a2 2 0 0 1 4 0V21" /></>),
  yangi: (<><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></>),
  zakazlar: (<><rect x="8" y="2" width="8" height="4" rx="1" /><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2" /><path d="m9 14 2 2 4-4" /></>),
  mijozlar: (<><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.2a6.5 6.5 0 0 1 3.5 5.8" /></>),
  kalendar: (<><rect x="3" y="4" width="18" height="18" rx="2" /><path d="M16 2v4M8 2v4M3 10h18" /></>),
  // Liboslar — yelkasi ingichka bog'ichli, beli tor, etagi kengaygan libos
  katalog: (<><path d="M9.3 2.5l.5 4M14.7 2.5l-.5 4" /><path d="M9.8 6.5Q12 8.6 14.2 6.5L13.5 11Q16.8 14.6 19 20Q12 22 5 20Q7.2 14.6 10.5 11Z" /><path d="M10.5 11h3" /></>),
  // Kassa — pul qutisi: qopqoq chizig'i, ostida osilgan belgi va tutqich
  kassa: (<><rect x="2.5" y="4.5" width="19" height="15" rx="2" /><path d="M2.5 9.5h19" /><path d="m10 9.5 2 2.3 2-2.3" /><path d="M10.5 15.5h3" /></>),
  // Hisobotlar — asos chizig'ida o'sib boruvchi to'rt ustun (ustunlar ingichkaroq — 22px'da bir-biriga qo'shilmaydi)
  hisobotlar: (<><path d="M3 21h18" /><g strokeWidth="1.4"><rect x="4" y="15" width="3" height="4" rx=".5" /><rect x="8.5" y="11.5" width="3" height="7.5" rx=".5" /><rect x="13" y="8" width="3" height="11" rx=".5" /><rect x="17.5" y="4.5" width="3" height="14.5" rx=".5" /></g></>),
  sozlamalar: (<><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z" /></>),
  koproq: (<><circle cx="5" cy="12" r="1.2" /><circle cx="12" cy="12" r="1.2" /><circle cx="19" cy="12" r="1.2" /></>),
  // Interfeys ikonkalari — matnli belgilar (✓ ○ ‹ › +) o'rniga
  bajarildi: (<><circle cx="12" cy="12" r="9" /><path d="m8.5 12.5 2.5 2.5 4.5-5" /></>),
  doira: (<circle cx="12" cy="12" r="9" />),
  chap: (<path d="m15 6-6 6 6 6" />),
  ong: (<path d="m9 6 6 6-6 6" />),
  qosh: (<path d="M12 5v14M5 12h14" />),
  qidiruv: (<><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>),
  yop: (<path d="M6 6l12 12M18 6 6 18" />),
  // Sozlama bo'limlari — asosiy menyudagidek har birining o'z belgisi
  qalqon: (<path d="M12 3 20 6v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6Z" />),
  soat: (<><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>),
  qaytar: (<><path d="M9 14 4 9l5-5" /><path d="M4 9h10.5a5.5 5.5 0 0 1 0 11H11" /></>),
  hujjat: (<><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Z" /><path d="M14 3v6h6M8 13h8M8 17h5" /></>),
  quyosh: (<><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>),
  raqam: (<path d="M5 9h14M5 15h14M10 4 8 20M16 4l-2 16" />),
  yorliq: (<><path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L3 13V3h10l7.6 7.6a2 2 0 0 1 0 2.8Z" /><circle cx="7.5" cy="7.5" r="1.2" /></>),
  foiz: (<><path d="M19 5 5 19" /><circle cx="6.5" cy="6.5" r="2.5" /><circle cx="17.5" cy="17.5" r="2.5" /></>),
  sovga: (<><path d="M3 8h18v4H3ZM5 12v9h14v-9M12 8v13" /><path d="M12 8S10.5 3.5 8 3.5a2.25 2.25 0 0 0 0 4.5M12 8s1.5-4.5 4-4.5a2.25 2.25 0 0 1 0 4.5" /></>),
  telefon: (<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2Z" />),
  xabar: (<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2Z" />),
  vilka: (<><path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0Z" /><path d="M12 17v5" /></>),
  joy: (<><path d="M12 21s7-6.2 7-11.5a7 7 0 0 0-14 0C5 14.8 12 21 12 21Z" /><circle cx="12" cy="9.5" r="2.5" /></>),
  bino: (<><path d="M4 21V6l8-3 8 3v15M2 21h20" /><path d="M9 21v-5h6v5M8 9h1M15 9h1M8 12.5h1M15 12.5h1" /></>),
  qurilma: (<><rect x="5" y="2.5" width="14" height="19" rx="2" /><path d="M11 18h2" /></>),
  yordam: (<><circle cx="12" cy="12" r="9" /><path d="M9.2 9.3a3 3 0 0 1 5.6 1.2c0 2-2.8 2.6-2.8 4M12 17.5h.01" /></>),
  // Hisobot bo'limlari
  tarozi: (<><path d="M12 3v18M7 21h10M5 7h14" /><path d="m5 7-3 6a3 3 0 0 0 6 0ZM19 7l-3 6a3 3 0 0 0 6 0Z" /></>),
  hamyon: (<><path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-3" /><path d="M21 9h-5a3 3 0 0 0 0 6h5Z" /><path d="M3 7h16" /></>),
  bank: (<><path d="M3 10 12 4l9 6M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18" /></>),
  ustun: (<><path d="M3 21h18" /><rect x="5" y="11" width="3" height="7" rx="1" /><rect x="10.5" y="6" width="3" height="12" rx="1" /><rect x="16" y="9" width="3" height="9" rx="1" /></>),
  seyf: (<><rect x="3" y="4" width="18" height="16" rx="2" /><circle cx="12" cy="12" r="3.5" /><path d="M12 8.5V10M12 14v1.5M7 20v1.5M17 20v1.5" /></>),
  tarix: (<><path d="M3 12a9 9 0 1 0 3-6.7L3 8" /><path d="M3 3v5h5M12 7.5V12l3 2" /></>),
  galereya: (<><rect x="3" y="3" width="18" height="18" rx="2" /><circle cx="9" cy="9" r="2" /><path d="m21 15-3.1-3.1a2 2 0 0 0-2.8 0L6 21" /></>),
  kamera: (<><path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3l-2.5-3Z" /><circle cx="12" cy="13" r="3" /></>),
  chiqish: (<><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="m16 17 5-5-5-5" /><path d="M21 12H9" /></>),
  // profil menyusi (egasi, 2026-12-09): Akademiya — bitiruvchi qalpog'i, rasmni o'chirish — savatcha
  akademiya: (<><path d="M2 9.5 12 5l10 4.5-10 4.5L2 9.5Z" /><path d="M6 11.3v4.2c0 1.4 2.7 3 6 3s6-1.6 6-3v-4.2" /><path d="M22 9.5v5" /></>),
  til: (<><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3Z" /></>),
  savat: (<><path d="M4 7h16M10 11v6M14 11v6" /><path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12" /><path d="M9 7V4.5A1.5 1.5 0 0 1 10.5 3h3A1.5 1.5 0 0 1 15 4.5V7" /></>),
  // telefon pastki paneli (maket): «Bosh» — uy, «Profil» — odam
  uy: (<><path d="M3 11 12 3l9 8v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1Z" /></>),
  profil: (<><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>),
  pastga: (<><path d="M12 4v12M6 11l6 6 6-6" /><path d="M5 21h14" /></>),
  almashtir: (<><path d="M16 3h5v5" /><path d="M21 3l-7 7" /><path d="M8 21H3v-5" /><path d="M3 21l7-7" /></>),
}

export default function NavIkona({ nom, className = 'nav-ikon' }) {
  return (
    <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {YOLLAR[nom] || YOLLAR.koproq}
    </svg>
  )
}
