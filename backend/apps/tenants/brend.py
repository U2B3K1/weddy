"""O'z brendi (premium tarif, `Tarif.brending`): salon logosi, o'rnatiladigan dastur (PWA) nomi va ikonkasi.

Belgisiz tarifdagi salon dasturni Libosa logosi va standart ikonkasi bilan ishlatadi (frontend/public/ikonka/).
Premium salon logo yuklaydi va ikonka fonini tanlaydi; ikonkalar saqlanganda bir marta yasaladi (fayl nomida versiya —
telefon eski ikonkani keshdan olib qolmasin). Manifest ochiq manzilda: /api/pwa/manifest/<ilova_kalit>/.
Tarif pasaytirilsa logo o'chirilmaydi, faqat ko'rsatilmaydi — qayta premiumga o'tganda o'zi qaytadi.
"""
import io

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction
from PIL import Image, ImageOps

from apps.catalog.rasm import ochish

LOGO_OLCHAM = 512
LOGO_MAKS_BAYT = 400 * 1024
# Premiumdagi qo'shimcha rasmlar: (model maydoni, eng katta tomoni px, WebP sifati). Talablar frontendda ham yoziladi
# (DasturKorinishi.jsx → TALABLAR) — o'zgartirilsa ikkalasi birga
RASMLAR = {
    'standart-rasm': ('standart_rasm', 1200, 82),   # libos kartasi 2:3 — 800×1200 gacha
    'fon': ('kirish_fon', 1920, 80),                # kirish ekrani foni — keng ekran uchun
}

# Sarlavha shriftlari (premium): kalit → Google Fonts oilasi. Hammasida lotin (ʻ « » ham), kirill va 600–700 vazn bor
# (2026-12-11 da fonts.googleapis.com dan tekshirilgan). Faqat sarlavha va salon nomiga — jadval, summa va formalar Manrope.
# Frontenddagi ro'yxat (brendRang.js → SHRIFTLAR) bilan birga o'zgartiriladi
SHRIFTLAR = {
    'playfair': 'Playfair Display', 'cormorant': 'Cormorant Garamond', 'lora': 'Lora', 'alegreya': 'Alegreya',
    'montserrat': 'Montserrat', 'raleway': 'Raleway', 'comfortaa': 'Comfortaa', 'el-messiri': 'El Messiri', 'caveat': 'Caveat',
}
RANG_RX = r'^#[0-9a-fA-F]{6}$'

# Libosa standart ikonkalari (frontend/public/ikonka/) va dastur foni
STANDART = {'192': '/ikonka/libosa-192.png', '512': '/ikonka/libosa-512.png',
            'maskable': '/ikonka/libosa-maskable.png', 'apple': '/ikonka/libosa-180.png'}
DASTUR_FONI = '#100c05'

# Ikonka foni: (yuqori, past) gradient ranglari
FONLAR = {'toq': ((42, 32, 24), (16, 12, 9)), 'tilla': ((246, 210, 146), (214, 160, 88)), 'oq': ((250, 247, 242), (236, 229, 219))}
# Ikonka turi: (fayl kaliti, o'lcham, logo egallaydigan ulush). Maskable — Android doira/kvadrat bilan qirqadi,
# xavfsiz zona markazdagi 80% doira, shuning uchun logo kichikroq.
TURLAR = (('192', 192, .70), ('512', 512, .70), ('maskable', 512, .56), ('apple', 180, .68))


def brend_faol(salon):
    return bool(salon.tarif_id and salon.tarif.brending)


def _ikonka_yoli(salon, kalit):
    return f'brend/ikonka/{salon.ilova_kalit}/v{salon.brend_versiya}-{kalit}.png'


def _png(img):
    buf = io.BytesIO()
    img.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


def _fon(olcham, ranglar):
    yuqori, past = ranglar
    chiziq = Image.new('RGB', (1, olcham))
    for y in range(olcham):
        k = y / max(1, olcham - 1)
        chiziq.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(yuqori, past)))
    return chiziq.resize((olcham, olcham))


