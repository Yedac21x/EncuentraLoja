from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import PasswordChangeForm, UserCreationForm

from .models import User


class LoginForm(forms.Form):
    """Formulario de inicio de sesión con usuario o correo electrónico."""

    username_or_email = forms.CharField(
        label="Usuario o correo electrónico",
        widget=forms.TextInput(
            attrs={
                "class": "form-control form-control-lg",
                "placeholder": "usuario o correo@institucion.edu.ec",
                "autocomplete": "username",
            }
        ),
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(
            render_value=True,
            attrs={
                "class": "form-control form-control-lg",
                "placeholder": "Ingresa tu contraseña",
                "autocomplete": "current-password",
                "id": "id_login_password",
            }
        ),
    )
    remember_me = forms.BooleanField(
        label="Recordar sesión",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        identifier = cleaned.get("username_or_email", "").strip()
        password = cleaned.get("password")

        if identifier and password:
            user = authenticate(self.request, username=identifier, password=password)
            if user is None:
                # Comprobar si existe un usuario inactivo para dar un mensaje claro
                existing = (
                    User.objects.filter(username__iexact=identifier).first()
                    or User.objects.filter(email__iexact=identifier).first()
                )
                if existing and not existing.is_active and existing.check_password(password):
                    raise forms.ValidationError(
                        "Tu cuenta está desactivada. Comunícate con el administrador."
                    )
                raise forms.ValidationError(
                    "Credenciales incorrectas. Verifica tu usuario/correo y contraseña."
                )
            self.user_cache = user
        return cleaned

    def get_user(self):
        return self.user_cache


class StudentRegisterForm(UserCreationForm):
    """Registro público exclusivo para estudiantes. El rol STUDENT se asigna en el backend."""

    first_name = forms.CharField(
        label="Nombre",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Tu nombre"}),
    )
    last_name = forms.CharField(
        label="Apellido",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Tu apellido"}),
    )
    email = forms.EmailField(
        label="Correo electrónico",
        required=True,
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "correo@institucion.edu.ec"}
        ),
    )
    username = forms.CharField(
        label="Nombre de usuario",
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "ej. juan.perez"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "username")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].label = "Contraseña"
        self.fields["password1"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Mínimo 8 caracteres",
                "id": "id_reg_password1",
            }
        )
        self.fields["password2"].label = "Confirmación de contraseña"
        self.fields["password2"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Repite tu contraseña",
                "id": "id_reg_password2",
            }
        )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Este nombre de usuario ya está registrado.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"].strip()
        user.last_name = self.cleaned_data["last_name"].strip()
        # Seguridad: el registro público SIEMPRE asigna rol de Estudiante
        user.role = User.Role.STUDENT
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    """Permite al usuario actualizar sus datos personales sin poder cambiar su rol."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "institutional_id", "department")
        widgets = {
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "phone": forms.TextInput(attrs={"class": "form-control", "placeholder": "099XXXXXXX"}),
            "institutional_id": forms.TextInput(attrs={"class": "form-control", "placeholder": "Cédula o código"}),
            "department": forms.TextInput(attrs={"class": "form-control", "placeholder": "Carrera, facultad o área"}),
        }

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Ya existe otra cuenta con este correo electrónico.")
        return email


class CustomPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"


class AdminUserCreateForm(UserCreationForm):
    """Formulario exclusivo del Administrador para crear usuarios de cualquier rol."""

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "phone",
            "institutional_id",
            "department",
            "is_active",
        )
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "institutional_id": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["first_name"].required = True
        self.fields["last_name"].required = True
        self.fields["password1"].widget.attrs["class"] = "form-control"
        self.fields["password2"].widget.attrs["class"] = "form-control"

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Este nombre de usuario ya existe.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya existe.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_superuser = user.role == User.Role.ADMIN
        user.is_staff = user.role == User.Role.ADMIN
        if commit:
            user.save()
        return user


class AdminUserEditForm(forms.ModelForm):
    """Formulario exclusivo del Administrador para editar usuarios y asignar roles."""

    class Meta:
        model = User
        fields = (
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "phone",
            "institutional_id",
            "department",
            "is_active",
        )
        widgets = {
            "username": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "first_name": forms.TextInput(attrs={"class": "form-control"}),
            "last_name": forms.TextInput(attrs={"class": "form-control"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "phone": forms.TextInput(attrs={"class": "form-control"}),
            "institutional_id": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este nombre de usuario ya está en uso.")
        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este correo electrónico ya está en uso.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        if user.role == User.Role.ADMIN:
            user.is_superuser = True
            user.is_staff = True
        else:
            user.is_superuser = False
            user.is_staff = False
        if commit:
            user.save()
        return user
