from django.core.files.storage import FileSystemStorage
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from mysite.settings import MAX_FILE_SIZE
from requestdataapp.forms import UserBioForm, UploadFileForm




def process_get_view(request: HttpRequest) -> HttpResponse:
    a = request.GET.get("a", "")
    b = request.GET.get("b", "")
    result = a + b
    context = {
        "a": a,
        "b": b,
        "result": result,
    }
    return render(request, "requestdataapp/request-query-params.html", context=context)


def user_form(request: HttpRequest) -> HttpResponse:
    context = {
        "form": UserBioForm(),
    }
    return render(request, "requestdataapp/user-bio-form.html", context=context)





def handle_file_upload(request: HttpRequest) -> HttpResponse:
    message = ""
    form = UploadFileForm()
    if request.method == "POST":
        form = UploadFileForm(request.POST, request.FILES)
        if form.is_valid():
            # myfile = request.FILES["myfile"]
            myfile = form.cleaned_data["file"]
            if myfile is None:
                message = "Выберите файл для загрузки"
            elif myfile.size > MAX_FILE_SIZE:
                message = f"Ошибка: Файл слишком большой! Максимум 1 МБ. Ваш файл: {myfile.size // 1024 // 1024} МБ"
            else:
                fs = FileSystemStorage()
                filename = fs.save(myfile.name, myfile)
                message = f"Файл успешно сохранен: {filename}"

    context = {
        "message": message,
        "form": form,
    }
    return render(request, "requestdataapp/file-upload.html", context=context)

