"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from farm import views as farm_views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', farm_views.storefront, name='storefront'),
    path('shop/cart/', farm_views.store_cart, name='store_cart'),
    path('shop/cart/add/<int:pk>/', farm_views.store_cart_add, name='store_cart_add'),
    path('shop/cart/<int:pk>/update/', farm_views.store_cart_update, name='store_cart_update'),
    path('shop/cart/<int:pk>/remove/', farm_views.store_cart_remove, name='store_cart_remove'),
    path('shop/checkout/<int:owner_id>/', farm_views.storefront_checkout, name='store_checkout'),
    path('accounts/', include('accounts.urls')),
    path('farm/', include('farm.urls')),
]
