from django import forms
from apps.accounts.models import Address


class CheckoutForm(forms.Form):
    saved_address = forms.ModelChoiceField(
        queryset=Address.objects.none(),
        required=False,
        empty_label="Enter a new shipping address below",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    shipping_full_name = forms.CharField(max_length=120, required=False)
    shipping_phone = forms.CharField(max_length=20, required=False)
    shipping_address_line1 = forms.CharField(max_length=255, required=False)
    shipping_address_line2 = forms.CharField(max_length=255, required=False)
    shipping_city = forms.CharField(max_length=100, required=False)
    shipping_state = forms.CharField(max_length=100, required=False)
    shipping_postal_code = forms.CharField(max_length=20, required=False)
    shipping_country = forms.CharField(max_length=100, initial="India", required=False)
    notes = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}), required=False)
    payment_provider = forms.ChoiceField(
        choices=[
            ("mock", "Local Mock Payment (Sandbox / Dev Mode)"),
            ("razorpay", "Razorpay (Test Mode)"),
            ("stripe", "Stripe (Test Mode)"),
        ],
        initial="mock",
    )

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["saved_address"].queryset = Address.objects.filter(user=user)

    def clean(self):
        cleaned = super().clean()
        saved = cleaned.get("saved_address")
        if saved:
            cleaned["shipping_full_name"] = saved.full_name
            cleaned["shipping_phone"] = saved.phone
            cleaned["shipping_address_line1"] = saved.street_line1
            cleaned["shipping_address_line2"] = saved.street_line2
            cleaned["shipping_city"] = saved.city
            cleaned["shipping_state"] = saved.state
            cleaned["shipping_postal_code"] = saved.postal_code
            cleaned["shipping_country"] = saved.country
        else:
            required_fields = [
                ("shipping_full_name", "Full name is required."),
                ("shipping_phone", "Phone number is required."),
                ("shipping_address_line1", "Street address is required."),
                ("shipping_city", "City is required."),
                ("shipping_state", "State is required."),
                ("shipping_postal_code", "Postal code is required."),
            ]
            for field, msg in required_fields:
                if not cleaned.get(field, "").strip():
                    self.add_error(field, msg)
            if not cleaned.get("shipping_country"):
                cleaned["shipping_country"] = "India"
        return cleaned
