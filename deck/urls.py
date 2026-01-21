from django.urls import path
import deck.views

urlpatterns = [
    path('',deck.views.home,name = 'home'),

    path('home', deck.views.home, name='home'),
    path('admin_home', deck.views.admin_home, name='admin_home'),
    path('staff_home', deck.views.staff_home, name='staff_home'),

    path('register_adm', deck.views.register_adm, name='register_adm'),

    path('update_pr_adm', deck.views.update_pr_adm, name='update_pr_adm'),

    path('login_view', deck.views.login_view, name='login_view'),
    path('forg_pass', deck.views.forg_pass, name='forg_pass'),

    path('company_info_adm', deck.views.company_info_adm, name='company_info_adm'),

    path('employee_hr_mng_adm', deck.views.employee_hr_mng_adm, name='employee_hr_mng_adm'),
    path('employee_add_hr_adm', deck.views.employee_add_hr_adm, name='employee_add_hr_adm'),
    path('employee_edit_hr_adm/<int:pk>/', deck.views.employee_edit_hr_adm, name='employee_edit_hr_adm'),
    path('employee_delete_hr_adm/<int:pk>/', deck.views.employee_delete_hr_adm, name='employee_delete_hr_adm'),

    path('empl_login_adm', deck.views.empl_login_adm, name='empl_login_adm'),
    path('empl_login_add_adm', deck.views.empl_login_add_adm, name='empl_login_add_adm'),
    path('empl_login_edit_adm/<int:user_id>/', deck.views.empl_login_edit_adm, name='empl_login_edit_adm'),
    path('empl_login_delete_adm/<int:user_id>/', deck.views.empl_login_delete_adm, name='empl_login_delete_adm'),

    path('cat_adm', deck.views.cat_adm, name='cat_adm'),
    path('cat_add_adm', deck.views.cat_add_adm, name='cat_add_adm'),
    path('cat_edit_adm/<int:pk>/', deck.views.cat_edit_adm, name='cat_edit_adm'),
    path('cat_delete_adm/<int:pk>/', deck.views.cat_delete_adm, name='cat_delete_adm'),

    path("prod_adm/<int:pk>/", deck.views.prod_adm, name="prod_adm"),
    path("prod_add_adm/<int:cat_id>/", deck.views.prod_add_adm, name="prod_add_adm"),
    path("prod_edit_adm/<int:pk>/", deck.views.prod_edit_adm, name="prod_edit_adm"),
    path("prod_delete_adm/<int:pk>/", deck.views.prod_delete_adm, name="prod_delete_adm"),

    path("lead_adm", deck.views.lead_adm, name="lead_adm"),
    path("lead_add_adm", deck.views.lead_add_adm, name="lead_add_adm"),
    path("lead_edit_adm/<int:pk>/", deck.views.lead_edit_adm, name="lead_edit_adm"),
    path("lead_delete_adm/<int:pk>/", deck.views.lead_delete_adm, name="lead_delete_adm"),

    path("lead_inq_adm", deck.views.lead_inq_adm, name="lead_inq_adm"),
    path("lead_inquiry_add_adm", deck.views.lead_inquiry_add_adm, name="lead_inquiry_add_adm"),
    path("lead_inquiry_edit_adm/<int:pk>/", deck.views.lead_inquiry_edit_adm, name="lead_inquiry_edit_adm"),
    path("lead_inquiry_delete_adm/<int:pk>/", deck.views.lead_inquiry_delete_adm, name="lead_inquiry_delete_adm"),

    # path('quotations/', quotation_list_view, name='quotation_list')

    path('logout', deck.views.logout_view, name='logout'),
]