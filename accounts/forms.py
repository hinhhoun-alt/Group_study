from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegistrationForm(UserCreationForm):
    full_name = forms.CharField(max_length=100)
    email = forms.EmailField()
    terms_accepted = forms.BooleanField(
        required=True,
        label="I accept the terms of use and AI disclaimer",
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = (
            "username",
            "full_name",
            "email",
            "phone",
            "language",
            "password1",
            "password2",
            "terms_accepted",
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("A user with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.full_name = self.cleaned_data["full_name"].strip()
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data.get("phone", "")
        user.language = self.cleaned_data["language"]
        user.terms_accepted = self.cleaned_data["terms_accepted"]
        user.role = User.Role.FARMER
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("full_name", "email", "phone", "language")

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if (
            User.objects.filter(email__iexact=email)
            .exclude(pk=self.instance.pk)
            .exists()
        ):
            raise forms.ValidationError("A user with this email already exists.")
        return email
