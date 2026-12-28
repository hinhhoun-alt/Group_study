from django.contrib import admin

from .models import (
    Animal,
    AnimalHealthRecord,
    CropRecord,
    FarmingSchedule,
    Customer,
    Expense,
    Product,
    Sale,
    SaleDetail,
    Species,
    Vegetable,
    VegetableCategory,
    VegetableType,
    Disease,
    Treatment,
    AIDetectionHistory,
    ChatSession,
    ChatMessage,
    Notification,
    AuditLog,
)


@admin.register(Species)
class SpeciesAdmin(admin.ModelAdmin):
    search_fields = ("name_en", "name_km")


@admin.register(VegetableCategory)
class VegetableCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name_en", "name_km")


@admin.register(VegetableType)
class VegetableTypeAdmin(admin.ModelAdmin):
    search_fields = ("name_en", "name_km")


@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = ("name_or_tag", "owner", "species", "status", "quantity")
    list_filter = ("status", "species")
    search_fields = ("name_or_tag", "breed")


@admin.register(AnimalHealthRecord)
class AnimalHealthRecordAdmin(admin.ModelAdmin):
    list_filter = ("record_type", "record_date")


@admin.register(Vegetable)
class VegetableAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "category", "plot_name", "area_sqm")
    search_fields = ("name__name_en", "plot_name")


@admin.register(CropRecord)
class CropRecordAdmin(admin.ModelAdmin):
    list_filter = ("growth_stage", "health_status")


@admin.register(FarmingSchedule)
class FarmingScheduleAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "activity_type", "due_datetime", "status")
    list_filter = ("activity_type", "status")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "category", "unit_price", "stock_quantity")
    search_fields = ("name", "category")


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    search_fields = ("name", "phone")


class SaleDetailInline(admin.TabularInline):
    model = SaleDetail
    extra = 0


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("pk", "owner", "customer", "sale_date", "total_amount", "payment_status")
    list_filter = ("payment_status", "sale_date")
    inlines = [SaleDetailInline]


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("description", "owner", "amount", "expense_date")


@admin.register(Disease)
class DiseaseAdmin(admin.ModelAdmin):
    list_display = ("name_en", "target_type", "severity", "needs_expert")
    list_filter = ("target_type", "severity", "needs_expert")
    search_fields = ("name_en", "name_km")


@admin.register(Treatment)
class TreatmentAdmin(admin.ModelAdmin):
    list_display = ("treatment_name", "disease", "applied_date", "administered_by")
    search_fields = ("treatment_name", "guidance")


@admin.register(AIDetectionHistory)
class AIDetectionHistoryAdmin(admin.ModelAdmin):
    list_display = ("pk", "owner", "target_type", "confidence", "expert_warning", "detected_at")
    list_filter = ("target_type", "expert_warning", "user_feedback")


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ("pk", "owner", "language", "title", "updated_at")
    list_filter = ("language",)


@admin.register(ChatMessage)
class ChatMessageAdmin(admin.ModelAdmin):
    list_display = ("pk", "session", "role", "language", "created_at")
    list_filter = ("role", "language")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("owner", "notification_type", "message", "is_read", "created_at")
    list_filter = ("notification_type", "is_read")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "actor", "action", "entity", "entity_id", "ip_address")
    list_filter = ("action", "entity", "created_at")
    search_fields = ("action", "entity", "entity_id")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
