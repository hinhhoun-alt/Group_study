from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.forms import formset_factory
from django.views.decorators.http import require_POST
from django.utils import timezone
from decimal import Decimal
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
import json
import csv
from django.http import HttpResponse
from django.conf import settings
from .ai_service import build_ai_result, call_model_service, validate_image

from .forms import (
    AnimalForm,
    AnimalHealthRecordForm,
    CropRecordForm,
    FarmingScheduleForm,
    VegetableForm,
    ProductForm,
    CustomerForm,
    SaleForm,
    SaleItemForm,
    StoreCartItemForm,
    StorefrontCheckoutForm,
    ExpenseForm,
    DiseaseDetectionForm,
)
from .models import (
    Animal,
    AnimalHealthRecord,
    CropRecord,
    FarmingSchedule,
    Vegetable,
    Product,
    Customer,
    Sale,
    SaleDetail,
    Expense,
    Disease,
    AIDetectionHistory,
    ChatSession,
    ChatMessage,
    Notification,
    AuditLog,
)
from .chat_service import (
    call_chat_service,
    is_farming_question,
    local_fallback,
)
from .audit import write_audit


STORE_CATEGORY_FILTERS = {
    "vegetables": "vegetable",
    "fruits": "fruit",
    "meals": "meal",
}


@login_required
def animal_list(request):
    animals = Animal.objects.filter(owner=request.user)
    return render(request, "farm/animal_list.html", {"animals": animals})


@login_required
def animal_edit(request, pk=None):
    animal = get_object_or_404(Animal, pk=pk, owner=request.user) if pk else None
    if request.method == "POST":
        form = AnimalForm(request.POST, instance=animal)
        if form.is_valid():
            animal = form.save(commit=False)
            animal.owner = request.user
            animal.save()
            messages.success(request, "Animal record saved.")
            return redirect("farm:animal_detail", pk=animal.pk)
    else:
        form = AnimalForm(instance=animal)
    return render(request, "farm/animal_form.html", {"form": form, "animal": animal})


@login_required
def animal_detail(request, pk):
    animal = get_object_or_404(Animal, pk=pk, owner=request.user)
    if request.method == "POST":
        form = AnimalHealthRecordForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.animal = animal
            record.save()
            messages.success(request, "Health record added.")
            return redirect("farm:animal_detail", pk=animal.pk)
    else:
        form = AnimalHealthRecordForm()
    return render(
        request,
        "farm/animal_detail.html",
        {"animal": animal, "form": form},
    )


@login_required
def animal_delete(request, pk):
    animal = get_object_or_404(Animal, pk=pk, owner=request.user)
    if request.method == "POST":
        animal.delete()
        write_audit(request, "delete", "animal", pk)
        messages.success(request, "Animal record deleted.")
        return redirect("farm:animal_list")
    return render(request, "farm/confirm_delete.html", {"object": animal})


@login_required
def vegetable_list(request):
    vegetables = Vegetable.objects.filter(owner=request.user)
    return render(request, "farm/vegetable_list.html", {"vegetables": vegetables})


@login_required
def vegetable_edit(request, pk=None):
    vegetable = (
        get_object_or_404(Vegetable, pk=pk, owner=request.user) if pk else None
    )
    if request.method == "POST":
        form = VegetableForm(request.POST, instance=vegetable)
        if form.is_valid():
            vegetable = form.save(commit=False)
            vegetable.owner = request.user
            vegetable.save()
            messages.success(request, "Vegetable record saved.")
            return redirect("farm:vegetable_detail", pk=vegetable.pk)
    else:
        form = VegetableForm(instance=vegetable)
    return render(
        request,
        "farm/vegetable_form.html",
        {"form": form, "vegetable": vegetable},
    )


