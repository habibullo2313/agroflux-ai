# AgroFlux AI

AgroFlux AI - NDVI, Mitscherlich-Baule hosildorlik modeli va iqtisodiy optimallashtirish asosida azotli o'g'it miqdorini hisoblaydigan Django MVP.

## Ishga tushirish

```powershell
cd "C:\Users\HABIBULLO\OneDrive\Desktop\qishloq x"
.\.venv\Scripts\activate
python manage.py runserver
```

Brauzerda ochish:

```text
http://127.0.0.1:8000/
```

Tizim avval login sahifasini ochadi.

```text
Demo admin: admin / Admin12345!
Demo fermer: fermer / Fermer12345!
```

## 1-bosqich: NDVI orqali tuproq azotini baholash

Sun'iy yo'ldosh yoki dron NIR va Red spektr qaytishini beradi.

```text
NDVI = (NIR - Red) / (NIR + Red)
N_s = k_ndvi * NDVI + N_base
```

Loyihadagi koeffitsiyentlar:

```text
k_ndvi = 150.0
N_base = 15.0 kg/ga
```

## 2-bosqich: Mitscherlich-Baule hosildorlik modeli

Hosildorlik umumiy azot miqdoriga bog'liq holda eksponental model bilan hisoblanadi.

```text
Y(N_f) = Y_max * (1 - exp(-b_n * (N_s + N_f)))
```

Loyihadagi koeffitsiyentlar:

```text
Y_max = 45.0 ts/ga
b_n = 0.025
```

## 3-bosqich: Iqtisodiy optimallashtirish

Maqsad - sof foydani maksimal qilish.

```text
Profit(N_f) = P_crop * Y(N_f) - C_n * N_f
```

SciPy `minimize` funksiyasi minimallashtiradi, shuning uchun kodda `-profit` qaytariladi.

```text
0 <= N_f <= 300 kg/ga
```

## Asosiy fayllar

```text
core/solver.py       - matematik yadro
core/forms.py        - kiritish formasi
core/views.py        - hisoblash va sahifaga chiqarish
templates/core/      - HTML sahifa
static/core/css/     - dizayn
agroflux_ai/         - Django konfiguratsiyasi
```

## Qo'shilgan MVP modullari

```text
1. Fermer kabineti uchun Farmer modeli
2. Dala boshqaruvi uchun Field modeli
3. Hisob-kitob tarixi uchun Calculation modeli
4. Django admin panel
5. Dashboard sahifasi
6. Fermer qo'shish sahifasi
7. Dala qo'shish sahifasi
8. Ekin turi bo'yicha alohida koeffitsiyentlar
9. AI tavsiya matni va hisobot sahifasi
10. RESTga yaqin JSON API endpointlar
11. Admin va fermer uchun alohida dostup
12. Login majburiy kirish sahifasi
```

## API

```text
GET  /api/summary/
POST /api/optimize/
POST /api/v1/spatial-optimize  (FastAPI)
```

`/api/optimize/` uchun POST maydonlari:

```text
nir
red
crop_price
nitrogen_cost
crop_type
```

## Startup yo'l xaritasi

AgroFlux AI qishloq xo'jaligi uchun keng qamrovli platformaga aylanishi uchun keyingi yirik modullar:

```text
1. Xarita va dala poligoni: Leaflet yoki Mapbox orqali dala chegarasini chizish
2. Sentinel-2 integratsiyasi: haqiqiy NDVI rasmlarini yuklash va zonalarga ajratish
3. Tuproq laboratoriya moduli: NPK, pH, sho'rlanish, gumus ko'rsatkichlari
4. Sug'orish moduli: suv sarfi, navbat, namlik sensori, tomchilatib sug'orish nazorati
5. Kasallik va zararkunanda monitoringi: rasm yuklash va AI diagnostika
6. Ombor va resurslar: urug', o'g'it, yoqilg'i, texnika xarajatlari
7. Moliya moduli: xarajat, daromad, foyda, ROI, mavsum yakuni
8. Agrotexnik kalendar: ekish, sug'orish, o'g'itlash, ishlov berish rejalari
9. Agronom-admin paneli: barcha fermerlarni kuzatish, xavfli dalalarni ajratish
10. PDF/Excel hisobot: bank, investor, fermer va agronom uchun eksport
11. SMS/Telegram ogohlantirish: qizil zona, sug'orish, o'g'itlash eslatmalari
12. Mobil API: Android/iOS ilova uchun DRF asosidagi to'liq API
```

## Hozir qo'shilgan kengaytirilgan modullar

