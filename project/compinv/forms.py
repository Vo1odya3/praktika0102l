from django import forms
from .models import Tehnika, Request

class TehnikaForm(forms.ModelForm):
    class Meta:
        model = Tehnika
        fields = ['inventory_number', 'serial_number', 'type', 'manufacturer', 'model_name', 'status', 'cabinet', 'complekt', 'sotrudnik', 'write_off_reason', 'write_off_date']
        widgets = {
            'write_off_reason': forms.Textarea(attrs={'rows': 3, 'class': 'form-control', 'placeholder': 'Укажите причину списания'}),
            'write_off_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'inventory_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Например: ИНВ-2024-001'}),
            'model_name': forms.TextInput(attrs={'class': 'form-control'}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            if field not in ['write_off_reason', 'write_off_date', 'inventory_number', 'model_name']:
                self.fields[field].widget.attrs.update({'class': 'form-control'})

class RequestForm(forms.ModelForm):
    class Meta:
        model = Request
        fields = ['description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control', 'placeholder': 'Опишите, какая техника нужна и по какой причине...'})}