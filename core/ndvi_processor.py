import csv
import json
from collections import defaultdict

from .models import FieldZone, NDVISample
from .solver import calculate_ndvi, get_crop_model, optimize_fertilizer_from_ndvi


def process_ndvi_upload(upload, fields):
    """
    CSV format:
    latitude,longitude,ndvi
    yoki:
    latitude,longitude,nir,red
    """
    NDVISample.objects.filter(upload=upload).delete()
    summary = {
        "total_rows": 0,
        "matched_samples": 0,
        "fields": {},
        "errors": [],
    }

    with upload.file.open("rb") as file:
        reader = csv.DictReader(normalize_lines(file))
        for row_number, row in enumerate(reader, start=2):
            summary["total_rows"] += 1
            try:
                latitude = float(row["latitude"])
                longitude = float(row["longitude"])
                ndvi = extract_ndvi(row)
            except (KeyError, TypeError, ValueError) as exc:
                summary["errors"].append(f"{row_number}-qator o'qilmadi: {exc}")
                continue

            field = find_field_for_point(fields, latitude, longitude)
            if not field:
                continue

            risk_level, action = classify_ndvi(ndvi)
            crop_model = get_crop_model(field.crop_type)
            result = optimize_fertilizer_from_ndvi(
                ndvi=ndvi,
                crop_price=upload.crop_price or crop_model["default_price"],
                nitrogen_cost=upload.nitrogen_cost,
                crop_type=field.crop_type,
            )

            NDVISample.objects.create(
                upload=upload,
                field=field,
                latitude=latitude,
                longitude=longitude,
                ndvi=ndvi,
                risk_level=risk_level,
                recommended_action=action,
                optimal_fertilizer=result.get("optimal_sepish_miqdori_kg_ga", 0),
                expected_yield=result.get("kutilayotgan_hosil_ts_ga", 0),
                net_profit=result.get("sof_foyda_som_ga", 0),
            )
            summary["matched_samples"] += 1

    rebuild_upload_zones(upload)

    for field_id, samples in group_samples(upload).items():
        avg_ndvi = sum(sample.ndvi for sample in samples) / len(samples)
        avg_fertilizer = sum(sample.optimal_fertilizer for sample in samples) / len(samples)
        summary["fields"][str(field_id)] = {
            "samples": len(samples),
            "avg_ndvi": round(avg_ndvi, 4),
            "avg_fertilizer": round(avg_fertilizer, 2),
        }

    upload.processed = True
    upload.summary = summary
    upload.save(update_fields=["processed", "summary"])
    return summary


def normalize_lines(file):
    for line in file:
        if isinstance(line, bytes):
            yield line.decode("utf-8-sig")
        else:
            yield line


def extract_ndvi(row):
    if row.get("ndvi") not in (None, ""):
        return float(row["ndvi"])
    return calculate_ndvi(float(row["nir"]), float(row["red"]))


def classify_ndvi(ndvi):
    if ndvi < 0.4:
        return "red", "fertilize"
    if ndvi < 0.65:
        return "yellow", "irrigate"
    return "green", "healthy"


def find_field_for_point(fields, latitude, longitude):
    for field in fields:
        if field.boundary_geojson and point_in_geojson(latitude, longitude, field.boundary_geojson):
            return field

    for field in fields:
        if field.latitude and field.longitude:
            if abs(float(field.latitude) - latitude) <= 0.05 and abs(float(field.longitude) - longitude) <= 0.05:
                return field

    return None


def point_in_geojson(latitude, longitude, raw_geojson):
    geojson = json.loads(raw_geojson)
    geometry = geojson.get("geometry", geojson)
    if geometry.get("type") == "FeatureCollection":
        return any(point_in_geojson(latitude, longitude, json.dumps(feature)) for feature in geojson.get("features", []))
    if geometry.get("type") == "Feature":
        geometry = geometry["geometry"]
    if geometry.get("type") == "Polygon":
        return point_in_ring(longitude, latitude, geometry["coordinates"][0])
    if geometry.get("type") == "MultiPolygon":
        return any(point_in_ring(longitude, latitude, polygon[0]) for polygon in geometry["coordinates"])
    return False


def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        intersects = ((yi > y) != (yj > y)) and (x < ((xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi))
        if intersects:
            inside = not inside
        j = i
    return inside


def group_samples(upload):
    grouped = defaultdict(list)
    for sample in upload.samples.select_related("field"):
        grouped[sample.field_id].append(sample)
    return grouped


def rebuild_upload_zones(upload):
    FieldZone.objects.filter(name__startswith=f"NDVI {upload.id}").delete()
    for field_id, samples in group_samples(upload).items():
        by_risk = defaultdict(list)
        for sample in samples:
            by_risk[sample.risk_level].append(sample)

        for risk_level, risk_samples in by_risk.items():
            field = risk_samples[0].field
            avg_ndvi = sum(sample.ndvi for sample in risk_samples) / len(risk_samples)
            action = risk_samples[0].recommended_action
            polygon = bbox_geojson(risk_samples)
            FieldZone.objects.create(
                field=field,
                name=f"NDVI {upload.id} - {risk_label(risk_level)}",
                crop_type=field.crop_type,
                ndvi=round(avg_ndvi, 4),
                risk_level=risk_level,
                recommended_action=action,
                recommendation_text=build_zone_text(risk_level, avg_ndvi),
                zone_geojson=json.dumps(polygon),
            )


def bbox_geojson(samples):
    min_lat = min(sample.latitude for sample in samples) - 0.0004
    max_lat = max(sample.latitude for sample in samples) + 0.0004
    min_lng = min(sample.longitude for sample in samples) - 0.0004
    max_lng = max(sample.longitude for sample in samples) + 0.0004
    return {
        "type": "Feature",
        "geometry": {
            "type": "Polygon",
            "coordinates": [[
                [min_lng, min_lat],
                [max_lng, min_lat],
                [max_lng, max_lat],
                [min_lng, max_lat],
                [min_lng, min_lat],
            ]],
        },
        "properties": {"source": "AgroFlux AI NDVI upload"},
    }


def risk_label(risk_level):
    return {"red": "qizil zona", "yellow": "sariq zona", "green": "yashil zona"}[risk_level]


def build_zone_text(risk_level, avg_ndvi):
    if risk_level == "red":
        return f"O'rtacha NDVI {avg_ndvi:.2f}. Azot stressi yuqori, o'g'it berish tavsiya qilinadi."
    if risk_level == "yellow":
        return f"O'rtacha NDVI {avg_ndvi:.2f}. Namlik yoki oziqa stressi bo'lishi mumkin, sug'orish va qayta monitoring kerak."
    return f"O'rtacha NDVI {avg_ndvi:.2f}. Holat yaxshi, ortiqcha o'g'it bermaslik tavsiya qilinadi."
