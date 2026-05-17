import json
import csv
from datetime import datetime
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen

from django.db.models import Q, Sum
from django.utils import timezone
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseBadRequest, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from agroflux_api.engine import AgroFluxSpatialEngine

from .forms import (
    FarmerForm,
    FarmTaskForm,
    FertilizerForm,
    FieldForm,
    IrrigationLogForm,
    NDVIUploadForm,
    RegistrySourceForm,
    ResourceExpenseForm,
    SoilTestForm,
)
from .models import Calculation, Farmer, FarmTask, Field, FieldZone, IrrigationLog, NDVIUpload, RegistrySource, ResourceExpense, SoilTest
from .ndvi_processor import process_ndvi_upload
from .solver import optimize_fertilizer


spatial_engine = AgroFluxSpatialEngine()


def scoped_fields(user):
    queryset = Field.objects.select_related("farmer")
    if user.is_staff:
        return queryset.all()
    farmer = getattr(user, "farmer_profile", None)
    return queryset.filter(farmer=farmer)


def scoped_calculations(user):
    queryset = Calculation.objects.select_related("field", "field__farmer")
    if user.is_staff:
        return queryset.all()
    farmer = getattr(user, "farmer_profile", None)
    return queryset.filter(field__farmer=farmer)


def scoped_model(user, model):
    queryset = model.objects.select_related("field", "field__farmer")
    if user.is_staff:
        return queryset.all()
    farmer = getattr(user, "farmer_profile", None)
    return queryset.filter(field__farmer=farmer)


def scoped_uploads(user):
    queryset = NDVIUpload.objects.select_related("farmer")
    if user.is_staff:
        return queryset.all()
    farmer = getattr(user, "farmer_profile", None)
    return queryset.filter(farmer=farmer)


def apply_location_search(queryset, search_text):
    if not search_text:
        return queryset

    normalized = (
        search_text.replace(",", " ")
        .replace(".", " ")
        .replace("viloyati", " ")
        .replace("tumani", " ")
        .replace("fermer", " ")
        .replace("xo'jaligi", " ")
        .replace("хўжалиги", " ")
    )
    tokens = [token.strip() for token in normalized.split() if len(token.strip()) >= 2]

    for token in tokens:
        variants = {token, token.replace("'", ""), token.replace("ʻ", ""), token.replace("`", "")}
        query = Q()
        for variant in variants:
            query |= (
                Q(name__icontains=variant)
                | Q(address_label__icontains=variant)
                | Q(farmer__farm_name__icontains=variant)
                | Q(farmer__full_name__icontains=variant)
                | Q(farmer__region__icontains=variant)
                | Q(farmer__district__icontains=variant)
                | Q(farmer__mahalla_mfy__icontains=variant)
            )
        queryset = queryset.filter(
            query
        )

    return queryset


