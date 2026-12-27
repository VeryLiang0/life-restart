"""表单：注册、登录与开局配置。"""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from game.engine import MAX_POINT_PER_ATTR, TOTAL_POINTS, validate_start_params
from game.models import ATTR_KEYS, ATTR_LABELS


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label="邮箱", required=False, widget=forms.EmailInput(attrs={"placeholder": "选填"}))

    class Meta:
        from django.contrib.auth.models import User
        model = User
        fields = ("username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs.setdefault("placeholder", f"请输入{field.label}")


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs.setdefault("placeholder", f"请输入{field.label}")


class StartLifeForm(forms.Form):
    nickname = forms.CharField(label="角色姓名", max_length=30, required=False,
                               widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "给这一世取个名字"}))
    talents = forms.MultipleChoiceField(label="选择天赋（3 项）", widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from game.models import Talent
        self.fields["talents"].choices = [(t.code, f"{t.name}｜{t.description}") for t in Talent.objects.all()]
        default_points = {"charm": 4, "intellect": 4, "constitution": 3,
                          "family": 3, "happiness": 3, "luck": 3}
        for key in ATTR_KEYS:
            self.fields[f"attr_{key}"] = forms.IntegerField(
                label=ATTR_LABELS[key], min_value=0, max_value=MAX_POINT_PER_ATTR,
                initial=default_points.get(key, 3),
                widget=forms.NumberInput(attrs={"class": "form-control attr-input", "min": 0,
                                                "max": MAX_POINT_PER_ATTR, "data-attr": key}),
            )

    def clean(self):
        cleaned = super().clean()
        talents = cleaned.get("talents", [])
        allocated = {key: int(cleaned.get(f"attr_{key}") or 0) for key in ATTR_KEYS}
        errors = validate_start_params(talents, allocated)
        for err in errors:
            self.add_error(None, err)
        cleaned["allocated"] = allocated
        return cleaned
