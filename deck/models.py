from django.db import models
from django.contrib.auth.models import User


class Designation(models.Model):
    desig = models.CharField(max_length = 50, null=True)

    def __str__(self):
        return self.desig


class Registration(models.Model):
    ID_CARD_CHOICES = [
        ('AADHAR', 'Aadhar Card'),
        ('PAN', 'PAN Card'),
        ('PASSPORT', 'Passport'),
        ('VOTER', 'Voter ID'),
        ('DRIVING', 'Driving License'),
    ]

    joining_date =  models.CharField(max_length=100, null = True)
    employee_id = models.CharField(max_length=100, null = True)
    phone1 = models.CharField(max_length = 100, null = True)
    phone2 = models.CharField(max_length = 100, null = True)
    address = models.TextField(max_length=600, null = True)
    id_card_type = models.CharField(max_length = 50, choices = ID_CARD_CHOICES, null=True, blank=True)
    id_card_number = models.CharField(max_length = 100, null = True)
    photo = models.ImageField(null = True)
    id_proof = models.FileField(null = True)
    other_document = models.FileField(null=True)
    dob = models.DateField(null = True)
    user_role = models.CharField(max_length = 50, null = True)
    designation = models.ForeignKey(Designation, on_delete = models.CASCADE, null = True)
    user = models.OneToOneField(User, on_delete = models.CASCADE, null = True)


class Company(models.Model):
    logo = models.FileField(null = True)
    name = models.CharField(max_length = 200, null = True)
    address = models.TextField(max_length = 600, null = True)
    phone = models.CharField(max_length = 200, null = True)
    email = models.CharField(max_length = 200, null = True)
    web_url = models.CharField(max_length = 200, null = True)
    gstin = models.CharField(max_length = 200, null = True)

    def save(self, *args, **kwargs):
        if not self.pk and Company.objects.exists():
            raise ValueError("Only one Company record is allowed")
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name or "Company Info"


class Category(models.Model):
    categ = models.CharField(max_length = 100, null=True)

    def __str__(self):
        return self.categ


class Product(models.Model):
    name = models.CharField(max_length = 100, null = True)
    code = models.CharField(max_length = 100, null = True)
    tax_perc = models.CharField(max_length = 100, null = True)
    hsncode = models.CharField(max_length = 100, null = True)
    unit = models.CharField(max_length = 100, null = True)
    unit_price = models.DecimalField(max_digits = 10, decimal_places = 2, null = True)
    created_at = models.DateTimeField(auto_now_add=True)
    category = models.ForeignKey(Category, on_delete = models.CASCADE, null = True)

    class Meta:
        unique_together = ('name', 'code', 'category')

    def __str__(self):
        return self.name


class Customer_type(models.Model):
    cus_typ = models.CharField(max_length = 50, null = True)

    def __str__(self):
        return self.cus_typ


class Lead_source(models.Model):
    lead_sou = models.CharField(max_length = 80, null = True)

    def __str__(self):
        return self.lead_sou


class Lead_stat_color(models.Model):
    lead_stat_col = models.CharField(max_length = 200, null = True)

    def __str__(self):
        return self.lead_stat_col


class Lead_status(models.Model):
    lead_stat = models.CharField(max_length = 200, null = True)
    color = models.ForeignKey(Lead_stat_color, on_delete=models.SET_NULL, null=True,related_name='lead_stat_to_color')

    def __str__(self):
        return self.lead_stat


class Lead(models.Model):
    customer_name = models.CharField(max_length=100, null=True)
    phone1 = models.CharField(max_length=100, null=True)
    phone2 = models.CharField(max_length=100, null=True)
    email = models.CharField(max_length=150, null=True)
    address = models.TextField(max_length=600, null=True)
    customer_type = models.ForeignKey(Customer_type, on_delete=models.CASCADE, null=True, related_name = 'lead_to_customer_type')


class Lead_inquiry(models.Model):
    inquiry_id = models.CharField(max_length=100, null=True)
    inquiry_date = models.DateField(null=True)
    status = models.ForeignKey(Lead_status, on_delete=models.SET_NULL, null=True,related_name='lead_inq_to_lead_status')
    lead_sou = models.ForeignKey(Lead_source, on_delete=models.CASCADE, null=True, related_name='lead_inq_to_lead_source')
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, null=True,related_name='lead_inq_to_lead')
    staff = models.ForeignKey(Registration, on_delete=models.SET_NULL, null=True, related_name='lead_inq_to_staff')
    customer_remark = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='lead_inq_to_category')




