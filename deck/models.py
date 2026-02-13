from django.utils import timezone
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

    def __str__(self):
        return self.user.username if self.user else "No User"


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

class Staff(models.Model):
    staff_name = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return self.staff_name

class Lead(models.Model):
    ORDER_CHOICES = [
        ('confirmed', 'Lead Confirmed'),
        ('scheduled', 'Meeting Scheduled'),
        ('not_conected', 'Caller not answered/Out of reached/Switched'),
        ('store_visit', 'He said he will vist the store'),
        ('call_back', 'He said he will call back'),
        ('not_instrested', 'Not intrested'),
        ('order_taken', 'Order Taken'),
    ]

    order = models.CharField(max_length=50, choices=ORDER_CHOICES, null=True,blank=True)
    customer_name = models.CharField(max_length=100, null=True)
    phone1 = models.CharField(max_length=100, null=True)
    phone2 = models.CharField(max_length=100, null=True)
    email = models.CharField(max_length=150, null=True)
    address = models.TextField(max_length=600, null=True)
    customer_type = models.ForeignKey(Customer_type, on_delete=models.CASCADE, null=True, related_name = 'lead_to_customer_type')
    staff = models.ForeignKey(Registration, on_delete=models.CASCADE,null=True, blank=True)
    lead_source = models.CharField(max_length=100, null=True,blank=True)
    remark = models.CharField(max_length=250, null=True,blank=True)
    inquiry_date = models.DateField(null=True)
    
    



    def __str__(self):
        return self.customer_name

class Lead_inquiry(models.Model):
    inquiry_id = models.CharField(max_length=100, null=True)
    inquiry_date = models.DateField(null=True)
    status = models.ForeignKey(Lead_status, on_delete=models.SET_NULL, null=True,related_name='lead_inq_to_lead_status')
    lead_sou = models.ForeignKey(Lead_source, on_delete=models.CASCADE, null=True, related_name='lead_inq_to_lead_source')
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, null=True,related_name='lead_inq_to_lead')
    staff = models.ForeignKey(Registration, on_delete=models.SET_NULL, null=True, related_name='lead_inq_to_staff')
    customer_remark = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='lead_inq_to_category')




# class Quotation(models.Model):
#     quotation_id = models.CharField(max_length=100, null=True)
#     product_name = 

class Quotation(models.Model):
    CATEGORY_CHOICES = [
        ('curtains', 'Curtains'),
        ('wallpaper', 'Wallpaper'),
        ('blinds', 'Window Blinds'),
        ('mosquito-nets', 'Mosquito Nets'),
        ('sofas-furnitures', 'Sofas & Furnitures'),
    ]

    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, null=True,
    blank=True)
    quotation_no = models.CharField(max_length=50, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    customer = models.ForeignKey(Lead, on_delete=models.SET_NULL, null=True, related_name='quotation_customer')
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    transportation = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    gst = models.BooleanField(default=False)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    

    def save(self, *args, **kwargs):
        if not self.quotation_no:
            now = timezone.now()
            year = now.year
            month = str(now.month).zfill(2)

            last_quotation = Quotation.objects.filter(
                created_at__year=year,
                created_at__month=month
            ).order_by('id').last()

            if last_quotation:
                last_number = int(last_quotation.quotation_no.split('/')[-1])
                next_number = last_number + 1
            else:
                next_number = 1

            self.quotation_no = f"DLW000/{year}/{month}/{next_number}"

        super().save(*args, **kwargs)


class QuotedProduct(models.Model):
    quotation = models.ForeignKey(Quotation,  on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)

    width = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    height = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    sq_ft = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    unit = models.CharField(max_length=20)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    qty = models.PositiveIntegerField(default=1)

    total_sq_ft = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    remarks = models.CharField(max_length=255, blank=True)
    is_accessory = models.BooleanField(default=False)
    gst_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, default=0)
    material = models.CharField(max_length=100, blank=True, null=True)
    
