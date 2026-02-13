from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages, auth
from django.contrib.auth.models import User
from . models import *
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from .forms import RegistrationForm, ProductForm, LeadInquiryForm, LeadForm
from django.contrib.auth.hashers import make_password
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import transaction
from decimal import Decimal, InvalidOperation,ROUND_FLOOR, ROUND_CEILING
from itertools import zip_longest
from django.shortcuts import render, redirect, get_object_or_404
from datetime import timedelta
from django.utils import timezone







def home(request):
    return render(request,'home.html')


def register_adm(request):
    if request.method == "POST":
        username = request.POST.get("username")
        email = request.POST.get("email")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        if Registration.objects.filter(user_role = 'admin').exists():
            messages.error(request, "Admin already exists")
            return redirect("register_adm")

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return redirect("register_adm")

        if User.objects.filter(username = username).exists():
            messages.error(request, "Username already exists")
            return redirect("register_adm")

        # Create User
        user = User.objects.create_user(
            username = username,
            email = email,
            password = password,
            is_staff = True,
            is_superuser = False
        )

        # Create Registration Profile
        Registration.objects.create(
            user = user,
            user_role = "admin"
        )

        messages.success(request, "Admin account created successfully")
        auth.login(request, user)
        return redirect("home")  # change if needed
    return render(request, "register_adm.html")


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = auth.authenticate(request, username=username, password=password)

        if user is not None:
            auth.login(request, user)

            try:
                role = Registration.objects.get(user = user).user_role
            except Registration.DoesNotExist:
                messages.error(request, "User role not assigned")
                return redirect("home")

            if Registration.objects.filter(user = user).exists():
                pass
            else:
                messages.error(request, "Invalid credentials")
                return redirect("home")
            hbh = Registration.objects.get(user = user)
            if role == "admin":
                request.session['logg'] = int(hbh.id)
                return redirect("admin_home")
            elif role == "Staff":
                request.session['logg'] = int(hbh.id)
                return redirect("staff_home")
            else:
                messages.error(request, "Invalid role")
                return redirect("home")
        else:
            messages.error(request, "Invalid username or password")

    return redirect('home')


@login_required(login_url='home')
def update_pr_adm(request):
    user = request.user  # current logged-in admin
    reg = get_object_or_404(Registration, user=user)

    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')

        # Check if username already exists for another user
        if User.objects.filter(username = username).exclude(id = user.id).exists():
            messages.error(request, "Username already taken. Please try another.")
            return redirect('update_pr_adm')

        # Update username and email
        user.username = username
        user.email = email

        # Handle password update (optional)
        if password.strip():
            user.set_password(password)
            user.save()
            reg.save()
            messages.info(request, "Password updated successfully. Please log in again.")
            return redirect('home')  # re-login required
        else:
            user.save()
            reg.save()

        messages.success(request, "Profile updated successfully!")
        return redirect('admin_home')

    return render(request, 'update_pr_adm.html', {'user': user})



@login_required(login_url='home')
def admin_home(request):
    company = Company.objects.first()

    # ===== STATS =====
    total_leads = Lead.objects.count()
    converted = Lead.objects.filter(order='order_taken').count()
    pipeline = total_leads - converted
    conversion_rate = (
        f"{(converted / total_leads * 100):.2f}%"
        if total_leads > 0 else "0%"
    )

    # ===== WEEK OFFSET =====
    week_offset = int(request.GET.get('week_offset', 0))

    today = timezone.now().date()
    start_date = today - timedelta(days=today.weekday())  # Monday
    start_date += timedelta(weeks=week_offset)
    end_date = start_date + timedelta(days=6)

    weekly_leads = []

    for i in range(7):
        day = start_date + timedelta(days=i)
        leads = Lead.objects.filter(inquiry_date=day)

        weekly_leads.append({
            'date': day,
            'day_name': day.strftime('%a'),
            'leads': leads
        })

    context = {
        'company': company,
        'total_leads': total_leads,
        'converted': converted,
        'pipeline': pipeline,
        'conversion_rate': conversion_rate,
        'weekly_leads': weekly_leads,
        'today': today,
        'week_offset': week_offset,
        'week_range': f"{start_date.strftime('%d %b')} – {end_date.strftime('%d %b %Y')}",
    }

    return render(request, "admin_home.html", context)


@login_required(login_url='home')
def staff_home(request):
    return render(request, "staff_home.html")


def forg_pass(request):
    if request.method == 'POST':
        email = request.POST.get('email')

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            messages.error(request, "Email not registered")
            return redirect('forg_pass')

        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))

        reset_link = f"http://127.0.0.1:8000/reset/{uid}/{token}/"

        send_mail(
            'Password Reset',
            f'Click the link to reset password:\n{reset_link}',
            None,
            [email],
        )

        messages.success(request, "Password reset link sent to email")
        return redirect('home')

    return render(request, 'forg_pass.html')


@login_required(login_url='home')
def company_info_adm(request):
    company = Company.objects.first()
    if request.method == "POST":
        if not company:
            company = Company()
        company.name = request.POST.get("name")
        company.address = request.POST.get("address")
        company.phone = request.POST.get("phone")
        company.email = request.POST.get("email")
        company.web_url = request.POST.get("web_url")
        company.gstin = request.POST.get("gstin")
        if request.FILES.get("logo"):
            if "logo" in request.FILES:
                if company.logo:
                    company.logo.delete(save=True)
                company.logo = request.FILES.get("logo")
        company.save()
        messages.success(request, "Company information saved successfully")
        return redirect("company_info_adm")

    return render(request, "company_info_adm.html", {"company": company})