@login_required
def vegetable_detail(request, pk):
    vegetable = get_object_or_404(Vegetable, pk=pk, owner=request.user)
    if request.method == "POST":
        form = CropRecordForm(request.POST, owner=request.user)
        if form.is_valid():
            crop = form.save(commit=False)
            crop.vegetable = vegetable
            crop.save()
            messages.success(request, "Crop record added.")
            return redirect("farm:vegetable_detail", pk=vegetable.pk)
    else:
        form = CropRecordForm(owner=request.user)
    return render(
        request,
        "farm/vegetable_detail.html",
        {"vegetable": vegetable, "form": form},
    )


@login_required
def vegetable_delete(request, pk):
    vegetable = get_object_or_404(Vegetable, pk=pk, owner=request.user)
    if request.method == "POST":
        vegetable.delete()
        messages.success(request, "Vegetable record deleted.")
        return redirect("farm:vegetable_list")
    return render(request, "farm/confirm_delete.html", {"object": vegetable})


@login_required
def schedule_list(request):
    schedules = FarmingSchedule.objects.filter(owner=request.user)
    _mark_overdue_schedules(schedules)
    return render(request, "farm/schedule_list.html", {"schedules": schedules})


def _mark_overdue_schedules(schedules, now=None):
    schedules.filter(
        status=FarmingSchedule.Status.PENDING,
        due_datetime__lt=now or timezone.now(),
    ).update(status=FarmingSchedule.Status.OVERDUE)


@login_required
def schedule_edit(request, pk=None):
    schedule = (
        get_object_or_404(FarmingSchedule, pk=pk, owner=request.user) if pk else None
    )
    if request.method == "POST":
        form = FarmingScheduleForm(request.POST, instance=schedule, owner=request.user)
        if form.is_valid():
            schedule = form.save(commit=False)
            schedule.owner = request.user
            schedule.save()
            messages.success(request, "Schedule saved.")
            return redirect("farm:schedule_list")
    else:
        form = FarmingScheduleForm(instance=schedule, owner=request.user)
    return render(request, "farm/schedule_form.html", {"form": form})


@login_required
@require_POST
def schedule_complete(request, pk):
    schedule = get_object_or_404(
        FarmingSchedule,
        pk=pk,
        owner=request.user,
    )
    if schedule.status != FarmingSchedule.Status.DONE:
        schedule.status = FarmingSchedule.Status.DONE
        schedule.save(update_fields=["status"])
        messages.success(request, "Schedule marked as done.")
    return redirect("farm:schedule_list")


@login_required
def product_list(request):
    products = Product.objects.filter(owner=request.user)
    return render(request, "farm/product_list.html", {"products": products})


@login_required
def product_edit(request, pk=None):
    product = get_object_or_404(Product, pk=pk, owner=request.user) if pk else None
    if request.method == "POST":
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            product = form.save(commit=False)
            product.owner = request.user
            product.save()
            messages.success(request, "Product saved.")
            return redirect("farm:product_list")
    else:
        form = ProductForm(instance=product)
    return render(request, "farm/product_form.html", {"form": form, "product": product})


def _available_store_products():
    return Product.objects.filter(
        Q(category__icontains="vegetable")
        | Q(category__icontains="fruit")
        | Q(category__icontains="meal"),
        stock_quantity__gt=0,
        owner__is_active=True,
    )


def storefront(request):
    products = _available_store_products().select_related("owner")
    search = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip().lower()
    category_term = STORE_CATEGORY_FILTERS.get(category)
    if search:
        products = products.filter(
            Q(name__icontains=search)
            | Q(category__icontains=search)
            | Q(owner__full_name__icontains=search)
            | Q(owner__username__icontains=search)
        )
    if category_term:
        products = products.filter(category__icontains=category_term)
    else:
        category = ""
    return render(
        request,
        "farm/storefront.html",
        {
            "products": products,
            "shop_categories": (
                ("vegetables", "Vegetables"),
                ("fruits", "Fruits"),
                ("meals", "Meals"),
            ),
            "search": search,
            "selected_category": category,
        },
    )


