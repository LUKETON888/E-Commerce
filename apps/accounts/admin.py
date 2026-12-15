from django.contrib import admin
from apps.accounts.models import Address, CustomerProfile

admin.site.register(CustomerProfile)
admin.site.register(Address)
