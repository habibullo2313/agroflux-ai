from django.contrib import admin

from .models import (
    Calculation,
    Farmer,
    FarmTask,
    Field,
    FieldZone,
    IrrigationLog,
    NDVISample,
    NDVIUpload,
    RegistrySource,
    ResourceExpense,
    SoilTest,
)


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ("farm_name", "full_name", "phone", "region", "district", "mahalla_mfy", "created_at")
    search_fields = ("farm_name", "full_name", "phone", "region", "district", "mahalla_mfy")
    list_filter = ("region", "district", "mahalla_mfy")


@admin.register(Field)
class FieldAdmin(admin.ModelAdmin):
    list_display = ("name", "contour_number", "farmer", "area_hectare", "crop_type", "planted_crop", "last_agro_action", "season_status")
    search_fields = ("name", "contour_number", "address_label", "planted_crop", "farmer__farm_name", "farmer__full_name", "farmer__region", "farmer__district", "farmer__mahalla_mfy")
    list_filter = ("crop_type", "soil_type", "irrigation_type", "season_status")


@admin.register(FieldZone)
class FieldZoneAdmin(admin.ModelAdmin):
    list_display = ("name", "field", "crop_type", "ndvi", "risk_level", "recommended_action")
    search_fields = ("name", "field__name", "field__farmer__farm_name")
    list_filter = ("risk_level", "recommended_action", "crop_type")


@admin.register(NDVIUpload)
class NDVIUploadAdmin(admin.ModelAdmin):
    list_display = ("title", "farmer", "source", "processed", "created_at")
    search_fields = ("title", "farmer__farm_name")
    list_filter = ("source", "processed", "created_at")


@admin.register(NDVISample)
class NDVISampleAdmin(admin.ModelAdmin):
    list_display = ("field", "upload", "ndvi", "risk_level", "recommended_action", "optimal_fertilizer")
    search_fields = ("field__name", "upload__title")
    list_filter = ("risk_level", "recommended_action")


@admin.register(RegistrySource)
class RegistrySourceAdmin(admin.ModelAdmin):
    list_display = ("name", "data_format", "is_active", "last_imported_at", "created_at")
    search_fields = ("name", "base_url")
    list_filter = ("data_format", "is_active")


@admin.register(SoilTest)
class SoilTestAdmin(admin.ModelAdmin):
    list_display = ("field", "sample_date", "nitrogen", "phosphorus", "potassium", "ph", "salinity", "humus")
    search_fields = ("field__name", "field__farmer__farm_name")
    list_filter = ("sample_date",)


@admin.register(IrrigationLog)
class IrrigationLogAdmin(admin.ModelAdmin):
    list_display = ("field", "date", "water_amount_m3", "soil_moisture_before", "soil_moisture_after", "method")
    search_fields = ("field__name", "field__farmer__farm_name")
    list_filter = ("method", "date")


@admin.register(ResourceExpense)
class ResourceExpenseAdmin(admin.ModelAdmin):
    list_display = ("field", "date", "category", "title", "quantity", "unit", "unit_price", "total_cost")
    search_fields = ("field__name", "title")
    list_filter = ("category", "date")


@admin.register(FarmTask)
class FarmTaskAdmin(admin.ModelAdmin):
    list_display = ("field", "task_type", "title", "due_date", "status")
    search_fields = ("field__name", "title")
    list_filter = ("task_type", "status", "due_date")


@admin.register(Calculation)
class CalculationAdmin(admin.ModelAdmin):
    list_display = (
        "field",
        "ndvi",
        "soil_nitrogen",
        "optimal_fertilizer",
        "expected_yield",
        "net_profit",
        "created_at",
    )
    search_fields = ("field__name", "field__farmer__farm_name")
    list_filter = ("field__crop_type", "created_at")