def employee_hr_mng_adm(request):
    employees = Registration.objects.select_related('user', 'designation').exclude(user_role='admin')
    return render(request, "employee_hr_mng_adm.html",{'employees': employees})


def employee_add_hr_adm(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST, request.FILES)
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        f_n = request.POST.get('f_n')
        l_n = request.POST.get('l_n')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists')
            return redirect('employee_add_hr_adm')

        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=f_n,
            last_name=l_n,
        )

        if form.is_valid():
            emp = form.save(commit=False)
            emp.user_role = 'employee'
            emp.user = user
            emp.save()
            messages.success(request, 'Employee added successfully')
            return redirect('employee_hr_mng_adm')
    else:
        form = RegistrationForm()

    return render(request, 'employee_form_hr_adm.html', {
        'form': form,
        'mode': 'add'
    })


def employee_edit_hr_adm(request, pk):
    emp = get_object_or_404(Registration, pk=pk)

    if request.method == 'POST':
        form = RegistrationForm(request.POST, request.FILES, instance=emp)
        if form.is_valid():
            form.save()
            messages.success(request, 'Employee updated successfully')
            return redirect('employee_hr_mng_adm')
    else:
        form = RegistrationForm(instance=emp)

    return render(request, 'employee_form_hr_adm.html', {
        'form': form,
        'mode': 'edit',
        'employee': emp
    })


def employee_delete_hr_adm(request, pk):
    emp = get_object_or_404(Registration, pk=pk)
    if emp.photo:
        emp.photo.delete(save=True)
    if emp.id_proof:
        emp.id_proof.delete(save=True)
    if emp.other_document:
        emp.other_document.delete(save=True)
    emp.user.delete()
    emp.delete()
    messages.success(request, 'Employee deleted')
    return redirect('employee_hr_mng_adm')


def empl_login_adm(request):
    employees = Registration.objects.select_related('user', 'designation').exclude(user_role='admin')
    return render(request, 'empl_login_adm.html', {'employees': employees})


def empl_login_add_adm(request):
    designations = Designation.objects.all()
    if request.method == 'POST':
        fname = request.POST['first_name']
        lname = request.POST['last_name']
        username = request.POST['username']
        password = request.POST['password']
        designation_id = request.POST['designation']

        if User.objects.filter(username = username).exists():
            messages.error(request, 'Username already exists')
            return redirect('empl_login_adm')

        user = User.objects.create(
            username=username,
            first_name=fname,
            last_name=lname,
            password=make_password(password)
        )

        Registration.objects.create(
            user=user,
            designation_id=designation_id
        )

        messages.success(request, "Employee login created")
        return redirect('empl_login_adm')

    return render(request, 'empl_login_form_adm.html', {
        'designations': designations,
        'mode': 'add'
    })


def empl_login_edit_adm(request, user_id):
    user = get_object_or_404(User, id=user_id)
    reg = get_object_or_404(Registration, user=user)
    designations = Designation.objects.all()

    if request.method == 'POST':
        user.first_name = request.POST['first_name']
        user.last_name = request.POST['last_name']
        user.username = request.POST['username']

        if request.POST['password']:
            user.password = make_password(request.POST['password'])

        reg.designation_id = request.POST['designation']

        user.save()
        reg.save()

        messages.success(request, "Employee login updated")
        return redirect('empl_login_adm')

    return render(request, 'empl_login_form_adm.html', {
        'user': user,
        'reg': reg,
        'designations': designations,
        'mode': 'edit'
    })


def empl_login_delete_adm(request, user_id):
    user = get_object_or_404(User, id=user_id)
    emp = get_object_or_404(Registration, user=user)
    if emp.photo:
        emp.photo.delete(save=True)
    if emp.id_proof:
        emp.id_proof.delete(save=True)
    if emp.other_document:
        emp.other_document.delete(save=True)
    emp.user.delete()
    emp.delete()
    messages.success(request, "Employee login deleted")
    return redirect('empl_login_adm')


def cat_adm(request):
    categories = Category.objects.all().order_by('id')
    return render(request, 'cat_adm.html', {'categories': categories})


def cat_add_adm(request):
    if request.method == 'POST':
        name = request.POST.get('categ')
        if name:
            Category.objects.create(categ=name)
            messages.success(request, "Category added successfully")
        return redirect('cat_adm')

    return render(request, 'cat_form_adm.html', {'mode': 'add'})


def cat_edit_adm(request, pk):
    category = get_object_or_404(Category, pk=pk)

    if request.method == 'POST':
        category.categ = request.POST.get('categ')
        category.save()
        messages.success(request, "Category updated successfully")
        return redirect('cat_adm')

    return render(request, 'cat_form_adm.html', {'mode': 'edit','category': category})


def cat_delete_adm(request, pk):
    category = get_object_or_404(Category, pk=pk)
    category.delete()
    messages.success(request, "Category deleted successfully")
    return redirect('cat_adm')



def prod_adm(request, pk):
    category = get_object_or_404(Category, pk=pk)
    products = Product.objects.filter(category=category)

    return render(request, "prod_adm.html", {
        "products": products,
        "category": category
    })


def prod_add_adm(request, cat_id):
    category = get_object_or_404(Category, id=cat_id)
    form = ProductForm(request.POST or None)

    if form.is_valid():
        product = form.save(commit=False)
        product.category = category
        product.save()
        return redirect("prod_adm", cat_id)

    return render(request, "prod_adm_form.html", {
        "form": form,
        "category": category,
        "title": "Add Product"
    })




