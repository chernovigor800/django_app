FROM python:3.12

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY mysite .

EXPOSE 8080

CMD ["gunicorn", "mysite.wsgi:application", "--bind", "0.0.0.0:8080"]
