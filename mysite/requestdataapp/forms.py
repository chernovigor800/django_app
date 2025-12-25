from django import forms
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import InMemoryUploadedFile, TemporaryUploadedFile


class UserBioForm(forms.Form):
    name = forms.CharField(max_length=100)
    age = forms.IntegerField(label="Your age", min_value=1, max_value=120)
    bio = forms.CharField(label="Biograthy", widget=forms.Textarea)


def validate_file_name(file: TemporaryUploadedFile) -> None:
    if file.name and "virus" in file.name.lower():
        raise ValidationError("File name should not contain 'virus'!")

class UploadFileForm(forms.Form):
    file = forms.FileField(
        validators=[validate_file_name],
        required=False,
    )