from django import forms
from django.contrib.auth.hashers import make_password

from .models import ClientRegister_Model


class ClientRegister_Form(forms.ModelForm):
    password = forms.CharField(
        min_length=8,
        max_length=128,
        strip=False,
        widget=forms.PasswordInput(
            attrs={"autocomplete": "new-password", "placeholder": "8–128 characters"}
        ),
    )
    gender = forms.ChoiceField(
        required=False,
        choices=[
            ("", "Select gender"),
            ("Male", "Male"),
            ("Female", "Female"),
            ("Other", "Other"),
        ],
    )
    address = forms.CharField(
        required=False,
        max_length=255,
        widget=forms.Textarea(attrs={"rows": 2, "cols": 22}),
    )

    class Meta:
        model = ClientRegister_Model
        fields = (
            "username",
            "password",
            "email",
            "address",
            "gender",
            "phoneno",
            "country",
            "state",
            "city",
        )
        labels = {"phoneno": "Mobile number"}
        widgets = {
            "phoneno": forms.TextInput(attrs={"type": "tel", "autocomplete": "tel"})
        }

    def clean_username(self):
        name = self.cleaned_data["username"]
        if ClientRegister_Model.objects.filter(username__iexact=name).exists():
            raise forms.ValidationError(
                "This username is already registered. Sign in or choose another."
            )
        return name

    def clean_password(self):
        password = self.cleaned_data["password"]
        if not password.strip():
            raise forms.ValidationError(
                "Choose a password containing more than spaces."
            )
        return make_password(password)