def _ikonka(logo, olcham, ulush, ranglar):
    tuval = _fon(olcham, ranglar).convert('RGBA')
    quti = round(olcham * ulush)
    l = logo.copy()
    l.thumbnail((quti, quti), Image.LANCZOS)
    tuval.alpha_composite(l, ((olcham - l.width) // 2, (olcham - l.height) // 2))
    return tuval.convert('RGB')


def _eski_ikonkalar(salon):
    return [_ikonka_yoli(salon, k) for k, *_ in TURLAR]


def ikonkalarni_yasa(salon):
    """Logo va fon bo'yicha ikonkalarni qayta yasaydi; eski versiya fayllari saqlangach o'chadi. Salonni saqlaydi."""
    eskilar = _eski_ikonkalar(salon) if salon.brend_versiya else []
    salon.brend_versiya += 1
    if salon.logo and salon.ikonka_fon in FONLAR:
        with salon.logo.open('rb') as f:
            logo = Image.open(f)
            logo.load()
        logo = logo.convert('RGBA')
        for kalit, olcham, ulush in TURLAR:
            default_storage.save(_ikonka_yoli(salon, kalit), ContentFile(_png(_ikonka(logo, olcham, ulush, FONLAR[salon.ikonka_fon]))))
    salon.save(update_fields=['brend_versiya', 'logo', 'ikonka_fon', 'ilova_nomi'])
    transaction.on_commit(lambda: [default_storage.delete(e) for e in eskilar if default_storage.exists(e)])


@transaction.atomic
def logo_yuklash(*, salon, fayl):
    """Logo: shaffoflik saqlanadi, chetdagi bo'sh (shaffof) joy qirqiladi, 512 px gacha kichraytiriladi, PNG."""
    img = ImageOps.exif_transpose(ochish(fayl)).convert('RGBA')
    quti = img.getchannel('A').getbbox()
    if quti:
        img = img.crop(quti)
    img.thumbnail((LOGO_OLCHAM, LOGO_OLCHAM), Image.LANCZOS)
    mal = _png(img)
    if len(mal) > LOGO_MAKS_BAYT:   # juda ko'p rangli rasm — kichikroq
        img.thumbnail((320, 320), Image.LANCZOS)
        mal = _png(img)
    eski = salon.logo.name or None
    salon.logo.save('logo.png', ContentFile(mal), save=False)
    ikonkalarni_yasa(salon)
    if eski:
        transaction.on_commit(lambda: default_storage.delete(eski))
    return salon


def _webp(img, sifat):
    buf = io.BytesIO()
    img.save(buf, 'WEBP', quality=sifat, method=6)
    return buf.getvalue()


@transaction.atomic
def rasm_yuklash(*, salon, turi, fayl):
    """Standart libos rasmi yoki kirish foni: burilish to'g'rilanadi, kichraytiriladi, WebP. Eski fayl o'chadi."""
    maydon, olcham, sifat = RASMLAR[turi]
    img = ImageOps.exif_transpose(ochish(fayl)).convert('RGB')
    img.thumbnail((olcham, olcham), Image.LANCZOS)
    eski = getattr(salon, maydon).name or None
    getattr(salon, maydon).save(f'{turi}.webp', ContentFile(_webp(img, sifat)), save=False)
    salon.save(update_fields=[maydon])
    if eski:
        transaction.on_commit(lambda: default_storage.delete(eski))
    return salon


@transaction.atomic
def rasm_ochirish(*, salon, turi):
    maydon = RASMLAR[turi][0]
    eski = getattr(salon, maydon).name or None
    setattr(salon, maydon, '')
    salon.save(update_fields=[maydon])
    if eski:
        transaction.on_commit(lambda: default_storage.delete(eski))
    return salon


@transaction.atomic
def logo_ochirish(*, salon):
    eski = salon.logo.name or None
    salon.logo = ''
    ikonkalarni_yasa(salon)
    if eski:
        transaction.on_commit(lambda: default_storage.delete(eski))
    return salon


def _url(request, yol):
    # Libosa standart ikonkalari ilova (frontend) bilan birga turadi — nisbiy qoladi; yuklangan fayllar (media) to'liq manzil
    if not request or yol in STANDART.values():
        return yol
    return request.build_absolute_uri(yol)


def ikonkalar(salon):
    """Ikonka manzillari (nisbiy): premium, logo bor va fon tanlangan bo'lsa — salonniki, aks holda Libosa."""
    if salon and brend_faol(salon) and salon.logo and salon.ikonka_fon in FONLAR and salon.brend_versiya:
        return {k: default_storage.url(_ikonka_yoli(salon, k)) for k, *_ in TURLAR}
    return dict(STANDART)


def ilova_nomi(salon):
    if salon and brend_faol(salon):
        return (salon.ilova_nomi or salon.nomi).strip()[:24]
    return 'Libosa'


def brend_json(salon, request=None):
    """Kirish ekrani va ilova uchun: logo (faqat premiumda), dastur nomi, ikonka va manifest manzili."""
    faol = brend_faol(salon)
    ik = ikonkalar(salon)
    return {
        'premium': faol,
        'nomi': ilova_nomi(salon),
        'salon': salon.nomi,
        'logo': _url(request, salon.logo.url) if faol and salon.logo else None,
        'ikonka': _url(request, ik['192']),
        'apple': _url(request, ik['apple']),
        'manifest': f'/api/pwa/manifest/{salon.ilova_kalit}/',
        # tarif pasaytirilsa fayllar o'chmaydi, faqat ko'rsatilmaydi (logo kabi)
        'standart_rasm': _url(request, salon.standart_rasm.url) if faol and salon.standart_rasm else None,
        'fon': _url(request, salon.kirish_fon.url) if faol and salon.kirish_fon else None,
        'rang': salon.brend_rang if faol and salon.brend_rang else None,
        'shrift': salon.brend_shrift if faol and salon.brend_shrift in SHRIFTLAR else None,
    }


def sozlama_json(salon, request=None):
    """Sozlamadagi «Dastur ko'rinishi» bo'limi uchun."""
    return {**brend_json(salon, request), 'ilova_nomi': salon.ilova_nomi, 'ikonka_fon': salon.ikonka_fon,
            'brend_rang': salon.brend_rang, 'brend_shrift': salon.brend_shrift,
            'yuklangan_logo': _url(request, salon.logo.url) if salon.logo else None,
            'yuklangan_standart_rasm': _url(request, salon.standart_rasm.url) if salon.standart_rasm else None,
            'yuklangan_fon': _url(request, salon.kirish_fon.url) if salon.kirish_fon else None}


def manifest(salon=None):
    """Web App Manifest. Salonsiz — Libosa standarti (kirishdan oldin, hali salon tanlanmagan qurilma)."""
    ik = ikonkalar(salon)
    nomi = ilova_nomi(salon)
    return {
        # id — salonga xos va tarifdan qat'i nazar o'zgarmaydi: brauzer o'rnatilgan dasturni faqat id bir xil bo'lsa
        # yangilaydi (tarif premiumga o'tsa ikonka va nom o'zi almashadi); boshqa salonning dasturi alohida o'rnatiladi
        'id': f'/?ilova={salon.ilova_kalit}' if salon else '/',
        'name': nomi,
        'short_name': nomi[:12],
        'description': 'Kelin liboslari saloni uchun dastur',
        'start_url': '/#kirish',
        'scope': '/',
        'display': 'standalone',
        'orientation': 'any',
        'background_color': DASTUR_FONI,
        'theme_color': DASTUR_FONI,
        'icons': [
            {'src': ik['192'], 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': ik['512'], 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': ik['maskable'], 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
    }