def prod_edit_adm(request, pk):
    product = get_object_or_404(Product, pk=pk)
    form = ProductForm(request.POST or None, instance=product)

    if form.is_valid():
        updated_product = form.save()
        return redirect("prod_adm", pk=updated_product.category.id)

    return render(request, "prod_adm_form.html", {
        "form": form,
        "title": "Edit Product",
        "category": product.category
    })


def prod_delete_adm(request, pk):
    product = get_object_or_404(Product, pk=pk)
    category_id = product.category.id
    product.delete()
    return redirect("prod_adm", pk=category_id)


def lead_adm(request):
    search = request.GET.get("search", "")
    show = request.GET.get("show", 10)

    leads = Lead.objects.select_related("customer_type").all().order_by("-id")

    # 🔍 Search by name or phone
    if search:
        leads = leads.filter(
            Q(customer_name__icontains=search) |
            Q(phone1__icontains=search) |
            Q(phone2__icontains=search)
        )

    # 📄 Pagination
    paginator = Paginator(leads, show)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(request, "lead_adm.html", {
        "leads": page_obj,
        "search": search,
        "show": show,
        "page_obj": page_obj,
    })


def lead_add_adm(request):
    form = LeadForm(request.POST or None)

    if form.is_valid():
        form.save()
        messages.success(request, "Lead added successfully")
        return redirect("lead_adm")

    return render(request, "lead_form_adm.html", {
        "form": form,
        "title": "Add Lead"
    })


def lead_edit_adm(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    form = LeadForm(request.POST or None, instance=lead)

    if form.is_valid():
        form.save()
        messages.success(request, "Lead updated successfully")
        return redirect("lead_adm")

    return render(request, "lead_form_adm.html", {
        "form": form,
        "title": "Edit Lead"
    })


def lead_delete_adm(request, pk):
    lead = get_object_or_404(Lead, pk=pk)
    lead.delete()
    messages.success(request, "Lead deleted successfully")
    return redirect("lead_adm")


def lead_inq_adm(request):
    status_filter = request.GET.get("status")
    phone_search = request.GET.get("phone")

    inquiries = Lead_inquiry.objects.select_related(
        "lead", "status", "lead_sou", "staff", "lead__customer_type"
    ).order_by("-id")

    if status_filter:
        inquiries = inquiries.filter(status_id=status_filter)

    if phone_search:
        inquiries = inquiries.filter(
            Q(lead__phone1__icontains=phone_search) |
            Q(lead__phone2__icontains=phone_search)
        )

    paginator = Paginator(inquiries, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    statuses = Lead_status.objects.all()

    return render(request, "lead_inq_adm.html", {
        "page_obj": page_obj,
        "statuses": statuses,
        "status_filter": status_filter,
        "phone_search": phone_search
    })


def lead_inquiry_add_adm(request):
    form = LeadInquiryForm(request.POST or None)
    if form.is_valid():
        form.save()
        return redirect("lead_inq_adm")

    return render(request, "lead_inquiry_form_adm.html", {
        "form": form,
        "title": "Add Lead Inquiry"
    })


def lead_inquiry_edit_adm(request, pk):
    inquiry = get_object_or_404(Lead_inquiry, pk=pk)
    form = LeadInquiryForm(request.POST or None, instance=inquiry)

    if form.is_valid():
        form.save()
        return redirect("lead_inq_adm")

    return render(request, "lead_inquiry_form_adm.html", {
        "form": form,
        "title": "Edit Lead Inquiry"
    })


def lead_inquiry_delete_adm(request, pk):
    inquiry = get_object_or_404(Lead_inquiry, pk=pk)
    inquiry.delete()
    return redirect("lead_inq_adm")


@login_required(login_url='home')
def logout_view(request):
    auth.logout(request)
    request.session.flush()
    return redirect("home")

# def quotation_add_view(request):
#     return render(request, 'quotation_add.html')

# def design_preview(request):
#     quotation = Quotation.objects.create()
#     customers=Lead.objects.all().values('id','customer_name','phone1','address')
#     return render(request, 'quotation_add.html',{
#         'quotation': quotation,
#         'customers': list(customers)
#     })




# ---------- helper ----------


def to_decimal(value):
    """
    Safely converts a value to Decimal.
    Returns Decimal('0') for None, empty string, or invalid inputs.
    Removes commas if present.
    """
    if value is None:
        return Decimal('0')
    
    # Remove commas and whitespace
    value = str(value).replace(',', '').strip()

    if not value:  # empty string
        return Decimal('0')

    try:
        return Decimal(value)
    except (InvalidOperation, ValueError):
        return Decimal('0')



@login_required(login_url='home')
@transaction.atomic
def quotation_add(request, category):
    customers = Lead.objects.all()

    CATEGORY_MAP = {
        'curtains': 'Curtains & Drapes',
        'wallpaper': 'Wallpapers',
        'blinds': 'Window Blinds',
        'mosquito-nets': 'Mosquito Nets',
        'sofas-furnitures': 'Sofas & Furniture',
    }
    category_name = CATEGORY_MAP.get(category)

    quotation_products = Product.objects.filter(category__categ=category_name)
    accessory_products = Product.objects.filter(category__categ='Accessories')

    if request.method == 'POST':
        customer_id = request.POST.get('customer')

        quotation = Quotation.objects.create(
            customer_id=customer_id,
            transportation=to_decimal(request.POST.get('transportation')),
            discount=to_decimal(request.POST.get('discount')),
            gst=request.POST.get('gst') == 'Yes',
        )

        total_products = Decimal('0.00')
        total_gst = Decimal('0.00')
        total_accessories = Decimal('0.00')

        # ---------------- PRODUCTS ----------------
        product_ids = request.POST.getlist('product_id[]')
        widths = request.POST.getlist('width[]')
        heights = request.POST.getlist('height[]')
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue

            product = Product.objects.get(id=product_ids[i])
            width = to_decimal(widths[i])
            height = to_decimal(heights[i])
            qty = int(qtys[i] or 1)
            unit_price = to_decimal(unit_prices[i])
            tax_rate = to_decimal(product.tax_perc or 0)  # product GST

            sqm = (width * height) / Decimal('10000')
            total_sqm = sqm * qty
            price = total_sqm * unit_price

            # GST calculation
            gst_amount = (price * tax_rate / Decimal('100')) if quotation.gst else Decimal('0.00')
            total_gst += gst_amount
            total_products += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=product_ids[i],
                width=width,
                height=height,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i],
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue

            qty = int(acc_qtys[i] or 1)
            unit_price = to_decimal(acc_prices[i])
            price = qty * unit_price

            total_accessories += price  # accessories have no GST

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i],
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        # ---------------- FINAL TOTAL CALCULATION ----------------
        total_amount = total_products + total_accessories
        transport = quotation.transportation or Decimal('0.00')
        discount = quotation.discount or Decimal('0.00')

        quotation.gst_amount = total_gst
        quotation.net_amount = total_amount + total_gst + transport - discount
        quotation.save()

        return redirect('quotation_list')

    return render(request, 'quotation_add.html', {
        'customers': customers,
        'quotation_products': quotation_products,
        'accessory_products': accessory_products,
        'category': category,
    })