def decode_uploaded_text(uploaded_file):
    raw = uploaded_file.read()
    for encoding in ("utf-8-sig", "utf-8", "cp1251", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def safe_json_loads(raw_value):
    if not raw_value:
        return None
    try:
        return json.loads(raw_value)
    except json.JSONDecodeError:
        return None


def import_registry_csv(uploaded_file):
    text = decode_uploaded_text(uploaded_file)
    reader = csv.DictReader(text.splitlines())
    return import_registry_rows(reader)


def import_registry_rows(rows):
    created_fields = 0
    updated_fields = 0
    errors = []

    for row_number, row in enumerate(rows, start=1):
        try:
            farm_name = str(row.get("farm_name", "")).strip()
            if not farm_name:
                raise ValueError("farm_name bo'sh")

            region = str(row.get("region", "")).strip()
            district = str(row.get("district", "")).strip()
            mahalla_mfy = str(row.get("mahalla_mfy", "")).strip()

            farmer, _ = Farmer.objects.update_or_create(
                farm_name=farm_name,
                region=region,
                district=district,
                mahalla_mfy=mahalla_mfy,
                defaults={
                    "full_name": str(row.get("full_name", farm_name)).strip() or farm_name,
                    "phone": str(row.get("phone", "")).strip(),
                },
            )

            field_name = str(row.get("field_name", "")).strip() or f"{farm_name} dalasi"
            boundary_geojson = str(row.get("boundary_geojson", "")).strip()
            field_defaults = {
                "contour_number": str(row.get("contour_number", "")).strip(),
                "address_label": str(row.get("address_label", "")).strip(),
                "area_hectare": float(row.get("area_hectare", 0) or 0),
                "crop_type": str(row.get("crop_type", "cotton")).strip() or "cotton",
                "planted_crop": str(row.get("planted_crop", "")).strip(),
                "planted_date": parse_optional_date(row.get("planted_date")),
                "planned_harvest_date": parse_optional_date(row.get("planned_harvest_date")),
                "last_agro_action": str(row.get("last_agro_action", "")).strip(),
                "last_action_date": parse_optional_date(row.get("last_action_date")),
                "season_status": str(row.get("season_status", "")).strip(),
                "soil_type": str(row.get("soil_type", "loam")).strip() or "loam",
                "irrigation_type": str(row.get("irrigation_type", "drip")).strip() or "drip",
                "latitude": float(row["latitude"]) if row.get("latitude") else None,
                "longitude": float(row["longitude"]) if row.get("longitude") else None,
                "boundary_geojson": boundary_geojson if safe_json_loads(boundary_geojson) else "",
            }
            _, created = Field.objects.update_or_create(
                farmer=farmer,
                name=field_name,
                defaults=field_defaults,
            )
            if created:
                created_fields += 1
            else:
                updated_fields += 1
        except (ValueError, TypeError) as exc:
            errors.append(f"{row_number}-yozuv: {exc}")

    return {
        "created_fields": created_fields,
        "updated_fields": updated_fields,
        "errors": errors,
    }


def parse_optional_date(value):
    if not value:
        return None
    value = str(value).strip()
    for date_format in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, date_format).date()
        except ValueError:
            continue
    return None


def import_registry_from_source(source):
    headers = {"User-Agent": "AgroFluxAI/1.0"}
    if source.access_token:
        headers["Authorization"] = f"Bearer {source.access_token}"

    request = Request(source.base_url, headers=headers)
    with urlopen(request, timeout=20) as response:
        raw = response.read()

    if source.data_format == "json":
        data = json.loads(raw.decode("utf-8-sig"))
        rows = data.get("results", data) if isinstance(data, dict) else data
        if not isinstance(rows, list):
            raise ValueError("JSON ro'yxat yoki {'results': [...]} formatida bo'lishi kerak")
        return import_registry_rows(rows)

    text = raw.decode("utf-8-sig")
    reader = csv.DictReader(text.splitlines())
    return import_registry_rows(reader)