@require_POST
def store_cart_add(request, pk):
    product = get_object_or_404(
        _available_store_products().select_related("owner"),
        pk=pk,
    )
    form = StoreCartItemForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Enter a valid quantity.")
        return redirect("storefront")

    quantity = form.cleaned_data["quantity"]
    cart = request.session.get("store_cart", {})
    product_key = str(product.pk)
    cart_quantity = Decimal(str(cart.get(product_key, "0")))
    if cart_quantity + quantity > product.stock_quantity:
        messages.error(
            request,
            f"Only {product.stock_quantity} {product.unit} of "
            f"{product.name} are available.",
        )
        return redirect("storefront")
    cart[product_key] = str(cart_quantity + quantity)
    request.session["store_cart"] = cart
    messages.success(request, f"{product.name} added to your cart.")
    return redirect("storefront")


def store_cart(request):
    cart = request.session.get("store_cart", {})
    product_ids = [int(pk) for pk in cart if str(pk).isdigit()]
    products = _available_store_products().filter(
        pk__in=product_ids,
    ).select_related("owner")
    groups_by_owner = {}
    valid_cart = {}
    for product in products:
        product_key = str(product.pk)
        quantity = Decimal(str(cart[product_key]))
        if quantity <= 0 or quantity > product.stock_quantity:
            quantity = min(max(quantity, Decimal("0")), product.stock_quantity)
        if quantity <= 0:
            continue
        valid_cart[product_key] = str(quantity)
        group = groups_by_owner.setdefault(
            product.owner_id,
            {"owner": product.owner, "items": [], "total": Decimal("0")},
        )
        subtotal = product.unit_price * quantity
        group["items"].append({
            "product": product,
            "quantity": quantity,
            "subtotal": subtotal,
        })
        group["total"] += subtotal
    if valid_cart != cart:
        request.session["store_cart"] = valid_cart
    return render(
        request,
        "farm/store_cart.html",
        {"seller_groups": list(groups_by_owner.values())},
    )


@require_POST
def store_cart_update(request, pk):
    product = get_object_or_404(
        _available_store_products().select_related("owner"),
        pk=pk,
    )
    cart = request.session.get("store_cart", {})
    product_key = str(product.pk)
    if product_key not in cart:
        return redirect("store_cart")
    form = StoreCartItemForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Enter a valid quantity.")
    elif form.cleaned_data["quantity"] > product.stock_quantity:
        messages.error(
            request,
            f"Only {product.stock_quantity} {product.unit} of "
            f"{product.name} are available.",
        )
    else:
        cart[product_key] = str(form.cleaned_data["quantity"])
        request.session["store_cart"] = cart
        messages.success(request, "Cart updated.")
    return redirect("store_cart")


@require_POST
def store_cart_remove(request, pk):
    cart = request.session.get("store_cart", {})
    cart.pop(str(pk), None)
    request.session["store_cart"] = cart
    return redirect("store_cart")


