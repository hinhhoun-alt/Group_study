from django.urls import path

from . import views

app_name = "farm"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("detect/", views.disease_detection, name="detection_create"),
    path("detections/", views.detection_history, name="detection_history"),
    path("detections/<int:pk>/", views.detection_detail, name="detection_detail"),
    path("chat/", views.chat, name="chat"),
    path("chat/new/", views.chat_new, name="chat_new"),
    path("sales/products/", views.product_list, name="product_list"),
    path("sales/products/add/", views.product_edit, name="product_add"),
    path("sales/products/<int:pk>/edit/", views.product_edit, name="product_edit"),
    path("sales/customers/", views.customer_list, name="customer_list"),
    path("sales/", views.sale_list, name="sale_list"),
    path("sales/add/", views.sale_create, name="sale_create"),
    path("sales/<int:pk>/", views.sale_detail, name="sale_detail"),
    path("sales/report/", views.sales_report, name="sales_report"),
    path("animals/", views.animal_list, name="animal_list"),
    path("animals/add/", views.animal_edit, name="animal_add"),
    path("animals/<int:pk>/", views.animal_detail, name="animal_detail"),
    path("animals/<int:pk>/edit/", views.animal_edit, name="animal_edit"),
    path("animals/<int:pk>/delete/", views.animal_delete, name="animal_delete"),
    path("vegetables/", views.vegetable_list, name="vegetable_list"),
    path("vegetables/add/", views.vegetable_edit, name="vegetable_add"),
    path("vegetables/<int:pk>/", views.vegetable_detail, name="vegetable_detail"),
    path("vegetables/<int:pk>/edit/", views.vegetable_edit, name="vegetable_edit"),
    path("vegetables/<int:pk>/delete/", views.vegetable_delete, name="vegetable_delete"),
    path("schedules/", views.schedule_list, name="schedule_list"),
    path("schedules/add/", views.schedule_edit, name="schedule_add"),
    path("schedules/<int:pk>/edit/", views.schedule_edit, name="schedule_edit"),
    path(
        "schedules/<int:pk>/complete/",
        views.schedule_complete,
        name="schedule_complete",
    ),
    path("notifications/", views.notifications, name="notifications"),
    path(
        "notifications/<int:pk>/read/",
        views.notification_read,
        name="notification_read",
    ),
    path("audit/", views.admin_audit_log, name="audit_log"),
]