@login_required
def dashboard(request):
    fields = scoped_fields(request.user)
    all_calculations = scoped_calculations(request.user)
    calculations = all_calculations[:8]
    latest_result = None

    if request.method == "POST":
        form = FertilizerForm(request.POST, user=request.user)
        if form.is_valid():
            field = form.cleaned_data["field"]
            crop_type = form.cleaned_data["crop_type"]
            if field:
                crop_type = field.crop_type

            latest_result = optimize_fertilizer(
                nir=form.cleaned_data["nir"],
                red=form.cleaned_data["red"],
                crop_price=form.cleaned_data["crop_price"],
                nitrogen_cost=form.cleaned_data["nitrogen_cost"],
                crop_type=crop_type,
            )

            if field and latest_result["status"] == "Muvaffaqiyatli":
                Calculation.objects.create(
                    field=field,
                    nir=latest_result["nir"],
                    red=latest_result["red"],
                    ndvi=latest_result["ndvi"],
                    crop_price=form.cleaned_data["crop_price"],
                    nitrogen_cost=form.cleaned_data["nitrogen_cost"],
                    soil_nitrogen=latest_result["tuproqdagi_azot_kg_ga"],
                    optimal_fertilizer=latest_result["optimal_sepish_miqdori_kg_ga"],
                    expected_yield=latest_result["kutilayotgan_hosil_ts_ga"],
                    net_profit=latest_result["sof_foyda_som_ga"],
                    extra_profit=latest_result["qoshimcha_foyda_som_ga"],
                    roi_percent=latest_result["roi_foiz"],
                    ai_recommendation=latest_result["ai_tavsiya"],
                )
                return redirect("field_detail", field_id=field.id)
    else:
        form = FertilizerForm(user=request.user)

    total_area = fields.aggregate(total=Sum("area_hectare"))["total"] or 0
    total_profit = all_calculations.aggregate(total=Sum("net_profit"))["total"] or 0
    total_fertilizer = all_calculations.aggregate(total=Sum("optimal_fertilizer"))["total"] or 0
    total_extra_profit = all_calculations.aggregate(total=Sum("extra_profit"))["total"] or 0
    total_expense = sum(item.total_cost for item in scoped_model(request.user, ResourceExpense))

    context = {
        "form": form,
        "result": latest_result,
        "fields": fields[:6],
        "calculations": calculations,
        "tasks": scoped_model(request.user, FarmTask)[:6],
        "soil_tests": scoped_model(request.user, SoilTest)[:4],
        "irrigations": scoped_model(request.user, IrrigationLog)[:4],
        "ndvi_uploads": scoped_uploads(request.user)[:5],
        "stats": {
            "farmers": Farmer.objects.count() if request.user.is_staff else 1,
            "fields": fields.count(),
            "area": total_area,
            "profit": total_profit,
            "fertilizer": total_fertilizer,
            "extra_profit": total_extra_profit,
            "expense": total_expense,
        },
    }
    return render(request, "core/dashboard.html", context)


@staff_member_required
def farmer_create(request):
    if request.method == "POST":
        form = FarmerForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("dashboard")
    else:
        form = FarmerForm()

    return render(request, "core/form_page.html", {"form": form, "title": "Fermer qo'shish"})


@staff_member_required
def registry_import(request):
    result = None
    if request.method == "POST":
        uploaded_file = request.FILES.get("registry_file")
        if uploaded_file:
            result = import_registry_csv(uploaded_file)
        else:
            result = {"created_fields": 0, "updated_fields": 0, "errors": ["CSV fayl tanlanmagan"]}

    return render(request, "core/registry_import.html", {"result": result})


@login_required
def registry_list(request):
    search_text = request.GET.get("q", "").strip()
    fields = apply_location_search(scoped_fields(request.user), search_text).select_related("farmer")[:300]
    return render(
        request,
        "core/registry_list.html",
        {
            "fields": fields,
            "search_text": search_text,
        },
    )


@staff_member_required
def registry_source_create(request):
    result = None
    if request.method == "POST":
        form = RegistrySourceForm(request.POST)
        if form.is_valid():
            source = form.save()
            if "import_now" in request.POST:
                try:
                    result = import_registry_from_source(source)
                    source.last_status = f"OK: {result['created_fields']} yangi, {result['updated_fields']} yangilandi"
                    source.last_imported_at = timezone.now()
                    source.save(update_fields=["last_status", "last_imported_at"])
                except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                    source.last_status = f"Xatolik: {exc}"
                    source.save(update_fields=["last_status"])
                    result = {"created_fields": 0, "updated_fields": 0, "errors": [str(exc)]}
            else:
                return redirect("registry_source_create")
    else:
        form = RegistrySourceForm()

    sources = RegistrySource.objects.all()
    return render(request, "core/registry_source.html", {"form": form, "sources": sources, "result": result})


@login_required
def field_create(request):
    if request.method == "POST":
        form = FieldForm(request.POST, user=request.user)
        if form.is_valid():
            field = form.save()
            return redirect("field_detail", field_id=field.id)
    else:
        form = FieldForm(user=request.user)

    return render(request, "core/form_page.html", {"form": form, "title": "Dala qo'shish"})


def create_scoped_record(request, form_class, title, redirect_name="dashboard"):
    if request.method == "POST":
        form = form_class(request.POST, user=request.user)
        if form.is_valid():
            record = form.save()
            return redirect("field_detail", field_id=record.field.id)
    else:
        form = form_class(user=request.user)

    return render(request, "core/form_page.html", {"form": form, "title": title})


