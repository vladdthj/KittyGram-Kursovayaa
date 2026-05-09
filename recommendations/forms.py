from django import forms

from .models import UserPreference


class UserPreferenceForm(forms.ModelForm):
    class Meta:
        model = UserPreference
        fields = ("preferred_tags", "min_age_months", "max_age_months", "sex", "breed", "is_active")
        widgets = {
            "preferred_tags": forms.CheckboxSelectMultiple,
        }

