from django import forms

from .models import Cat


class CatForm(forms.ModelForm):
    class Meta:
        model = Cat
        fields = ("name", "age_months", "sex", "breed", "description", "image", "tags")
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "tags": forms.CheckboxSelectMultiple,
        }