"""list quotation"""

@login_required(login_url='home')
def quotation_list(request):
    search = request.GET.get('search', '')

    quotations = Quotation.objects.select_related('customer').order_by('-created_at')

    if search:
        quotations = quotations.filter(
            Q(customer__customer_name__icontains=search) |
            Q(customer__phone1__icontains=search) |
            Q(quotation_no__icontains=search)
        )

    paginator = Paginator(quotations, 10)  # 10 per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'quotation_list.html', {
        'page_obj': page_obj,
        'search': search
    })



def quotation_view(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    return render(request, 'quotation_view.html', {'quotation': quotation})



@login_required(login_url='home')
@transaction.atomic
def quotation_edit(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    customers = Lead.objects.all()

    if request.method == "POST":
        # ================= BASIC FIELDS =================
        quotation.customer_id = request.POST.get("customer")
        quotation.gst = request.POST.get("gst") == "Yes"
        quotation.transportation = Decimal(request.POST.get("transportation") or 0)
        quotation.discount = Decimal(request.POST.get("discount") or 0)
        quotation.save(update_fields=["customer", "gst", "transportation", "discount"])

        # ================= DELETE REMOVED MAIN PRODUCTS =================
        item_ids = [i for i in request.POST.getlist("item_id[]") if i]
        quotation.items.filter(is_accessory=False).exclude(id__in=item_ids).delete()

        # ================= MAIN PRODUCTS =================
        for item_id, pid, w, h, u, up, q in zip_longest(
            request.POST.getlist("item_id[]"),
            request.POST.getlist("product_id[]"),
            request.POST.getlist("width[]"),
            request.POST.getlist("height[]"),
            request.POST.getlist("unit[]"),
            request.POST.getlist("unit_price[]"),
            request.POST.getlist("qty[]"),
            fillvalue=""
        ):
            if not pid:
                continue

            if item_id:
                item = QuotedProduct.objects.get(id=item_id, quotation=quotation)
            else:
                item = QuotedProduct(quotation=quotation, is_accessory=False)

            product = Product.objects.get(id=pid)

            item.product_id = pid
            item.width = Decimal(w) if w else None
            item.height = Decimal(h) if h else None
            item.unit = u
            item.unit_price = Decimal(up or 0)
            item.qty = int(q or 1)

            # Calculate sqm, total meter, price
            if item.width and item.height:
                meter = (item.width * item.height) / Decimal("10000")
                total_meter = meter * item.qty
                price = total_meter * item.unit_price
                item.meter = meter
                item.total_meter = total_meter
            else:
                price = item.unit_price * item.qty
                item.meter = None
                item.total_meter = None

            # GST per product
            tax_rate = Decimal(product.tax_perc or 0)
            gst_amount = (price * tax_rate / Decimal("100")) if quotation.gst else Decimal("0.00")
            item.gst_amount = gst_amount

            item.price = price.quantize(Decimal("0.01"))
            item.save()

        # ================= DELETE REMOVED ACCESSORIES =================
        acc_item_ids = [i for i in request.POST.getlist("acc_item_id[]") if i]
        quotation.items.filter(is_accessory=True).exclude(id__in=acc_item_ids).delete()

        # ================= ACCESSORIES =================
        for item_id, pid, u, up, q in zip_longest(
            request.POST.getlist("acc_item_id[]"),
            request.POST.getlist("accessory_id[]"),
            request.POST.getlist("acc_unit[]"),
            request.POST.getlist("acc_price[]"),
            request.POST.getlist("acc_qty[]"),
            fillvalue=""
        ):
            if not pid:
                continue

            if item_id:
                item = QuotedProduct.objects.get(id=item_id, quotation=quotation)
            else:
                item = QuotedProduct(quotation=quotation, is_accessory=True)

            item.product_id = pid
            item.unit = u
            item.unit_price = Decimal(up or 0)
            item.qty = int(q or 1)

            # Accessories: no GST
            item.gst_amount = Decimal("0.00")
            item.price = (item.unit_price * item.qty).quantize(Decimal("0.01"))
            item.meter = None
            item.total_meter = None
            item.save()

        # ================= RECALCULATE TOTALS =================
        total_amount = Decimal("0.00")
        total_gst = Decimal("0.00")

        for item in quotation.items.all():
            total_amount += item.price
            total_gst += item.gst_amount

        quotation.total_amount = total_amount.quantize(Decimal("0.01"))
        quotation.gst_amount = total_gst.quantize(Decimal("0.01"))
        quotation.net_amount = (
            total_amount + total_gst + quotation.transportation - quotation.discount
        ).quantize(Decimal("0.01"))
        quotation.save(update_fields=["total_amount", "gst_amount", "net_amount"])

        return redirect("quotation_list")

    return render(request, "quotation_edit.html", {
        "quotation": quotation,
        "customers": customers,
        "products": Product.objects.exclude(category__categ="Accessories"),
        "accessories": Product.objects.filter(category__categ="Accessories"),
    })



    



@login_required(login_url='home')
def quotation_delete(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)
    quotation.delete()
    return redirect('quotation_list')


@login_required(login_url='home')
@transaction.atomic
def quotation_add_curtains(request, pk=None):

    customers = Lead.objects.filter(order='order_taken')
    category_name = 'Curtains & Drapes'
    quotation_products = Product.objects.filter(category__categ=category_name)
    accessory_products = Product.objects.filter(category__categ='Accessories')

    quotation = None
    quoted_products = []
    quoted_accessories = []

    # ---------------- EDIT MODE ----------------
    if pk:
        quotation = get_object_or_404(Quotation, pk=pk)
        quoted_products = quotation.quotedproduct_set.filter(is_accessory=False)
        quoted_accessories = quotation.quotedproduct_set.filter(is_accessory=True)

    # ---------------- POST ----------------
    if request.method == 'POST':

        if quotation:
            # UPDATE
            quotation.customer_id = request.POST.get('customer')
            quotation.transportation = Decimal(request.POST.get('transportation') or 0)
            quotation.discount = Decimal(request.POST.get('discount') or 0)
            quotation.gst = request.POST.get('gst') == 'Yes'
            quotation.save()

            # Delete old items
            quotation.quotedproduct_set.all().delete()

        else:
            # CREATE
            quotation = Quotation.objects.create(
                customer_id=request.POST.get('customer'),
                category='curtains',
                transportation=Decimal(request.POST.get('transportation') or 0),
                discount=Decimal(request.POST.get('discount') or 0),
                gst=request.POST.get('gst') == 'Yes',
            )

        total_products = Decimal('0.00')
        total_gst = Decimal('0.00')
        total_accessories = Decimal('0.00')

        # ---------------- PRODUCTS ----------------
        product_ids = request.POST.getlist('product_id[]')
        widths = request.POST.getlist('width[]')
        heights = request.POST.getlist('height[]')
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue

            product = Product.objects.get(id=product_ids[i])

            width = Decimal(widths[i] or 0)
            height = Decimal(heights[i] or 0)
            unit_price = Decimal(unit_prices[i] or 0)
            tax_rate = Decimal(product.tax_perc or 0)
            qty = int(qtys[i] or 1)

            raw_width_meter = width / Decimal('45')
            decimal_part = raw_width_meter - raw_width_meter.to_integral_value(rounding=ROUND_FLOOR)

            if decimal_part <= Decimal('0.45'):
                width_meter = raw_width_meter.to_integral_value(rounding=ROUND_FLOOR)
            else:
                width_meter = raw_width_meter.to_integral_value(rounding=ROUND_CEILING)

            height_meter = (height + Decimal('30')) / Decimal('100')
            total_meter = width_meter * height_meter * qty
            price = total_meter * unit_price

            gst_amount = (price * tax_rate / Decimal('100')) if quotation.gst else Decimal('0.00')

            total_products += price
            total_gst += gst_amount

            QuotedProduct.objects.create(
                quotation=quotation,
                product=product,
                width=width,
                height=height,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i],
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue

            qty = int(acc_qtys[i] or 1)
            unit_price = Decimal(acc_prices[i] or 0)
            price = unit_price * qty

            total_accessories += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i],
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        total_amount = total_products + total_accessories
        transport = quotation.transportation or Decimal('0.00')
        discount = quotation.discount or Decimal('0.00')

        quotation.gst_amount = total_gst
        quotation.net_amount = total_amount + total_gst + transport - discount
        quotation.save()

        return redirect('quotation_list')

    return render(request, 'quotation_add_curtains.html', {
        'customers': customers,
        'quotation_products': quotation_products,
        'accessory_products': accessory_products,
        'quotation': quotation,
        'quoted_products': quoted_products,
        'quoted_accessories': quoted_accessories,
        'is_edit': bool(pk),
    })



@login_required(login_url='home')
@transaction.atomic
def quotation_add_wallpaper(request, pk=None):
    customers = Lead.objects.filter(order='order_taken')

    category_choice_key = 'wallpaper'           # must match Quotation.CATEGORY_CHOICES
    product_display_name = 'Wallpapers'         # for filtering products

    quotation_products = Product.objects.filter(category__categ=product_display_name)
    accessory_products = Product.objects.filter(category__categ='Accessories')

    quotation = None
    quoted_products = None

    # ---------------- EDIT MODE ----------------
    if pk:
        quotation = get_object_or_404(Quotation, pk=pk)
        quoted_products = QuotedProduct.objects.filter(quotation=quotation)
        
        # quotation.category = category_choice_key  

    # ---------------- POST ----------------
    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        gst_enabled = request.POST.get('gst') == 'Yes'
        transportation = to_decimal(request.POST.get('transportation') or 0)
        discount = to_decimal(request.POST.get('discount') or 0)

        if quotation:
            # UPDATE
            quotation.customer_id = customer_id
            quotation.transportation = transportation
            quotation.discount = discount
            quotation.gst = gst_enabled
            quotation.save()

            quotation.quotedproduct_set.all().delete()
        else:
            # CREATE
            quotation = Quotation.objects.create(
                customer_id=customer_id,
                category=category_choice_key,  # ✅ only here on create
                transportation=transportation,
                discount=discount,
                gst=gst_enabled,
            )

        # ---------------- PRODUCTS & ACCESSORIES ----------------
        total_products = Decimal('0.00')
        total_gst = Decimal('0.00')
        total_accessories = Decimal('0.00')
        total_qty = 0

        product_ids = request.POST.getlist('product_id[]')
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue
            product = Product.objects.get(id=product_ids[i])
            qty = int(qtys[i] or 1)
            unit_price = to_decimal(unit_prices[i])
            tax_rate = to_decimal(product.tax_perc or 0)
            price = unit_price * qty
            gst_amount = price * tax_rate / Decimal('100') if gst_enabled else Decimal('0.00')
            total_products += price
            total_gst += gst_amount
            total_qty += qty

            QuotedProduct.objects.create(
                quotation=quotation,
                product=product,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i],
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue
            qty = int(acc_qtys[i] or 1)
            unit_price = to_decimal(acc_prices[i])
            price = qty * unit_price
            total_accessories += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i],
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        pasting_charge = Decimal(total_qty) * Decimal('800')
        total_amount = total_products + total_accessories
        quotation.gst_amount = total_gst
        quotation.pasting_charge = pasting_charge
        quotation.net_amount = total_amount + pasting_charge + transportation + total_gst - discount
        quotation.save()

        return redirect('quotation_list')

    context = {
        'customers': customers,
        'quotation_products': quotation_products,
        'accessory_products': accessory_products,
        'quotation': quotation,
        'quoted_products': quoted_products,
        'is_edit': bool(pk),
    }

    return render(request, 'quotation_add_wallpaper.html', context)




