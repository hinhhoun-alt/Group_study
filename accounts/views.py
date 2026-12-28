from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.views import PasswordChangeView
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy

from .forms import ProfileForm, RegistrationForm
from .models import User
from farm.audit import write_audit


def register(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    if request.method == "POST":
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            write_audit(
                request,
                "register",
                "user",
                user.pk,
                {"username": user.username, "role": user.role},
            )
            login(request, user)
            messages.success(request, "Your SmartFarm account has been created.")
            return redirect("accounts:profile")
    else:
        form = RegistrationForm()
    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:profile")

    form = AuthenticationForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get("next") or "accounts:profile")
    return render(request, "accounts/login.html", {"form": form})


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            write_audit(request, "update", "profile", request.user.pk)
            messages.success(request, "Profile updated.")
            return redirect("accounts:profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "accounts/profile.html", {"form": form})


class SmartFarmPasswordChangeView(PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Password changed.")
        write_audit(
            self.request,
            "change_password",
            "user",
            self.request.user.pk,
        )
        return super().form_valid(form)


def admin_required(view):
    return user_passes_test(
        lambda user: user.is_authenticated and user.is_admin(),
        login_url="accounts:login",
    )(view)


@admin_required
def user_management(request):
    users = User.objects.exclude(pk=request.user.pk).order_by("date_joined")
    return render(request, "accounts/user_management.html", {"users": users})


@admin_required
def set_user_active(request, user_id, active):
    if request.method != "POST":
        return redirect("accounts:user_management")
    user = get_object_or_404(User, pk=user_id)
    user.is_active = active
    user.save(update_fields=["is_active"])
    write_audit(
        request,
        "activate" if active else "deactivate",
        "user",
        user.pk,
        {"target_username": user.username},
    )
    messages.success(
        request,
        f"{user.get_full_name() or user.username} has been "
        f"{'activated' if active else 'deactivated'}.",
    )
    return redirect("accounts:user_management")


@admin_required
def delete_user(request, user_id):
    if request.method != "POST":
        return redirect("accounts:user_management")
    user = get_object_or_404(User, pk=user_id)
    if user.pk == request.user.pk:
        messages.error(request, "You cannot delete your own account.")
        return redirect("accounts:user_management")
    target_username = user.username
    user.delete()
    write_audit(
        request,
        "delete",
        "user",
        user_id,
        {"target_username": target_username},
    )
    messages.success(request, "User account deleted.")
    return redirect("accounts:user_management")
