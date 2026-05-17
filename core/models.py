from django.contrib.auth.models import User
from django.db import models


class Farmer(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.SET_NULL,
        related_name="farmer_profile",
        verbose_name="Foydalanuvchi hisobi",
        null=True,
        blank=True,
    )
    full_name = models.CharField("Fermer F.I.Sh", max_length=150)
    farm_name = models.CharField("Fermer xo'jaligi nomi", max_length=150)
    phone = models.CharField("Telefon raqam", max_length=30)
    region = models.CharField("Viloyat", max_length=100)
    district = models.CharField("Tuman", max_length=100)
    mahalla_mfy = models.CharField("MFY / Mahalla", max_length=120, blank=True)
    created_at = models.DateTimeField("Yaratilgan sana", auto_now_add=True)

    class Meta:
        verbose_name = "Fermer"
        verbose_name_plural = "Fermerlar"
        ordering = ["farm_name"]

    def __str__(self):
        return f"{self.farm_name} - {self.full_name}"


class Field(models.Model):
    CROP_CHOICES = [
        ("cotton", "Paxta"),
        ("wheat", "G'alla"),
        ("corn", "Makkajo'xori"),
        ("vegetable", "Sabzavot"),
    ]

    SOIL_CHOICES = [
        ("loam", "Qumoq tuproq"),
        ("clay", "Loy tuproq"),
        ("sandy", "Qumli tuproq"),
        ("silt", "Sho'rxok yoki soz tuproq"),
    ]

    IRRIGATION_CHOICES = [
        ("drip", "Tomchilatib sug'orish"),
        ("furrow", "Egat orqali sug'orish"),
        ("sprinkler", "Yomg'irlatib sug'orish"),
        ("none", "Sug'orilmaydi"),
    ]

    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name="fields", verbose_name="Fermer")
    name = models.CharField("Dala nomi", max_length=120)
    contour_number = models.CharField("Kontur raqami", max_length=50, blank=True)
    address_label = models.CharField("Aniq joylashuv nomi", max_length=255, blank=True)
    area_hectare = models.DecimalField("Maydon, gektar", max_digits=10, decimal_places=2)
    crop_type = models.CharField("Ekin turi", max_length=30, choices=CROP_CHOICES)
    planted_crop = models.CharField("Aniq ekilgan nav/ekin", max_length=120, blank=True)
    planted_date = models.DateField("Ekish sanasi", null=True, blank=True)
    planned_harvest_date = models.DateField("Rejalashtirilgan hosil sanasi", null=True, blank=True)
    last_agro_action = models.CharField("Oxirgi agrotexnik ish", max_length=160, blank=True)
    last_action_date = models.DateField("Oxirgi ish sanasi", null=True, blank=True)
    season_status = models.CharField("Mavsum holati", max_length=120, blank=True)
    soil_type = models.CharField("Tuproq turi", max_length=30, choices=SOIL_CHOICES)
    irrigation_type = models.CharField("Sug'orish turi", max_length=30, choices=IRRIGATION_CHOICES)
    latitude = models.DecimalField("Kenglik", max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField("Uzunlik", max_digits=9, decimal_places=6, null=True, blank=True)
    boundary_geojson = models.TextField("Dala chegarasi GeoJSON", blank=True)
    created_at = models.DateTimeField("Yaratilgan sana", auto_now_add=True)

    class Meta:
        verbose_name = "Dala"
        verbose_name_plural = "Dalalar"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.get_crop_type_display()})"


class FieldZone(models.Model):
    ACTION_CHOICES = [
        ("fertilize", "O'g'it berish kerak"),
        ("irrigate", "Sug'orish kerak"),
        ("monitor", "Kuzatish kerak"),
        ("healthy", "Holat yaxshi"),
    ]

    RISK_CHOICES = [
        ("red", "Qizil zona"),
        ("yellow", "Sariq zona"),
        ("green", "Yashil zona"),
    ]

    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="zones", verbose_name="Dala")
    name = models.CharField("Zona nomi", max_length=120)
    crop_type = models.CharField("Ekilgan ekin", max_length=30, choices=Field.CROP_CHOICES)
    ndvi = models.FloatField("NDVI")
    risk_level = models.CharField("Zona holati", max_length=20, choices=RISK_CHOICES)
    recommended_action = models.CharField("Tavsiya", max_length=30, choices=ACTION_CHOICES)
    recommendation_text = models.TextField("Tavsiya matni")
    zone_geojson = models.TextField("Zona GeoJSON")
    created_at = models.DateTimeField("Yaratilgan sana", auto_now_add=True)

    class Meta:
        verbose_name = "Dala zonasi"
        verbose_name_plural = "Dala zonalari"
        ordering = ["field", "name"]

    def __str__(self):
        return f"{self.field.name} - {self.name}"