@login_required(login_url='home')
@transaction.atomic
def quotation_add_window_blinds(request, pk=None):
    customers = Lead.objects.filter(order='order_taken')
    category_name = 'Window Blinds'

    quotation_products = Product.objects.filter(category__categ=category_name)
    accessory_products = Product.objects.filter(category__categ='Accessories')

    quotation = None
    quoted_products = []

    # ---------------- EDIT MODE ----------------
    if pk:
        quotation = get_object_or_404(Quotation, pk=pk)
        quoted_products = QuotedProduct.objects.filter(quotation=quotation)

        # Calculate SQFT and total SQFT for each product
        for item in quoted_products:
            if not item.is_accessory:
                item.sqft = (item.width * item.height) / Decimal('929.0304')
                item.total_sqft = item.sqft * item.qty

    # ---------------- POST HANDLING ----------------
    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        gst_enabled = request.POST.get('gst') == 'Yes'
        transportation = to_decimal(request.POST.get('transportation'))
        discount = to_decimal(request.POST.get('discount'))

        # ---------- CREATE OR UPDATE QUOTATION ----------
        if quotation:
            quotation.customer_id = customer_id
            quotation.gst = gst_enabled
            quotation.transportation = transportation
            quotation.discount = discount
            quotation.save()
            quotation.quotedproduct_set.all().delete()  # remove old products
        else:
            quotation = Quotation.objects.create(
                customer_id=customer_id,
                category='blinds',
                gst=gst_enabled,
                transportation=transportation,
                discount=discount,
            )

        total_products = Decimal('0.00')
        total_gst = Decimal('0.00')
        total_accessories = Decimal('0.00')

        # ---------------- WINDOW BLINDS PRODUCTS ----------------
        product_ids = request.POST.getlist('product_id[]')
        widths = request.POST.getlist('width[]')
        heights = request.POST.getlist('height[]')
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue

            product = Product.objects.get(id=product_ids[i])
            width = to_decimal(widths[i])
            height = to_decimal(heights[i])
            qty = int(qtys[i] or 1)
            unit_price = to_decimal(unit_prices[i])
            tax_rate = to_decimal(product.tax_perc or 0)

            sqft = (width * height) / Decimal('929.0304')
            total_sqft = sqft * qty
            price = total_sqft * unit_price
            gst_amount = (price * tax_rate / Decimal('100')) if gst_enabled else Decimal('0.00')

            total_products += price
            total_gst += gst_amount

            QuotedProduct.objects.create(
                quotation=quotation,
                product=product,
                width=width,
                height=height,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i],
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue

            qty = int(acc_qtys[i] or 1)
            unit_price = to_decimal(acc_prices[i])
            price = qty * unit_price
            total_accessories += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i],
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        # ---------------- FINAL TOTAL ----------------
        total_amount = total_products + total_accessories
        quotation.gst_amount = total_gst
        quotation.net_amount = total_amount + total_gst + transportation - discount
        quotation.save()

        return redirect('quotation_list')

    # ---------------- SEND DATA TO TEMPLATE ----------------
    context = {
        'customers': customers,
        'quotation_products': quotation_products,
        'accessory_products': accessory_products,
        'quotation': quotation,
        'quoted_products': quoted_products,
        'is_edit': True if quotation else False,
    }
    return render(request, 'quotation_add_window_blinds.html', context)

