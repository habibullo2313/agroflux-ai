from django import forms

from .models import Farmer, FarmTask, Field, IrrigationLog, NDVIUpload, RegistrySource, ResourceExpense, SoilTest
from .solver import CROP_MODELS


class FarmerForm(forms.ModelForm):
    class Meta:
        model = Farmer
        fields = ["user", "full_name", "farm_name", "phone", "region", "district", "mahalla_mfy"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Masalan: Aliyev Jahongir"}),
            "farm_name": forms.TextInput(attrs={"placeholder": "Masalan: Baraka Agro"}),
            "phone": forms.TextInput(attrs={"placeholder": "+998 90 123 45 67"}),
            "region": forms.TextInput(attrs={"placeholder": "Masalan: Samarqand"}),
            "district": forms.TextInput(attrs={"placeholder": "Masalan: Pastdarg'om"}),
            "mahalla_mfy": forms.TextInput(attrs={"placeholder": "Masalan: O'rtaqishloq MFY"}),
        }


class FieldForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user and not user.is_staff:
            farmer = getattr(user, "farmer_profile", None)
            self.fields["farmer"].queryset = Farmer.objects.filter(id=getattr(farmer, "id", None))
            self.fields["farmer"].initial = farmer
            self.fields["farmer"].disabled = True

    class Meta:
        model = Field
        fields = [
            "farmer",
            "name",
            "contour_number",
            "address_label",
            "area_hectare",
            "crop_type",
            "planted_crop",
            "planted_date",
            "planned_harvest_date",
            "last_agro_action",
            "last_action_date",
            "season_status",
            "soil_type",
            "irrigation_type",
            "latitude",
            "longitude",
            "boundary_geojson",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Masalan: 12-kontur"}),
            "contour_number": forms.TextInput(attrs={"placeholder": "Masalan: 274q"}),
            "address_label": forms.TextInput(attrs={"placeholder": "Masalan: Namangan, Mingbuloq, O'rtaqishloq MFY"}),
            "planted_date": forms.DateInput(attrs={"type": "date"}),
            "planned_harvest_date": forms.DateInput(attrs={"type": "date"}),
            "last_action_date": forms.DateInput(attrs={"type": "date"}),
            "area_hectare": forms.NumberInput(attrs={"step": "0.01", "placeholder": "Masalan: 18.5"}),
            "latitude": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "Masalan: 39.654321"}),
            "longitude": forms.NumberInput(attrs={"step": "0.000001", "placeholder": "Masalan: 66.959721"}),
            "boundary_geojson": forms.Textarea(attrs={"rows": 4, "placeholder": "GeoJSON polygon kiriting yoki keyin xaritada chizing"}),
        }


class ScopedFieldFormMixin:
    def set_field_queryset(self, user):
        queryset = Field.objects.select_related("farmer").all()
        if user and not user.is_staff:
            farmer = getattr(user, "farmer_profile", None)
            queryset = queryset.filter(farmer=farmer)
        self.fields["field"].queryset = queryset


class SoilTestForm(ScopedFieldFormMixin, forms.ModelForm):
    class Meta:
        model = SoilTest
        fields = ["field", "sample_date", "nitrogen", "phosphorus", "potassium", "ph", "salinity", "humus", "note"]
        widgets = {"sample_date": forms.DateInput(attrs={"type": "date"}), "note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.set_field_queryset(user)


class IrrigationLogForm(ScopedFieldFormMixin, forms.ModelForm):
    class Meta:
        model = IrrigationLog
        fields = ["field", "date", "water_amount_m3", "soil_moisture_before", "soil_moisture_after", "method", "note"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"}), "note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.set_field_queryset(user)


class ResourceExpenseForm(ScopedFieldFormMixin, forms.ModelForm):
    class Meta:
        model = ResourceExpense
        fields = ["field", "date", "category", "title", "quantity", "unit", "unit_price"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.set_field_queryset(user)


class FarmTaskForm(ScopedFieldFormMixin, forms.ModelForm):
    class Meta:
        model = FarmTask
        fields = ["field", "task_type", "title", "due_date", "status", "note"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"}), "note": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.set_field_queryset(user)


class NDVIUploadForm(forms.ModelForm):
    class Meta:
        model = NDVIUpload
        fields = ["farmer", "title", "source", "file", "crop_price", "nitrogen_cost"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Masalan: Sentinel-2 2026-05-17"}),
            "crop_price": forms.NumberInput(attrs={"step": "1000"}),
            "nitrogen_cost": forms.NumberInput(attrs={"step": "100"}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user and not user.is_staff:
            farmer = getattr(user, "farmer_profile", None)
            self.fields["farmer"].queryset = Farmer.objects.filter(id=getattr(farmer, "id", None))
            self.fields["farmer"].initial = farmer
            self.fields["farmer"].disabled = True


class RegistrySourceForm(forms.ModelForm):
    class Meta:
        model = RegistrySource
        fields = ["name", "base_url", "access_token", "data_format", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Masalan: Rasmiy kadastr eksport API"}),
            "base_url": forms.URLInput(attrs={"placeholder": "https://example.gov.uz/api/farms.csv"}),
            "access_token": forms.TextInput(attrs={"placeholder": "Rasmiy berilgan API kalit"}),
        }

class FertilizerForm(forms.Form):
    field = forms.ModelChoiceField(
        label="Dala",
        queryset=Field.objects.none(),
        required=False,
        empty_label="Dalaga bog'lamasdan hisoblash",
    )
    crop_type = forms.ChoiceField(
        label="Ekin turi",
        choices=[(key, value["name"]) for key, value in CROP_MODELS.items()],
        initial="cotton",
    )
    nir = forms.FloatField(
        label="NIR qiymati",
        min_value=0,
        initial=0.4,
        widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Masalan: 0.4"}),
    )
    red = forms.FloatField(
        label="Red qiymati",
        min_value=0,
        initial=0.2,
        widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Masalan: 0.2"}),
    )
    crop_price = forms.FloatField(
        label="1 ts hosil narxi (so'm)",
        min_value=0,
        initial=850000,
        widget=forms.NumberInput(attrs={"step": "1000"}),
    )
    nitrogen_cost = forms.FloatField(
        label="1 kg azotli o'g'it narxi (so'm)",
        min_value=0,
        initial=12000,
        widget=forms.NumberInput(attrs={"step": "100"}),
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        queryset = Field.objects.select_related("farmer").all()
        if user and not user.is_staff:
            farmer = getattr(user, "farmer_profile", None)
            queryset = queryset.filter(farmer=farmer)
            self.fields["field"].required = True
            self.fields["field"].empty_label = None
        self.fields["field"].queryset = queryset