```text
GPS xarita:
  Leaflet/OpenStreetMap orqali O'zbekiston xaritasi ulanadi.
  Har bir dala koordinata va polygon bilan saqlanadi.
  Maqsad: NDVI qiymati qaysi real dala va hududdan kelganini bog'lash.

Dala chegarasi GeoJSON:
  Dala polygonini chizish va saqlash endpointi bor.
  Maqsad: keyinchalik Sentinel-2 yoki dron NDVI qatlamini aynan shu poligon bo'yicha kesib olish.

Dala zonalari:
  FieldZone modeli qizil, sariq va yashil zonalarni GeoJSON sifatida saqlaydi.
  Maqsad: qayerga o'g'it berish, qayerni sug'orish va qayerni faqat kuzatish kerakligini ko'rsatish.

Fermer xo'jaliklari reestri importi:
  Admin CSV fayl yuklaydi.
  Viloyat, tuman, MFY, fermer xo'jaligi, dala maydoni va GPS bazaga saqlanadi.
  Xarita qidiruvi shu bazadan izlaydi.

Tuproq tahlili:
  N, P, K, pH, sho'rlanish, gumus.
  Maqsad: NDVI orqali baholangan N_s qiymatini laboratoriya ma'lumoti bilan solishtirish va aniqroq agronomik qaror berish.

Sug'orish monitoringi:
  Suv miqdori, namlik oldin/keyin, sug'orish usuli.
  Maqsad: azot samaradorligini tushuntirish. Namlik past bo'lsa, o'g'it samarasi kamayishi mumkin.

Resurs va xarajat:
  Urug', o'g'it, yoqilg'i, texnika, ishchi kuchi xarajatlari.
  Maqsad: Profit = P_crop * Y - C_n * N_f modelini mavsumdagi haqiqiy xarajatlar bilan kengaytirish.

Agrotexnik kalendar:
  Ekish, sug'orish, o'g'itlash, himoya ishlovi, monitoring vazifalari.
  Maqsad: model tavsiyasini amaliy ish rejasiga aylantirish.
```

## Formulalar qayerda ishlatiladi

```text
1. GPS xarita va dala:
   Qaysi dala hisoblanayotganini aniqlaydi.

2. NDVI:
   NIR va Red qiymatlaridan ekin holati hisoblanadi.
   NDVI = (NIR - Red) / (NIR + Red)

3. Tuproqdagi azot:
   NDVI asosida taxminiy mavjud azot topiladi.
   N_s = k_ndvi * NDVI + N_base

4. Tuproq laboratoriyasi:
   N_s natijasini tekshirish, kalibrlash va agronomik izoh berish uchun ishlatiladi.

5. Sug'orish:
   Azot samaradorligining real sharoitini tushuntiradi.

6. Hosildorlik modeli:
   Beriladigan o'g'it hosilga qanday ta'sir qilishini hisoblaydi.
   Y = Y_max * (1 - exp(-b_n * (N_s + N_f)))

7. Iqtisodiy optimallashtirish:
   Eng ko'p hosil emas, eng ko'p sof foyda beradigan o'g'it miqdorini topadi.
   Profit = P_crop * Y - C_n * N_f

8. Resurs va xarajat:
   Modeldagi sof foydani xo'jalikning haqiqiy mavsum xarajatlari bilan kuzatadi.

9. Kalendar:
   Solver natijasini fermer bajaradigan vazifaga aylantiradi.

10. Admin nazorati:
   Admin barcha fermer, dala, NDVI, xarajat va vazifalarni ko'radi.
   Fermer faqat o'z xo'jaligini ko'radi.
```

## Bitta hostda spatial optimizer

Deploy oson bo'lishi uchun spatial optimizer Django ichiga ham ulangan. Asosiy ishga tushirish bitta:

```powershell
cd "C:\Users\HABIBULLO\OneDrive\Desktop\qishloq x"
.\.venv\Scripts\activate
python manage.py runserver
```

Ochish:

```text
http://127.0.0.1:8000/accounts/login/
http://127.0.0.1:8000/spatial/
```

Endpoint:

```text
POST /api/v1/spatial-optimize/
```

FastAPI fayllari ham loyihada saqlangan, lekin serverga joylashda majburiy emas. Bepul hosting uchun bitta Django app yetadi.

Input:

```json
{
  "nir_band": [[0.40, 0.44], [0.70, 0.72]],
  "red_band": [[0.20, 0.18], [0.10, 0.10]],
  "soil_type": "loamy",
  "crop_variety": "cotton",
  "p_crop": 850000,
  "c_n": 12000
}
```

Backend qatlamlari:

```text
1. AI Computer Vision enhancement:
   Bulut, soya, chang va noto'g'ri piksel qiymatlari aniqlanadi va interpolatsiya qilinadi.

2. AI calibration:
   k_ndvi, N_base, Y_max, b_n tuproq turi va ekin naviga qarab tanlanadi.

3. Matrix NDVI:
   Har bir piksel uchun NDVI hisoblanadi.

4. Spatial optimization:
   Har bir piksel uchun L-BFGS-B orqali optimal N_f topiladi.

5. Weather risk:
   Kuchli yomg'ir xavfi bo'lsa HOLD_HEAVY_RAIN_PREDICTED qaytadi.
```

Frontend:

```text
Tailwind CSS
UZ / RU / ENG dropdown
Client-side JSON localization
Sahifa reload qilmasdan to'liq tarjima bo'ladi
```