@login_required
def soil_test_create(request):
    return create_scoped_record(request, SoilTestForm, "Tuproq tahlili qo'shish")


@login_required
def irrigation_create(request):
    return create_scoped_record(request, IrrigationLogForm, "Sug'orish yozuvi qo'shish")


@login_required
def expense_create(request):
    return create_scoped_record(request, ResourceExpenseForm, "Resurs yoki xarajat qo'shish")


@login_required
def task_create(request):
    return create_scoped_record(request, FarmTaskForm, "Agrotexnik vazifa qo'shish")


@login_required
def ndvi_upload_create(request):
    result = None
    if request.method == "POST":
        form = NDVIUploadForm(request.POST, request.FILES, user=request.user)
        if form.is_valid():
            upload = form.save()
            fields = scoped_fields(request.user).filter(farmer=upload.farmer)
            result = process_ndvi_upload(upload, fields)
            return redirect("ndvi_upload_detail", upload_id=upload.id)
    else:
        form = NDVIUploadForm(user=request.user)

    return render(request, "core/ndvi_upload.html", {"form": form, "result": result})


@login_required
def ndvi_upload_detail(request, upload_id):
    upload = get_object_or_404(scoped_uploads(request.user), id=upload_id)
    samples = upload.samples.select_related("field")[:200]
    return render(request, "core/ndvi_upload_detail.html", {"upload": upload, "samples": samples})


@login_required
def field_detail(request, field_id):
    field = get_object_or_404(scoped_fields(request.user), id=field_id)
    calculations = field.calculations.all()
    latest_soil = field.soil_tests.first()
    latest_irrigation = field.irrigations.first()
    expenses = field.expenses.all()
    return render(
        request,
        "core/field_detail.html",
        {
            "field": field,
            "calculations": calculations,
            "latest": calculations.first(),
            "latest_soil": latest_soil,
            "latest_irrigation": latest_irrigation,
            "expenses": expenses[:8],
            "tasks": field.tasks.all()[:8],
            "total_expense": sum(item.total_cost for item in expenses),
        },
    )


@login_required
def map_view(request):
    search_text = request.GET.get("q", "").strip()
    fields = apply_location_search(scoped_fields(request.user), search_text)
    map_fields = []
    for index, field in enumerate(fields):
        latest = field.calculations.first()
        map_fields.append(
        {
            "id": field.id,
            "name": field.name,
            "location": f"{field.farmer.region}, {field.farmer.district}, {field.farmer.mahalla_mfy}".strip(", "),
            "crop": field.get_crop_type_display(),
            "planted_crop": field.planted_crop,
            "area": float(field.area_hectare),
            "last_action": field.last_agro_action,
            "season_status": field.season_status,
            "area": float(field.area_hectare),
            "lat": float(field.latitude) if field.latitude else None,
            "lng": float(field.longitude) if field.longitude else None,
            "boundary": safe_json_loads(field.boundary_geojson),
            "latest_ndvi": latest.ndvi if latest else None,
            "latest_fertilizer": latest.optimal_fertilizer if latest else None,
            "pin_left": 18 + ((index % 4) * 18),
            "pin_top": 22 + ((index % 3) * 18),
        }
        )
    zones = []
    visible_field_ids = list(fields.values_list("id", flat=True))
    zones_queryset = scoped_model(request.user, FieldZone).filter(field_id__in=visible_field_ids)
    for zone in zones_queryset:
        zones.append(
            {
                "id": zone.id,
                "field_id": zone.field_id,
                "field_name": zone.field.name,
                "name": zone.name,
                "crop": zone.get_crop_type_display(),
                "ndvi": zone.ndvi,
                "risk": zone.risk_level,
                "action": zone.get_recommended_action_display(),
                "text": zone.recommendation_text,
                "geojson": json.loads(zone.zone_geojson),
            }
        )
    return render(
        request,
        "core/map.html",
        {
            "map_fields": map_fields,
            "zones": zones,
            "fields": fields,
            "search_text": search_text,
            "result_count": fields.count(),
        },
    )