@login_required(login_url='home')
@transaction.atomic
def quotation_mosquito_nets(request, pk=None):
    customers = Lead.objects.filter(order='order_taken')
    category_name = 'Mosquito Nets'
    mosquito_products = Product.objects.filter(category__categ=category_name)
    accessory_products = Product.objects.filter(category__categ='Accessories')

    # ---------------- CHECK IF EDIT ----------------
    if pk:
        quotation = get_object_or_404(Quotation, id=pk)
        quoted_products = QuotedProduct.objects.filter(quotation=quotation)
        is_edit = True
    else:
        quotation = None
        quoted_products = []
        is_edit = False

    if request.method == 'POST':
        # If editing, update existing quotation; else create new
        if is_edit:
            quotation.customer_id = request.POST.get('customer')
            quotation.transportation = to_decimal(request.POST.get('transportation'))
            quotation.discount = to_decimal(request.POST.get('discount'))
            quotation.gst = request.POST.get('gst') == 'Yes'
            quotation.save()
            
            # Remove old QuotedProducts so we can recreate
            QuotedProduct.objects.filter(quotation=quotation).delete()
        else:
            quotation = Quotation.objects.create(
                customer_id=request.POST.get('customer'),
                category='mosquito-nets',
                transportation=to_decimal(request.POST.get('transportation')),
                discount=to_decimal(request.POST.get('discount')),
                gst=request.POST.get('gst') == 'Yes',
            )

        total_products = Decimal('0.00')
        total_accessories = Decimal('0.00')
        total_gst = Decimal('0.00')

        # ---------------- MOSQUITO NET PRODUCTS ----------------
        product_ids = request.POST.getlist('product_id[]')
        widths = request.POST.getlist('width[]')     # cm
        heights = request.POST.getlist('height[]')   # cm
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue

            product = Product.objects.get(id=product_ids[i])
            width = to_decimal(widths[i])
            height = to_decimal(heights[i])
            qty = int(qtys[i] or 1)
            unit_price = to_decimal(unit_prices[i])
            tax_rate = to_decimal(product.tax_perc or 0)

            sqft = (width * height) / Decimal('929.0304')
            total_sqft = sqft * qty
            price = total_sqft * unit_price

            gst_amount = price * tax_rate / Decimal('100') if quotation.gst else Decimal('0.00')

            total_products += price
            total_gst += gst_amount

            QuotedProduct.objects.create(
                quotation=quotation,
                product=product,
                width=width,
                height=height,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i],
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue

            qty = int(acc_qtys[i] or 1)
            unit_price = to_decimal(acc_prices[i])
            price = qty * unit_price
            total_accessories += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i],
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        # ---------------- FINAL TOTAL ----------------
        transport = quotation.transportation or Decimal('0.00')
        discount = quotation.discount or Decimal('0.00')

        quotation.gst_amount = total_gst
        quotation.net_amount = total_products + total_accessories + total_gst + transport - discount
        quotation.save()

        return redirect('quotation_list')

    # ---------------- RENDER TEMPLATE ----------------
    return render(request, 'quotation_add_mosquito_nets.html', {
        'customers': customers,
        'quotation_products': mosquito_products,
        'accessory_products': accessory_products,
        'quotation': quotation,
        'quoted_products': quoted_products,
        'is_edit': is_edit,
    })


