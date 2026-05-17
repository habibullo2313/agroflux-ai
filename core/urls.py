from django.urls import path

from . import views


urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("farmers/new/", views.farmer_create, name="farmer_create"),
    path("registry/import/", views.registry_import, name="registry_import"),
    path("registry/list/", views.registry_list, name="registry_list"),
    path("registry/source/", views.registry_source_create, name="registry_source_create"),
    path("fields/new/", views.field_create, name="field_create"),
    path("fields/<int:field_id>/", views.field_detail, name="field_detail"),
    path("fields/<int:field_id>/boundary/", views.save_field_boundary, name="save_field_boundary"),
    path("map/", views.map_view, name="map"),
    path("science/", views.science_view, name="science"),
    path("spatial/", views.spatial_optimizer_view, name="spatial_optimizer"),
    path("api/map-data/", views.map_data, name="map_data"),
    path("soil-tests/new/", views.soil_test_create, name="soil_test_create"),
    path("irrigations/new/", views.irrigation_create, name="irrigation_create"),
    path("expenses/new/", views.expense_create, name="expense_create"),
    path("tasks/new/", views.task_create, name="task_create"),
    path("ndvi/upload/", views.ndvi_upload_create, name="ndvi_upload_create"),
    path("ndvi/uploads/<int:upload_id>/", views.ndvi_upload_detail, name="ndvi_upload_detail"),
    path("reports/<int:calculation_id>/", views.report, name="report"),
    path("api/summary/", views.api_summary, name="api_summary"),
    path("api/optimize/", views.api_optimize, name="api_optimize"),
    path("api/v1/spatial-optimize/", views.django_spatial_optimize, name="django_spatial_optimize"),
]