@login_required
def science_view(request):
    return render(request, "core/science.html")


@login_required
def spatial_optimizer_view(request):
    return render(request, "core/spatial_optimizer.html")


@csrf_exempt
@require_POST
@login_required
def django_spatial_optimize(request):
    try:
        payload = json.loads(request.body.decode("utf-8"))
        result = spatial_engine.spatial_optimize(
            nir_band=payload["nir_band"],
            red_band=payload["red_band"],
            soil_type=payload["soil_type"],
            crop_variety=payload["crop_variety"],
            p_crop=float(payload["p_crop"]),
            c_n=float(payload["c_n"]),
            c_fixed=float(payload.get("c_fixed", 0.0)),
        )
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        return JsonResponse({"detail": str(exc)}, status=400)

    return JsonResponse(result)


@login_required
def map_data(request):
    search_text = request.GET.get("q", "").strip()
    fields = apply_location_search(scoped_fields(request.user), search_text)
    zones = scoped_model(request.user, FieldZone).filter(field_id__in=fields.values_list("id", flat=True))
    return JsonResponse(
        {
            "fields": [
                {
                    "id": field.id,
                    "name": field.name,
                    "crop": field.get_crop_type_display(),
                    "area": float(field.area_hectare),
                    "lat": float(field.latitude) if field.latitude else None,
                    "lng": float(field.longitude) if field.longitude else None,
                    "boundary": safe_json_loads(field.boundary_geojson),
                }
                for field in fields
            ],
            "zones": [
                {
                    "id": zone.id,
                    "field_id": zone.field_id,
                    "field_name": zone.field.name,
                    "name": zone.name,
                    "crop": zone.get_crop_type_display(),
                    "ndvi": zone.ndvi,
                    "risk": zone.risk_level,
                    "action": zone.get_recommended_action_display(),
                    "text": zone.recommendation_text,
                    "geojson": json.loads(zone.zone_geojson),
                }
                for zone in zones
            ],
        }
    )


@require_POST
@login_required
def save_field_boundary(request, field_id):
    field = get_object_or_404(scoped_fields(request.user), id=field_id)
    try:
        payload = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError:
        return HttpResponseBadRequest("GeoJSON noto'g'ri")

    if payload.get("type") not in {"Feature", "FeatureCollection", "Polygon", "MultiPolygon"}:
        return HttpResponseBadRequest("Faqat GeoJSON polygon qabul qilinadi")

    field.boundary_geojson = json.dumps(payload)
    field.save(update_fields=["boundary_geojson"])
    return JsonResponse({"status": "saved", "field_id": field.id})


@login_required
def report(request, calculation_id):
    calculation = get_object_or_404(
        scoped_calculations(request.user),
        id=calculation_id,
    )
    return render(request, "core/report.html", {"calculation": calculation})


@login_required
def api_summary(request):
    fields = scoped_fields(request.user)
    calculations = scoped_calculations(request.user)
    data = {
        "product": "AgroFlux AI",
        "role": "admin" if request.user.is_staff else "farmer",
        "farmers": Farmer.objects.count() if request.user.is_staff else 1,
        "fields": fields.count(),
        "calculations": calculations.count(),
        "total_profit": calculations.aggregate(total=Sum("net_profit"))["total"] or 0,
        "soil_tests": scoped_model(request.user, SoilTest).count(),
        "irrigations": scoped_model(request.user, IrrigationLog).count(),
        "tasks": scoped_model(request.user, FarmTask).count(),
    }
    return JsonResponse(data)


@require_POST
@login_required
def api_optimize(request):
    result = optimize_fertilizer(
        nir=float(request.POST.get("nir", 0)),
        red=float(request.POST.get("red", 0)),
        crop_price=float(request.POST.get("crop_price", 850000)),
        nitrogen_cost=float(request.POST.get("nitrogen_cost", 12000)),
        crop_type=request.POST.get("crop_type", "cotton"),
    )
    return JsonResponse(result)