@login_required(login_url='home')
@transaction.atomic
def quotation_create_update_sofas_furnitures(request, pk=None):
    customers = Lead.objects.filter(order='order_taken')
    category_name = 'sofas-furnitures'  # <-- must match the choice key in Quotation.CATEGORY_CHOICES

    quotation_products = Product.objects.filter(category__categ='Sofas & Furniture')  # for display
    accessory_products = Product.objects.filter(category__categ='Accessories')

    quotation = None
    quoted_products = []
    quoted_accessories = []

    # ---------------- EDIT MODE ----------------
    if pk:
        quotation = get_object_or_404(Quotation, pk=pk)
        quoted_products = quotation.quotedproduct_set.filter(is_accessory=False)
        quoted_accessories = quotation.quotedproduct_set.filter(is_accessory=True)

    # ---------------- POST ----------------
    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        gst_enabled = request.POST.get('gst') == 'Yes'
        transportation = Decimal(request.POST.get('transportation') or 0)
        discount = Decimal(request.POST.get('discount') or 0)
        quotation_date = request.POST.get('quotation_date')

        # ---------- CREATE OR UPDATE QUOTATION ----------
        if quotation:
            quotation.customer_id = customer_id
            quotation.gst = gst_enabled
            quotation.transportation = transportation
            quotation.discount = discount
            quotation.category = category_name  # <-- now matches the choices
            if quotation_date:
                quotation.created_at = quotation_date
            quotation.save()
            quotation.quotedproduct_set.all().delete()
        else:
            quotation = Quotation.objects.create(
                customer_id=customer_id,
                category=category_name,  # <-- correct choice key
                gst=gst_enabled,
                transportation=transportation,
                discount=discount,
                created_at=quotation_date or None
            )

        # ---------------- TOTALS & PRODUCTS ----------------
        total_products = Decimal('0.00')
        total_gst = Decimal('0.00')
        total_accessories = Decimal('0.00')

        product_ids = request.POST.getlist('product_id[]')
        units = request.POST.getlist('unit[]')
        unit_prices = request.POST.getlist('unit_price[]')
        qtys = request.POST.getlist('qty[]')
        remarks = request.POST.getlist('remarks[]')
        materials = request.POST.getlist('material[]')

        for i in range(len(product_ids)):
            if not product_ids[i]:
                continue
            product = Product.objects.get(id=product_ids[i])
            qty = int(qtys[i] or 1)
            unit_price = Decimal(unit_prices[i] or 0)
            tax_rate = Decimal(product.tax_perc or 0)
            price = qty * unit_price
            gst_amount = price * tax_rate / Decimal('100') if gst_enabled else Decimal('0.00')
            total_products += price
            total_gst += gst_amount

            QuotedProduct.objects.create(
                quotation=quotation,
                product=product,
                unit=units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=remarks[i] if i < len(remarks) else '',
                material=materials[i] if i < len(materials) else '',
                is_accessory=False,
                gst_amount=gst_amount,
            )

        # ---------------- ACCESSORIES ----------------
        acc_ids = request.POST.getlist('accessory_id[]')
        acc_units = request.POST.getlist('acc_unit[]')
        acc_prices = request.POST.getlist('acc_price[]')
        acc_qtys = request.POST.getlist('acc_qty[]')
        acc_remarks = request.POST.getlist('acc_remarks[]')

        for i in range(len(acc_ids)):
            if not acc_ids[i]:
                continue
            qty = int(acc_qtys[i] or 1)
            unit_price = Decimal(acc_prices[i] or 0)
            price = qty * unit_price
            total_accessories += price

            QuotedProduct.objects.create(
                quotation=quotation,
                product_id=acc_ids[i],
                unit=acc_units[i],
                unit_price=unit_price,
                qty=qty,
                price=price,
                remarks=acc_remarks[i] if i < len(acc_remarks) else '',
                is_accessory=True,
                gst_amount=Decimal('0.00'),
            )

        # ---------------- FINAL TOTAL ----------------
        total_amount = total_products + total_accessories
        quotation.gst_amount = total_gst
        quotation.net_amount = total_amount + total_gst + transportation - discount
        quotation.save()

        return redirect('quotation_list')

    context = {
        'customers': customers,
        'quotation_products': quotation_products,
        'accessory_products': accessory_products,
        'quotation': quotation,
        'quoted_products': quoted_products,
        'quoted_accessories': quoted_accessories,
        'is_edit': bool(pk),
    }
    return render(request, 'quotation_add_sofas_furnitures.html', context)


