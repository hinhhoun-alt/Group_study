from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Species(models.Model):
    name_en = models.CharField(max_length=80)
    name_km = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en


class Animal(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        SOLD = "sold", "Sold"
        DECEASED = "deceased", "Deceased"

    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        MIXED = "mixed", "Mixed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="animals",
    )
    species = models.ForeignKey(Species, on_delete=models.PROTECT)
    name_or_tag = models.CharField(max_length=80)
    breed = models.CharField(max_length=80, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices)
    age_months = models.PositiveIntegerField(default=0)
    quantity = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.ACTIVE,
    )
    feeding_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name_or_tag


class AnimalHealthRecord(models.Model):
    class RecordType(models.TextChoices):
        ILLNESS = "illness", "Illness"
        VACCINATION = "vaccination", "Vaccination"
        CHECKUP = "checkup", "Checkup"

    animal = models.ForeignKey(
        Animal,
        on_delete=models.CASCADE,
        related_name="health_records",
    )
    record_type = models.CharField(max_length=20, choices=RecordType.choices)
    description = models.TextField()
    record_date = models.DateField()
    next_due_date = models.DateField(blank=True, null=True)
    outcome = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-record_date", "-created_at"]

    def clean(self):
        if (
            self.next_due_date
            and self.record_date
            and self.next_due_date < self.record_date
        ):
            raise ValidationError({
                "next_due_date": "Next due date cannot precede the record date."
            })


class VegetableCategory(models.Model):
    name_en = models.CharField(max_length=80)
    name_km = models.CharField(max_length=80, blank=True)

    class Meta:
        ordering = ["name_en"]
        verbose_name_plural = "vegetable categories"

    def __str__(self):
        return self.name_en


class VegetableType(models.Model):
    name_en = models.CharField(max_length=100, unique=True)
    name_km = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en


class Vegetable(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="vegetables",
    )
    category = models.ForeignKey(VegetableCategory, on_delete=models.PROTECT)
    name = models.ForeignKey(
        VegetableType,
        on_delete=models.PROTECT,
        related_name="vegetables",
    )
    plot_name = models.CharField(max_length=80, blank=True)
    area_sqm = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name.name_en


class CropRecord(models.Model):
    class GrowthStage(models.TextChoices):
        SEED = "seed", "Seed"
        SEEDLING = "seedling", "Seedling"
        VEGETATIVE = "vegetative", "Vegetative"
        FLOWERING = "flowering", "Flowering"
        FRUITING = "fruiting", "Fruiting"
        HARVESTED = "harvested", "Harvested"

    class HealthStatus(models.TextChoices):
        HEALTHY = "healthy", "Healthy"
        AT_RISK = "at_risk", "At risk"
        DISEASED = "diseased", "Diseased"

    vegetable = models.ForeignKey(
        Vegetable,
        on_delete=models.CASCADE,
        related_name="crop_records",
    )
    planting_date = models.DateField()
    expected_harvest_date = models.DateField()
    actual_harvest_date = models.DateField(blank=True, null=True)
    growth_stage = models.CharField(
        max_length=20,
        choices=GrowthStage.choices,
        default=GrowthStage.SEED,
    )
    quantity_planted = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0,
    )
    quantity_harvested = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        blank=True,
        null=True,
    )
    health_status = models.CharField(
        max_length=20,
        choices=HealthStatus.choices,
        default=HealthStatus.HEALTHY,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-planting_date"]

    def clean(self):
        if self.expected_harvest_date < self.planting_date:
            raise ValidationError({
                "expected_harvest_date":
                    "Expected harvest cannot precede planting."
            })
        if (
            self.actual_harvest_date
            and self.actual_harvest_date < self.planting_date
        ):
            raise ValidationError({
                "actual_harvest_date":
                    "Actual harvest cannot precede planting."
            })


class FarmingSchedule(models.Model):
    class ActivityType(models.TextChoices):
        FEEDING = "feeding", "Feeding"
        WATERING = "watering", "Watering"
        FERTILIZING = "fertilizing", "Fertilizing"
        VACCINATION = "vaccination", "Vaccination"
        HARVEST = "harvest", "Harvest"

    class Recurrence(models.TextChoices):
        NONE = "none", "None"
        DAILY = "daily", "Daily"
        WEEKLY = "weekly", "Weekly"
        MONTHLY = "monthly", "Monthly"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        DONE = "done", "Done"
        OVERDUE = "overdue", "Overdue"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="farming_schedules",
    )
    animal = models.ForeignKey(
        Animal,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="schedules",
    )
    crop = models.ForeignKey(
        CropRecord,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="schedules",
    )
    activity_type = models.CharField(max_length=20, choices=ActivityType.choices)
    title = models.CharField(max_length=150)
    due_datetime = models.DateTimeField()
    recurrence = models.CharField(
        max_length=20,
        choices=Recurrence.choices,
        default=Recurrence.NONE,
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    class Meta:
        ordering = ["due_datetime"]

    def clean(self):
        if self.animal_id and self.crop_id:
            raise ValidationError("A schedule can refer to an animal or crop, not both.")


class Product(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="products",
    )
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=50)
    unit = models.CharField(max_length=20)
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    stock_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Customer(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="customers",
    )
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True)
    address = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Sale(models.Model):
    class PaymentStatus(models.TextChoices):
        PAID = "paid", "Paid"
        PARTIAL = "partial", "Partial"
        UNPAID = "unpaid", "Unpaid"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sales",
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="sales",
    )
    sale_date = models.DateTimeField()
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        default=0,
    )
    payment_status = models.CharField(
        max_length=10,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PAID,
    )

    class Meta:
        ordering = ["-sale_date"]

    def __str__(self):
        return f"Sale {self.pk}"


