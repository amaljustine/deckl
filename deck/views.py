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
    return render(request, "admin_home.html",{'company':company})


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