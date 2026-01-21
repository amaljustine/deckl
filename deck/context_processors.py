from . models import Category

def product_categories(request):
    return {
        "product_categories": Category.objects.all()
    }
