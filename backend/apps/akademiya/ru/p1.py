"""p1.py — ruscha tarjima (apps/akademiya/tarjima.py). Kalit — o'zbekcha satr."""

RU = {
    'Ish kuni boshlandi. Seyfdagi naqd pulni sanadingiz: {som(SEYFDA)}. Shu summa bilan smenani oching.':
        'Рабочий день начался. Вы пересчитали наличные в сейфе: {som(SEYFDA)}. Откройте смену с этой суммой.',
    'Smena hali ochilmagan.':
        'Смена ещё не открыта.',
    "Smenani o'zingiz ochdingiz.":
        'Вы открыли смену сами.',
    'Smenani boshqa xodim ochgan.':
        'Смену открыл другой сотрудник.',
    "Boshlang'ich qoldiq to'g'ri.":
        'Начальный остаток верный.',
    "Boshlang'ich qoldiq {som(s.boshlangich_qoldiq)} deb yozilgan, seyfda esa {som(SEYFDA)} bor edi. Kun oxirida shu farq sizning hisobingizda chiqadi.":
        'Начальный остаток записан как {som(s.boshlangich_qoldiq)}, а в сейфе было {som(SEYFDA)}. В конце дня эта разница выйдет на вашем счёте.',
    'Menyuda «Kassa» ni oching.':
        'Откройте в меню «Касса».',
    '«Smena yopiq» yozuvi yonidagi «Smenani ochish» ni bosing.':
        'Нажмите «Открыть смену» рядом с надписью «Смена закрыта».',
    'Klaviaturadan {som(SEYFDA)[:-5]} tering — bu seyfda sanalgan naqd pul.':
        'Наберите на клавиатуре {som(SEYFDA)[:-5]} — это пересчитанные наличные в сейфе.',
    'Oynadagi «Smenani ochish» tugmasini bosing.':
        'Нажмите кнопку «Открыть смену» в окне.',
    'Smena yopiq. «Smenani ochish» ni bosing.':
        'Смена закрыта. Нажмите «Открыть смену».',
    'Seyfdagi naqdni kiriting: klaviaturadan {summa} tering.':
        'Введите наличные из сейфа: наберите на клавиатуре {summa}.',
    "Summa to'g'ri. Oynadagi «Smenani ochish» ni bosing.":
        'Сумма верная. Нажмите «Открыть смену» в окне.',
    'Kassa → Smenani ochish':
        'Касса → Открыть смену',
    "Ertalab salonga birinchi bo'lib keldingiz. Mijoz pul bermoqchi, lekin smena ochilmagan — tizim to'lovni qabul qilmaydi. Avval seyfdagi pulni sanab, smenani ochamiz.":
        'Утром вы пришли в салон первой. Клиент хочет заплатить, но смена не открыта — система не примет оплату. Сначала пересчитаем деньги в сейфе и откроем смену.',
    "Ish kunini to'g'ri boshlay olasiz: seyfni sanab, smenani ochasiz.":
        'Вы сможете правильно начать рабочий день: пересчитать сейф и открыть смену.',
    "Smena ochildi — endi to'lov qabul qilsa bo'ladi. Boshlang'ich qoldiq — bu sizdan oldin seyfda turgan pul: uni noto'g'ri kiritsangiz, kun oxirida farq chiqadi va rahbar ko'radi. Kun oxirida smena xuddi shunday sanab yopiladi.":
        'Смена открыта — теперь можно принимать оплату. Начальный остаток — это деньги, которые лежали в сейфе до вас: если ввести его неверно, в конце дня выйдет разница, и руководитель её увидит. В конце дня смену так же закрывают с пересчётом.',
    "Smena — kassaning ish kuni. U «Kassa» bo'limida ochiladi va seyfdagi naqd pulni sanashdan boshlanadi.":
        'Смена — рабочий день кассы. Её открывают в разделе «Касса», и начинается она с пересчёта наличных в сейфе.',
}