@transaction.atomic
def storefront_checkout(request, owner_id):
    cart = request.session.get("store_cart", {})
    owner_product_ids = [
        int(pk) for pk in cart if str(pk).isdigit()
    ]
    products_in_cart = _available_store_products().filter(
        pk__in=owner_product_ids,
        owner_id=owner_id,
    )
    if not products_in_cart.exists():
        messages.error(request, "There are no items for this farm in your cart.")
        return redirect("store_cart")

    if request.method == "POST":
        form = StorefrontCheckoutForm(request.POST)
        if form.is_valid():
            products = list(
                _available_store_products()
                .select_for_update()
                .filter(
                    pk__in=owner_product_ids,
                    owner_id=owner_id,
                )
                .order_by("pk")
            )
            items = []
            for product in products:
                quantity = Decimal(str(cart[str(product.pk)]))
                if quantity > product.stock_quantity:
                    messages.error(
                        request,
                        f"Only {product.stock_quantity} {product.unit} of "
                        f"{product.name} are available. Review your cart.",
                    )
                    return redirect("store_cart")
                if quantity > 0:
                    items.append((product, quantity))
            if not items:
                messages.error(request, "Your cart has no available items.")
                return redirect("store_cart")

            owner = items[0][0].owner
            customer, _ = Customer.objects.get_or_create(
                owner=owner,
                name=form.cleaned_data["name"],
                phone=form.cleaned_data["phone"],
                address=form.cleaned_data["address"],
            )
            sale = Sale.objects.create(
                owner=owner,
                customer=customer,
                sale_date=timezone.now(),
                payment_status=Sale.PaymentStatus.UNPAID,
            )
            total = Decimal("0")
            for product, quantity in items:
                subtotal = product.unit_price * quantity
                SaleDetail.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    unit_price=product.unit_price,
                    subtotal=subtotal,
                )
                product.stock_quantity -= quantity
                product.save(update_fields=["stock_quantity"])
                total += subtotal
            sale.total_amount = total
            sale.save(update_fields=["total_amount"])
            Notification.objects.create(
                owner=owner,
                notification_type=Notification.Type.SYSTEM,
                message=f"New storefront order #{sale.pk} from "
                f"{customer.name} ({total}).",
                link=reverse("farm:sale_detail", args=[sale.pk]),
            )
            write_audit(
                request,
                "create",
                "storefront_order",
                sale.pk,
                {"total_amount": str(total), "item_count": len(items)},
            )
            for product, _ in items:
                cart.pop(str(product.pk), None)
            request.session["store_cart"] = cart
            messages.success(
                request,
                f"Order #{sale.pk} sent to "
                f"{owner.full_name or owner.username}. The farmer will contact "
                "you to arrange payment and delivery.",
            )
            return redirect("storefront")
    else:
        form = StorefrontCheckoutForm()

    products = [
        {
            "product": product,
            "quantity": Decimal(str(cart[str(product.pk)])),
            "subtotal": product.unit_price * Decimal(str(cart[str(product.pk)])),
        }
        for product in products_in_cart.select_related("owner").order_by("pk")
    ]
    owner = products[0]["product"].owner
    total = sum(
        (
            item["product"].unit_price * item["quantity"]
            for item in products
        ),
        Decimal("0"),
    )
    return render(
        request,
        "farm/store_checkout.html",
        {"form": form, "products": products, "owner": owner, "total": total},
    )


@login_required
def customer_list(request):
    customers = Customer.objects.filter(owner=request.user)
    if request.method == "POST":
        form = CustomerForm(request.POST)
        if form.is_valid():
            customer = form.save(commit=False)
            customer.owner = request.user
            customer.save()
            messages.success(request, "Customer saved.")
            return redirect("farm:customer_list")
    else:
        form = CustomerForm()
    return render(
        request,
        "farm/customer_list.html",
        {"customers": customers, "form": form},
    )


