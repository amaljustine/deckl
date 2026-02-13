from django import forms
from . models import *
from django.contrib.auth.models import User


class RegistrationForm(forms.ModelForm):
    class Meta:
        model = Registration
        fields = [
            'joining_date', 'employee_id', 'phone1', 'phone2',
            'address', 'id_card_type', 'id_card_number',
            'photo', 'id_proof', 'other_document',
            'dob',  'designation'
        ]


        widgets = {
            'joining_date': forms.TextInput(attrs={
                'class': 'form-control',
                'type':'date',
            }),

            'employee_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Employee ID'
            }),

            'phone1': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Primary Phone'
            }),

            'phone2': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Alternate Phone'
            }),

            'address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Address'
            }),

            'id_card_type': forms.Select(attrs={
                'class': 'form-select',
                'placeholder': 'ID Card Type'
            }),

            'id_card_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ID Card Number'
            }),

            'photo': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'id_proof': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'other_document': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),

            'dob': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control'
            }),


            'designation': forms.Select(attrs={
                'class': 'form-select',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        optional_fields = [
            'phone2',
            'other_document',
        ]

        for field in optional_fields:
            self.fields[field].required = False




class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name", "code", "hsncode", "tax_perc",
            "unit", "unit_price"
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "hsncode": forms.TextInput(attrs={"class": "form-control"}),
            "tax_perc": forms.NumberInput(attrs={"class": "form-control", "step": "0.1"}),
            "unit": forms.TextInput(attrs={"class": "form-control"}),
            "unit_price": forms.NumberInput(attrs={"class": "form-control"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        code = cleaned_data.get("code")

        # category comes from instance (since you're adding under category)
        category = self.instance.category

        if name and code and category:
            qs = Product.objects.filter(
                name__iexact=name,
                code__iexact=code,
                category=category
            )

            # exclude self while editing
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)

            if qs.exists():
                raise forms.ValidationError(
                    "This product already exists in the selected category."
                )

        return cleaned_data


class LeadForm(forms.ModelForm):
    class Meta:
        model = Lead
        fields = [
            "customer_name",
            "phone1",
            "phone2",
            "email",
            "address",
            "customer_type",
            "staff",          
            "lead_source",    
            "remark",
            "inquiry_date",
        ]

        widgets = {
            "customer_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone1": forms.TextInput(attrs={"class": "form-control"}),
            "phone2": forms.TextInput(attrs={"class": "form-control"}),
            "email": forms.EmailInput(attrs={"class": "form-control"}),
            "address": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
            "customer_type": forms.Select(attrs={"class": "form-select"}),
            "staff": forms.Select(attrs={"class": "form-select"}),   
            "lead_source": forms.Select(attrs={"class": "form-select"}),
            "remark": forms.TextInput(attrs={"class": "form-control"}),
            "inquiry_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
        }



class LeadInquiryForm(forms.ModelForm):
    class Meta:
        model = Lead_inquiry
        fields = [
            "inquiry_id",
            "inquiry_date",
            "status",
            "lead_sou",
            "lead",
            "staff",
            "customer_remark",
        ]

        widgets = {
            "inquiry_id": forms.TextInput(attrs={"class": "form-control"}),
            "inquiry_date": forms.DateInput(attrs={
                "type": "date",
                "class": "form-control"
            }),
            "status": forms.Select(attrs={"class": "form-select"}),
            "lead_sou": forms.Select(attrs={"class": "form-select"}),
            "lead": forms.Select(attrs={"class": "form-select"}),
            "staff": forms.Select(attrs={"class": "form-select"}),
            "customer_remark": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # ✅ Filter staff (only employees)
        self.fields["staff"].queryset = self.fields["staff"].queryset.filter(
            user_role="employee"
        )

        # ✅ Show full staff name
        self.fields["staff"].label_from_instance = (
            lambda obj: f"{obj.user.first_name} {obj.user.last_name}"
        )

        # ✅ Show customer with title (Mr./Ms.)
        self.fields["lead"].label_from_instance = (
            lambda obj: f"{obj.customer_type.cus_typ} {obj.customer_name}"
            if obj.customer_type else obj.customer_name
        )

        # ✅ Optional fields
        for field in ["customer_remark", "staff"]:
            self.fields[field].required = False