class NDVIUpload(models.Model):
    SOURCE_CHOICES = [
        ("sentinel2", "Sentinel-2"),
        ("drone", "Dron"),
        ("manual", "Qo'lda tayyorlangan CSV"),
    ]

    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name="ndvi_uploads", verbose_name="Fermer")
    title = models.CharField("Yuklama nomi", max_length=160)
    source = models.CharField("Manba", max_length=30, choices=SOURCE_CHOICES, default="sentinel2")
    file = models.FileField("NDVI CSV fayl", upload_to="ndvi_uploads/")
    crop_price = models.FloatField("1 ts hosil narxi", default=850000)
    nitrogen_cost = models.FloatField("1 kg azotli o'g'it narxi", default=12000)
    processed = models.BooleanField("Qayta ishlangan", default=False)
    summary = models.JSONField("Natija xulosasi", default=dict, blank=True)
    created_at = models.DateTimeField("Yuklangan sana", auto_now_add=True)

    class Meta:
        verbose_name = "NDVI yuklama"
        verbose_name_plural = "NDVI yuklamalar"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class NDVISample(models.Model):
    upload = models.ForeignKey(NDVIUpload, on_delete=models.CASCADE, related_name="samples", verbose_name="Yuklama")
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="ndvi_samples", verbose_name="Dala")
    latitude = models.FloatField("Kenglik")
    longitude = models.FloatField("Uzunlik")
    ndvi = models.FloatField("NDVI")
    risk_level = models.CharField("Zona holati", max_length=20, choices=FieldZone.RISK_CHOICES)
    recommended_action = models.CharField("Tavsiya", max_length=30, choices=FieldZone.ACTION_CHOICES)
    optimal_fertilizer = models.FloatField("Optimal o'g'it, kg/ga", default=0)
    expected_yield = models.FloatField("Kutilayotgan hosil, ts/ga", default=0)
    net_profit = models.FloatField("Sof foyda, so'm/ga", default=0)

    class Meta:
        verbose_name = "NDVI sample"
        verbose_name_plural = "NDVI samplelar"
        ordering = ["field", "risk_level"]

    def __str__(self):
        return f"{self.field.name} - {self.ndvi}"


class RegistrySource(models.Model):
    FORMAT_CHOICES = [
        ("csv", "CSV"),
        ("json", "JSON"),
    ]

    name = models.CharField("Manba nomi", max_length=160)
    base_url = models.URLField("Rasmiy API yoki fayl URL")
    access_token = models.CharField("Ruxsat kaliti / access token", max_length=500, blank=True)
    data_format = models.CharField("Format", max_length=10, choices=FORMAT_CHOICES, default="csv")
    is_active = models.BooleanField("Faol", default=True)
    last_status = models.TextField("Oxirgi holat", blank=True)
    last_imported_at = models.DateTimeField("Oxirgi import", null=True, blank=True)
    created_at = models.DateTimeField("Yaratilgan sana", auto_now_add=True)

    class Meta:
        verbose_name = "Reestr manbasi"
        verbose_name_plural = "Reestr manbalari"
        ordering = ["name"]

    def __str__(self):
        return self.name


class SoilTest(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="soil_tests", verbose_name="Dala")
    sample_date = models.DateField("Namuna sanasi")
    nitrogen = models.FloatField("Laboratoriya azoti N, kg/ga")
    phosphorus = models.FloatField("Fosfor P, mg/kg")
    potassium = models.FloatField("Kaliy K, mg/kg")
    ph = models.FloatField("pH")
    salinity = models.FloatField("Sho'rlanish, dS/m", default=0)
    humus = models.FloatField("Gumus, %", default=0)
    note = models.TextField("Izoh", blank=True)

    class Meta:
        verbose_name = "Tuproq tahlili"
        verbose_name_plural = "Tuproq tahlillari"
        ordering = ["-sample_date"]

    def __str__(self):
        return f"{self.field.name} - {self.sample_date}"