class SaleDetail(models.Model):
    sale = models.ForeignKey(
        Sale,
        on_delete=models.CASCADE,
        related_name="details",
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT)
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    subtotal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )


class Expense(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="expenses",
    )
    description = models.CharField(max_length=150)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    expense_date = models.DateField()


class Disease(models.Model):
    class TargetType(models.TextChoices):
        ANIMAL = "animal", "Animal"
        VEGETABLE = "vegetable", "Vegetable"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    name_en = models.CharField(max_length=120)
    name_km = models.CharField(max_length=120, blank=True)
    target_type = models.CharField(max_length=10, choices=TargetType.choices)
    symptoms = models.TextField(blank=True)
    causes = models.TextField(blank=True)
    prevention = models.TextField(blank=True)
    severity = models.CharField(
        max_length=10,
        choices=Severity.choices,
        default=Severity.LOW,
    )
    needs_expert = models.BooleanField(default=False)

    class Meta:
        ordering = ["name_en"]

    def __str__(self):
        return self.name_en


class Treatment(models.Model):
    disease = models.ForeignKey(
        Disease,
        on_delete=models.CASCADE,
        related_name="treatments",
    )
    animal = models.ForeignKey(
        Animal,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="treatments",
    )
    crop = models.ForeignKey(
        CropRecord,
        on_delete=models.CASCADE,
        blank=True,
        null=True,
        related_name="treatments",
    )
    treatment_name = models.CharField(max_length=150)
    guidance = models.TextField(help_text="General guidance only")
    applied_date = models.DateField(blank=True, null=True)
    administered_by = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ["-applied_date"]


class AIDetectionHistory(models.Model):
    class Feedback(models.TextChoices):
        CORRECT = "correct", "Correct"
        INCORRECT = "incorrect", "Incorrect"
        UNSURE = "unsure", "Unsure"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="ai_detections",
    )
    target_type = models.CharField(max_length=10)
    animal = models.ForeignKey(
        Animal,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="detections",
    )
    crop = models.ForeignKey(
        CropRecord,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="detections",
    )
    disease = models.ForeignKey(
        Disease,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="detections",
    )
    image = models.ImageField(upload_to="disease-detections/%Y/%m/")
    confidence = models.DecimalField(max_digits=5, decimal_places=2)
    top_results_json = models.JSONField(default=list)
    model_version = models.CharField(max_length=30)
    expert_warning = models.BooleanField(default=False)
    user_feedback = models.CharField(
        max_length=15,
        choices=Feedback.choices,
        blank=True,
    )
    detected_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-detected_at"]


class ChatSession(models.Model):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="chat_sessions",
    )
    language = models.CharField(max_length=5, default="en")
    title = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]


class ChatMessage(models.Model):
    class Role(models.TextChoices):
        USER = "user", "User"
        ASSISTANT = "assistant", "Assistant"

    session = models.ForeignKey(
        ChatSession,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    role = models.CharField(max_length=10, choices=Role.choices)
    message = models.TextField()
    language = models.CharField(max_length=5, default="en")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class Notification(models.Model):
    class Type(models.TextChoices):
        SCHEDULE = "schedule", "Schedule"
        VACCINATION = "vaccination", "Vaccination"
        DISEASE = "disease", "Disease"
        SYSTEM = "system", "System"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=20,
        choices=Type.choices,
        default=Type.SYSTEM,
    )
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class AuditLog(models.Model):
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=80)
    entity = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=64, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.CharField(max_length=255, blank=True)
    detail = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Audit log entries are append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Audit log entries cannot be deleted.")
