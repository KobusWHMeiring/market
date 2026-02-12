from django import forms
from .models import Order, DeliveryZone


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=200)
    customer_email = forms.EmailField()
    customer_phone = forms.CharField(max_length=20)
    fulfillment_method = forms.ChoiceField(choices=Order.FULFILLMENT_METHODS)
    delivery_zone = forms.ModelChoiceField(
        queryset=DeliveryZone.objects.none(),
        required=False
    )

    def __init__(self, *args, **kwargs):
        delivery_zones = kwargs.pop('delivery_zones', DeliveryZone.objects.none())
        delivery_active = kwargs.pop('delivery_active', True)
        super().__init__(*args, **kwargs)
        self.fields['delivery_zone'].queryset = delivery_zones
        self.delivery_active = delivery_active

        if not delivery_active:
            self.fields['fulfillment_method'].choices = [
                ('pickup', 'Market Pickup'),
            ]

    def clean(self):
        cleaned_data = super().clean()
        fulfillment_method = cleaned_data.get('fulfillment_method')
        delivery_zone = cleaned_data.get('delivery_zone')

        if fulfillment_method == 'delivery' and not self.delivery_active:
            self.add_error('fulfillment_method', 'Delivery is currently unavailable.')

        if fulfillment_method == 'delivery' and not delivery_zone:
            self.add_error('delivery_zone', 'Please select a delivery zone.')

        return cleaned_data
