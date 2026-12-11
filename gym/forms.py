from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Workout


class RegistrationForm(UserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ("username",)
        labels = {"username": "Имя пользователя"}
        help_texts = {
            "username": "Не более 150 символов. Буквы, цифры и символы @/./+/-/_."
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "username"}
        )
        self.fields["password1"].label = "Пароль"
        self.fields["password1"].help_text = (
            "Не менее 8 символов, пароль не должен быть слишком простым."
        )
        self.fields["password1"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password"}
        )
        self.fields["password2"].label = "Повторите пароль"
        self.fields["password2"].help_text = "Введите тот же пароль ещё раз."
        self.fields["password2"].widget.attrs.update(
            {"class": "form-control", "autocomplete": "new-password"}
        )


class WorkoutFilterForm(forms.Form):
    q = forms.CharField(
        label="Поиск по названию",
        required=False,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Например, утренняя",
                "class": "form-control",
            }
        ),
    )
    direction = forms.ChoiceField(
        label="Направление",
        required=False,
        choices=[("", "Все направления")],
        widget=forms.Select(attrs={"class": "form-control"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        directions = (
            Workout.objects.exclude(direction="")
            .order_by("direction")
            .values_list("direction", flat=True)
            .distinct()
        )
        self.fields["direction"].choices = [("", "Все направления")] + [
            (direction, direction) for direction in directions
        ]


class BookingForm(forms.Form):
    comment = forms.CharField(
        label="Комментарий для тренера",
        required=False,
        widget=forms.Textarea(
            attrs={
                "placeholder": "Например: впервые на занятии, есть ограничения по здоровью…",
                "rows": 4,
                "class": "form-control",
            }
        ),
    )