def quotation_edit_redirect(request, pk):
    quotation = get_object_or_404(Quotation, pk=pk)

    if quotation.category == 'curtains':
        return redirect('quotation_edit_curtains', pk=pk)

    elif quotation.category == 'wallpaper':
        return redirect('quotation_edit_wallpaper', pk=pk)

    elif quotation.category == 'blinds':
        return redirect('quotation_edit_window_blinds', pk=pk)

    elif quotation.category == 'mosquito-nets':
        return redirect('quotation_edit_mosquito_nets', pk=pk)

    elif quotation.category == 'sofas-furnitures':
        return redirect('quotation_edit_sofas_furnitures', pk=pk)

    return redirect('quotation_list')



# def lead_list_adm(request):
#     leads = Lead.objects.all().order_by('-inquiry_date')
#     return render(request, "lead_list_adm.html", {
#         "leads": leads,
#         "title": "Lead List"
#     })

@login_required(login_url='home')
def lead_list_adm(request):
    search_query = request.GET.get('search', '').strip()  

    leads_list = Lead.objects.order_by('-id') 

    if search_query:
        leads_list = leads_list.filter(
            Q(phone1__icontains=search_query) |
            Q(phone2__icontains=search_query) |
            Q(customer_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    
    leads_list = leads_list.order_by('-id')

    paginator = Paginator(leads_list, 10)   
    page_number = request.GET.get('page')
    leads = paginator.get_page(page_number)

    return render(request, "lead_list_adm.html", {
        "leads": leads,
        "title": "Lead List",
        "search_query": search_query,  
    })

@login_required(login_url='home')
def lead_add_adm(request):
    form = LeadForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Lead added successfully")
        return redirect("lead_adm")

    return render(request, "lead_form_adm.html", {
        "form": form,
        "title": "Add Lead"
    })

@login_required(login_url='home')
def lead_edit_adm(request, id):
    lead = get_object_or_404(Lead, id=id)
    form = LeadForm(request.POST or None, instance=lead)

    if form.is_valid():
        form.save()
        messages.success(request, "Lead updated successfully")
        return redirect("lead_adm")

    return render(request, "lead_form_adm.html", {
        "form": form,
        "title": "Edit Lead"
    })

@login_required(login_url='home')
def lead_delete_adm(request, id):
    lead = get_object_or_404(Lead, id=id)
    lead.delete()
    messages.success(request, "Lead deleted successfully")
    return redirect("lead_adm")

@login_required(login_url='home')
def lead_followup_add(request, id):
    lead = get_object_or_404(Lead, id=id)

    # Temporary simple page
    return render(request, "followup_add.html", {
        "lead": lead,
        "title": "Add Followup"
    })

@login_required(login_url='home')
def lead_followup_view(request, id):
    lead = get_object_or_404(Lead, id=id)

    # Temporary simple page
    return render(request, "followup_view.html", {
        "lead": lead,
        "title": "View Followups"
    })


@login_required(login_url='home')
def lead_followup_view(request, pk):
    lead = Lead.objects.get(id=pk)

    context = {
        'lead': lead
    }

    return render(request, 'followup_view.html', context)


@login_required(login_url='home')
def lead_followup_add(request, pk):
    lead = get_object_or_404(Lead, id=pk)

    if request.method == "POST":
        lead.order = request.POST.get('order')
        lead.remark = request.POST.get('remark')
        lead.save()
        return redirect('lead_adm')

    return render(request, 'followup_add.html', {'lead': lead})