class IrrigationLog(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="irrigations", verbose_name="Dala")
    date = models.DateField("Sug'orish sanasi")
    water_amount_m3 = models.FloatField("Suv miqdori, m3")
    soil_moisture_before = models.FloatField("Oldingi namlik, %", default=0)
    soil_moisture_after = models.FloatField("Keyingi namlik, %", default=0)
    method = models.CharField("Usul", max_length=40, choices=Field.IRRIGATION_CHOICES)
    note = models.TextField("Izoh", blank=True)

    class Meta:
        verbose_name = "Sug'orish yozuvi"
        verbose_name_plural = "Sug'orish yozuvlari"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.field.name} - {self.date}"


class ResourceExpense(models.Model):
    CATEGORY_CHOICES = [
        ("seed", "Urug'"),
        ("fertilizer", "O'g'it"),
        ("fuel", "Yoqilg'i"),
        ("labor", "Ishchi kuchi"),
        ("machinery", "Texnika"),
        ("chemical", "Kimyoviy himoya"),
        ("other", "Boshqa"),
    ]

    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="expenses", verbose_name="Dala")
    date = models.DateField("Sana")
    category = models.CharField("Kategoriya", max_length=40, choices=CATEGORY_CHOICES)
    title = models.CharField("Xarajat nomi", max_length=160)
    quantity = models.FloatField("Miqdor", default=1)
    unit = models.CharField("Birlik", max_length=30, default="dona")
    unit_price = models.FloatField("Birlik narxi, so'm")

    class Meta:
        verbose_name = "Resurs va xarajat"
        verbose_name_plural = "Resurslar va xarajatlar"
        ordering = ["-date"]

    @property
    def total_cost(self):
        return self.quantity * self.unit_price

    def __str__(self):
        return f"{self.field.name} - {self.title}"


class FarmTask(models.Model):
    STATUS_CHOICES = [
        ("planned", "Rejalashtirilgan"),
        ("in_progress", "Jarayonda"),
        ("done", "Bajarilgan"),
        ("risk", "Xavf bor"),
    ]

    TASK_CHOICES = [
        ("planting", "Ekish"),
        ("irrigation", "Sug'orish"),
        ("fertilizing", "O'g'itlash"),
        ("spraying", "Himoya ishlovi"),
        ("cultivation", "Agrotexnik ishlov"),
        ("harvest", "Hosil yig'ish"),
        ("inspection", "Monitoring"),
    ]

    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="tasks", verbose_name="Dala")
    task_type = models.CharField("Vazifa turi", max_length=40, choices=TASK_CHOICES)
    title = models.CharField("Vazifa", max_length=160)
    due_date = models.DateField("Muddat")
    status = models.CharField("Holat", max_length=30, choices=STATUS_CHOICES, default="planned")
    note = models.TextField("Izoh", blank=True)

    class Meta:
        verbose_name = "Agrotexnik vazifa"
        verbose_name_plural = "Agrotexnik vazifalar"
        ordering = ["due_date"]

    def __str__(self):
        return f"{self.field.name} - {self.title}"


class Calculation(models.Model):
    field = models.ForeignKey(Field, on_delete=models.CASCADE, related_name="calculations", verbose_name="Dala")
    nir = models.FloatField("NIR")
    red = models.FloatField("Red")
    ndvi = models.FloatField("NDVI")
    crop_price = models.FloatField("1 ts hosil narxi")
    nitrogen_cost = models.FloatField("1 kg azotli o'g'it narxi")
    soil_nitrogen = models.FloatField("Tuproqdagi azot, kg/ga")
    optimal_fertilizer = models.FloatField("Optimal o'g'it, kg/ga")
    expected_yield = models.FloatField("Kutilayotgan hosil, ts/ga")
    net_profit = models.FloatField("Sof foyda, so'm/ga")
    extra_profit = models.FloatField("Qo'shimcha foyda, so'm/ga", default=0)
    roi_percent = models.FloatField("ROI, foiz", default=0)
    ai_recommendation = models.TextField("AI tavsiya", blank=True)
    created_at = models.DateTimeField("Hisoblangan sana", auto_now_add=True)

    class Meta:
        verbose_name = "Hisob-kitob"
        verbose_name_plural = "Hisob-kitoblar"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.field.name} - {self.created_at:%Y-%m-%d %H:%M}"