@login_required
@transaction.atomic
def sale_create(request):
    SaleItemFormSet = formset_factory(SaleItemForm, extra=2, min_num=1, validate_min=True)
    if request.method == "POST":
        sale_form = SaleForm(request.POST, owner=request.user)
        item_formset = SaleItemFormSet(
            request.POST,
            prefix="items",
            form_kwargs={"owner": request.user},
        )
        if sale_form.is_valid() and item_formset.is_valid():
            sale = sale_form.save(commit=False)
            sale.owner = request.user
            if not sale.sale_date:
                sale.sale_date = timezone.now()

            quantities_by_product = {}
            for item_form in item_formset:
                if not item_form.cleaned_data:
                    continue
                product = item_form.cleaned_data["product"]
                quantity = item_form.cleaned_data["quantity"]
                quantities_by_product[product.pk] = (
                    quantities_by_product.get(product.pk, Decimal("0")) + quantity
                )

            items = []
            for product_id, quantity in quantities_by_product.items():
                locked_product = Product.objects.select_for_update().get(
                    pk=product_id,
                    owner=request.user,
                )
                if quantity > locked_product.stock_quantity:
                    item_form.add_error(
                        "quantity",
                        f"Only {locked_product.stock_quantity} {locked_product.unit} available.",
                    )
                    return render(
                        request,
                        "farm/sale_form.html",
                        {"sale_form": sale_form, "item_formset": item_formset},
                    )
                items.append((locked_product, quantity))

            if not items:
                item_formset._non_form_errors.append(
                    "At least one sale item is required."
                )
                return render(
                    request,
                    "farm/sale_form.html",
                    {"sale_form": sale_form, "item_formset": item_formset},
                )

            sale.save()
            total = Decimal("0")
            for product, quantity in items:
                subtotal = product.unit_price * quantity
                SaleDetail.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    unit_price=product.unit_price,
                    subtotal=subtotal,
                )
                product.stock_quantity -= quantity
                product.save(update_fields=["stock_quantity"])
                total += subtotal
            sale.total_amount = total
            sale.save(update_fields=["total_amount"])
            write_audit(
                request,
                "create",
                "sale",
                sale.pk,
                {"total_amount": str(total), "item_count": len(items)},
            )
            messages.success(request, "Sale recorded and stock updated.")
            return redirect("farm:sale_detail", pk=sale.pk)
    else:
        sale_form = SaleForm(owner=request.user)
        sale_form.initial["sale_date"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        item_formset = SaleItemFormSet(
            prefix="items",
            form_kwargs={"owner": request.user},
        )
    return render(
        request,
        "farm/sale_form.html",
        {"sale_form": sale_form, "item_formset": item_formset},
    )


@login_required
def sale_list(request):
    sales = Sale.objects.filter(owner=request.user).prefetch_related("details")
    return render(request, "farm/sale_list.html", {"sales": sales})


@login_required
def sale_detail(request, pk):
    sale = get_object_or_404(
        Sale.objects.prefetch_related("details__product"),
        pk=pk,
        owner=request.user,
    )
    return render(request, "farm/sale_detail.html", {"sale": sale})


@login_required
def sales_report(request):
    sales = Sale.objects.filter(owner=request.user)
    expenses = Expense.objects.filter(owner=request.user)
    if request.GET.get("format") == "csv":
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="smartfarm-sales.csv"'
        writer = csv.writer(response)
        writer.writerow(["Sale ID", "Date", "Customer", "Status", "Total"])
        for sale in sales.select_related("customer"):
            writer.writerow([
                sale.pk,
                timezone.localtime(sale.sale_date).strftime("%Y-%m-%d"),
                sale.customer.name if sale.customer else "Walk-in",
                sale.get_payment_status_display(),
                sale.total_amount,
            ])
        return response
    revenue = sales.aggregate(total=Sum("total_amount"))["total"] or Decimal("0")
    costs = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    if request.method == "POST":
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.owner = request.user
            expense.save()
            messages.success(request, "Expense recorded.")
            return redirect("farm:sales_report")
    else:
        form = ExpenseForm()
    return render(
        request,
        "farm/sales_report.html",
        {
            "sales": sales,
            "expenses": expenses,
            "revenue": revenue,
            "costs": costs,
            "profit": revenue - costs,
            "form": form,
        },
    )


@login_required
def dashboard(request):
    now = timezone.now()

    schedules = FarmingSchedule.objects.filter(owner=request.user)
    _mark_overdue_schedules(schedules, now)

    animals = Animal.objects.filter(owner=request.user)
    vegetables = Vegetable.objects.filter(owner=request.user)
    crop_records = CropRecord.objects.filter(vegetable__owner=request.user)
    sales = Sale.objects.filter(owner=request.user)
    sale_details = SaleDetail.objects.filter(sale__owner=request.user)

    total_animals = animals.aggregate(total=Sum("quantity"))["total"] or 0
    vegetable_types = vegetables.count()
    crop_quantity = (
        crop_records.aggregate(total=Sum("quantity_harvested"))["total"]
        or Decimal("0")
    )
    disease_alerts = crop_records.filter(
        health_status=CropRecord.HealthStatus.DISEASED
    ).count()
    upcoming = schedules.exclude(status=FarmingSchedule.Status.DONE).order_by(
        "due_datetime"
    )[:6]
    overdue_count = schedules.filter(status=FarmingSchedule.Status.OVERDUE).count()
    revenue = (
        sales.aggregate(total=Sum("total_amount"))["total"] or Decimal("0")
    )
    products_sold = (
        sale_details.aggregate(total=Sum("quantity"))["total"] or Decimal("0")
    )

    month_labels = []
    month_values = []
    for offset in range(5, -1, -1):
        month = (now.replace(day=1) - timezone.timedelta(days=31 * offset)).replace(day=1)
        month_end = month.replace(day=28) + timezone.timedelta(days=4)
        month_end = month_end.replace(day=1)
        month_revenue = (
            sales.filter(
                sale_date__gte=month,
                sale_date__lt=month_end,
            ).aggregate(total=Sum("total_amount"))["total"]
            or Decimal("0")
        )
        month_labels.append(month.strftime("%b"))
        month_values.append(float(month_revenue))

    top_products = (
        sale_details.values("product__name")
        .annotate(total=Sum("quantity"))
        .order_by("-total")[:5]
    )
    category_sales = (
        sale_details.values("product__category")
        .annotate(total=Sum("subtotal"))
        .order_by("-total")[:5]
    )

    return render(
        request,
        "farm/dashboard.html",
        {
            "total_animals": total_animals,
            "vegetable_types": vegetable_types,
            "crop_quantity": crop_quantity,
            "disease_alerts": disease_alerts,
            "overdue_count": overdue_count,
            "products_sold": products_sold,
            "revenue": revenue,
            "upcoming": upcoming,
            "month_labels": json.dumps(month_labels),
            "month_values": json.dumps(month_values),
            "top_product_labels": json.dumps(
                [row["product__name"] for row in top_products]
            ),
            "top_product_values": json.dumps(
                [float(row["total"]) for row in top_products]
            ),
            "category_labels": json.dumps(
                [row["product__category"] for row in category_sales]
            ),
            "category_values": json.dumps(
                [float(row["total"]) for row in category_sales]
            ),
        },
    )


@login_required
def disease_detection(request):
    if request.method == "POST":
        form = DiseaseDetectionForm(request.POST, request.FILES, owner=request.user)
        if form.is_valid():
            image = form.cleaned_data["image"]
            try:
                validate_image(image)
            except ValueError as exc:
                form.add_error("image", str(exc))
                return render(
                    request,
                    "farm/disease_detection.html",
                    {"form": form},
                )

            try:
                payload = call_model_service(image)
                confidence = Decimal(str(payload.get("confidence", 0)))
                disease_id = payload.get("disease_id")
                disease = None
                if disease_id:
                    disease = Disease.objects.filter(
                        pk=disease_id,
                        target_type=form.cleaned_data["target_type"],
                    ).first()
                result = build_ai_result(
                    form.cleaned_data["target_type"],
                    disease=disease,
                    confidence=confidence,
                )
                top_results = result["top_results"]
                if payload.get("top_results") and not top_results:
                    top_results = payload["top_results"][:3]

                detection = AIDetectionHistory.objects.create(
                    owner=request.user,
                    target_type=form.cleaned_data["target_type"],
                    animal=form.cleaned_data.get("animal"),
                    crop=form.cleaned_data.get("crop"),
                    disease=disease,
                    image=image,
                    confidence=result["confidence"],
                    top_results_json=top_results,
                    model_version=settings.AI_MODEL_VERSION,
                    expert_warning=result["expert_warning"],
                )
                write_audit(
                    request,
                    "create",
                    "ai_detection",
                    detection.pk,
                    {
                        "confidence": str(detection.confidence),
                        "expert_warning": detection.expert_warning,
                    },
                )
                return redirect("farm:detection_detail", pk=detection.pk)
            except RuntimeError as exc:
                messages.error(request, str(exc))
    else:
        form = DiseaseDetectionForm(owner=request.user)
    return render(request, "farm/disease_detection.html", {"form": form})


@login_required
def detection_history(request):
    detections = AIDetectionHistory.objects.filter(owner=request.user)
    return render(
        request,
        "farm/detection_history.html",
        {"detections": detections},
    )


@login_required
def detection_detail(request, pk):
    detection = get_object_or_404(
        AIDetectionHistory.objects.select_related(
            "disease",
            "animal",
            "crop",
        ),
        pk=pk,
        owner=request.user,
    )
    if request.method == "POST":
        feedback = request.POST.get("feedback")
        if feedback in AIDetectionHistory.Feedback.values:
            detection.user_feedback = feedback
            detection.save(update_fields=["user_feedback"])
            messages.success(request, "Feedback saved.")
            return redirect("farm:detection_detail", pk=detection.pk)
    return render(
        request,
        "farm/detection_detail.html",
        {"detection": detection},
    )


@login_required
def chat(request):
    sessions = ChatSession.objects.filter(owner=request.user).prefetch_related(
        "messages"
    )
    session_id = request.GET.get("session")
    session = None
    if session_id:
        session = get_object_or_404(
            ChatSession.objects.filter(owner=request.user),
            pk=session_id,
        )
    else:
        session = sessions.first()

    if request.method == "POST":
        language = request.POST.get("language", request.user.language)
        if language not in ("en", "km"):
            language = "en"

        if not session:
            session = ChatSession.objects.create(
                owner=request.user,
                language=language,
            )

        text = request.POST.get("message", "").strip()
        if text:
            ChatMessage.objects.create(
                session=session,
                role=ChatMessage.Role.USER,
                message=text,
                language=language,
            )

            if not is_farming_question(text):
                answer = (
                    "សូមសួរអំពីការមើលថែសត្វ ដំណាំ បន្លែ ជំងឺ ឬបច្ចេកទេសកសិកម្ម។"
                    if language == "km"
                    else "Please ask about animal care, crops, vegetables, diseases, or general farming practices."
                )
            else:
                history = list(
                    session.messages.order_by("-created_at")[:10]
                )[::-1]
                api_messages = [
                    {"role": message.role, "content": message.message}
                    for message in history
                ]
                try:
                    answer = call_chat_service(api_messages, language)
                except RuntimeError:
                    answer = None
                if not answer:
                    answer = local_fallback(text, language)

            ChatMessage.objects.create(
                session=session,
                role=ChatMessage.Role.ASSISTANT,
                message=answer,
                language=language,
            )
            session.language = language
            session.save(update_fields=["language", "updated_at"])
        return redirect(f"{request.path}?session={session.pk}")

    return render(
        request,
        "farm/chat.html",
        {
            "session": session,
            "sessions": sessions,
            "language": session.language if session else request.user.language,
        },
    )


@login_required
def chat_new(request):
    if request.method != "POST":
        return redirect("farm:chat")
    session = ChatSession.objects.create(
        owner=request.user,
        language=request.user.language,
    )
    return redirect(f"{reverse('farm:chat')}?session={session.pk}")


@login_required
def notifications(request):
    items = Notification.objects.filter(owner=request.user)
    if request.method == "POST":
        Notification.objects.filter(owner=request.user, is_read=False).update(
            is_read=True
        )
        messages.success(request, "All notifications marked as read.")
        return redirect("farm:notifications")
    return render(
        request,
        "farm/notifications.html",
        {"notifications": items},
    )


@login_required
def notification_read(request, pk):
    notification = get_object_or_404(
        Notification,
        pk=pk,
        owner=request.user,
    )
    notification.is_read = True
    notification.save(update_fields=["is_read"])
    return redirect(notification.link or "farm:notifications")


@login_required
def admin_audit_log(request):
    if not request.user.is_admin():
        return redirect("accounts:login")
    logs = AuditLog.objects.select_related("actor").all()
    return render(request, "farm/audit_log.html", {"logs": logs})
