FROM python:3.12

ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .

RUN pip install --upgrade pip "poetry==2.2.1"

RUN poetry config virtualenvs.create false --local
COPY pyproject.toml poetry.lock ./
RUN poetry install --with dev --no-root

COPY mysite .

EXPOSE 8080

CMD ["gunicorn", "mysite.wsgi:application", "--bind", "0.0.0.0:8080"]
