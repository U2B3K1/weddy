from django.db import migrations

# Bilim bazasidagi qoidasi o'zgargan maqolalar (bot ular asosida noto'g'ri yo'l-yo'riq bermasin). Faqat bazaga aynan eski
# (o'zgartirilmagan) matn bilan yuklanganlari yangilanadi — ega o'zi tahrir qilganiga tegilmaydi:
# - filial: filialni platforma egasi qo'shadi va login-parol beradi, kassa har filialda doim alohida («Har filialda alohida
#   kassa» tanlovi olib tashlandi), zakaz sotuvchi biriktirilgan filialga yoziladi, sotuvchi boshqa filial planshetida
#   ishlay olmaydi (egasi, 2026-12-21–22);
# - smena: kun rahbar belgilagan soatda o'zi yopiladi (2026-12-14, `cash/avtomatik.py`) — avval «smena o'zi yopilmaydi» edi;
# - bandlik: ilovada yo'q «Salonda turibdi» yorlig'i keltirilgan edi — oddiy izohga almashtirildi;
# - oy: o'zi yopiladi va qayta ochilmaydi, xato — «Tuzatish» (`finance/services.OY_YOPIQ`) — avval «oyni qayta oching» edi.
SAVOL = "Filial qanday qo'shiladi?"
ESKI = "Sozlama → «Filiallar» da filial qo'shiladi. Faol filial bo'lsa «Har filialda alohida kassa» ni yoqish mumkin. Zakaz qurilma biriktirilgan filialga yoziladi — planshet Sozlama → «Qurilmalar va parol» → «Filial» bilan bir marta biriktiriladi."
YANGI = "Yangi filialni platforma egasi (Libosa) qo'shadi va uning login-parolini beradi — buning uchun unga murojaat qiling; filiallar soni tarifga bog'liq. Filial login-paroli bilan kirgan planshet shu filialga qotiriladi. Har filialning kassasi alohida: smena har birida o'zicha ochiladi va yopiladi. Sotuvchi va kassir Sozlama → «Xodimlar» → «Filial» bilan o'z filialiga biriktiriladi: zakazi o'sha filialga yoziladi, u faqat o'z filiali ma'lumotini ko'radi va boshqa filial planshetida ishlay olmaydi. Rahbar hamma filialni yuqori paneldagi filial tanlovi bilan kuzatadi."
MAQOLALAR = [
    (SAVOL, ESKI, YANGI),
    ('Vaziyat: kechagi smena yopilmay qolgan',
     "Smena o'zi yopilmaydi — kunlik hisobotda «Diqqat: smena hali ochiq.» deb chiqadi. Yangi smena ochib bo'lmaydi («Smena allaqachon ochiq. Unga qo'shiling.»): bugun kelgan xodim shu smenaga qo'shiladi. Smenani faqat unda oxirgi qolgan xodim yopadi: qo'lidagi naqdni sanaydi, farq bo'lsa izoh yozadi. Kecha ketgan xodim smenadan chiqmagan bo'lsa, u o'zi kirib smenadan chiqishi va pulini smenadagi xodimga yoki rahbarga topshirishi kerak — boshqa odam uning o'rniga chiqa olmaydi. Shuning uchun har kuni ish oxirida smenani yoping yoki ketayotganda smenadan chiqing.",
     "Kun o'zi yopiladi: smena yopilmay qolsa, tizim uni rahbar belgilagan soatda yopadi (standart 00:00; soat — Sozlama → «Kassa» → «Kun o'zi yopiladigan soat»). Bunday smenada hisobdagi qoldiq yoziladi, lekin pul sanalmagan bo'ladi — rahbarga shu haqda xabar boradi. Ertalab smenani ochgan xodim seyfdagi naqdni sanaydi: farq bo'lsa, ochishda ko'rinadi va rahbarga aytiladi. Yopilgan smena qayta ochilmaydi; xato bo'lsa, rahbar Kassa → «Smenalar tarixi» → «Tuzatish» bilan to'g'rilaydi. Baribir har kuni ish oxirida smenani o'zingiz yoping yoki ketayotganda smenadan chiqing: pulni sanab topshirgan ma'qul."),
    ("Xato: xarajatda («Bu oy yopilgan», «Xarajat sanasi kelajakda bo'lishi mumkin emas»)",
     "«Bu oy yopilgan: avval oyni oching.» — rahbar o'sha oyni hisobotda yopgan; o'zgartirish uchun rahbar oyni qayta ochadi. «Xarajat sanasi kelajakda bo'lishi mumkin emas.» «Kassadan to'langan xarajat bekor qilinmaydi: pul kassadan chiqqan.» «Kassadan to'langan xarajatning summasi va sanasini o'zgartirib bo'lmaydi.» «Xarajatni faqat rahbar tasdiqlaydi.»",
     "«Bu oy yopilgan: xarajatni bugungi sana bilan yozing.» — oy o'zi yopilgan (keyingi oyning 5-sanasi oxirida) va qayta ochilmaydi: xarajatni bugungi sana bilan yozing. Yopilgan oy raqamidagi xatoni rahbar Hisobotlar → «Oylik foyda» → «Tuzatish» orqali yozadi. «Xarajat sanasi kelajakda bo'lishi mumkin emas.» «Kassadan to'langan xarajat bekor qilinmaydi: pul kassadan chiqqan.» «Kassadan to'langan xarajatning summasi va sanasini o'zgartirib bo'lmaydi.» «Xarajatni faqat rahbar tasdiqlaydi.»"),
    ("Libos shu kunlarga bo'shmi, ilovada qanday ko'raman?",
     "Kassa → «Yangi zakaz» da sanalarni tanlasangiz, faqat bo'sh liboslar chiqadi (hech narsa saqlanmaydi). Bitta libosning kelgusi bronlari — libos kartasidagi «Kelgusi bronlar» da. Hamma liboslar — Zakazlar → «Bandlik kalendari»: har libos bir qator, har kun bir ustun; bo'sh katakni bossangiz, o'sha libos va kunga yangi zakaz ochiladi. «Salonda turibdi» degani «bo'sh» degani emas.",
     "Kassa → «Yangi zakaz» da sanalarni tanlasangiz, faqat bo'sh liboslar chiqadi (hech narsa saqlanmaydi). Bitta libosning kelgusi bronlari — libos kartasidagi «Kelgusi bronlar» da. Hamma liboslar — Zakazlar → «Bandlik kalendari»: har libos bir qator, har kun bir ustun; bo'sh katakni bossangiz, o'sha libos va kunga yangi zakaz ochiladi. Libos hozir salonda (javonda) turgani uning shu kunlarga bo'shligini bildirmaydi — u keyingi kunlarga bron qilingan bo'lishi mumkin, shuning uchun sanani tanlab tekshiring."),
]


def yangila(apps, schema_editor):
    BilimMaqola = apps.get_model('notify', 'BilimMaqola')
    for savol, eski, yangi in MAQOLALAR:
        BilimMaqola.objects.filter(savol=savol, javob=eski).update(javob=yangi)


class Migration(migrations.Migration):
    dependencies = [('notify', '0024_elon_rasm')]
    operations = [migrations.RunPython(yangila, migrations.RunPython.noop)]
