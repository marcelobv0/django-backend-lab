FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# psycopg[binary] ships its own libpq, so no build toolchain is required here.
COPY ./requirements /requirements
RUN pip install --no-cache-dir -r /requirements/local.txt

COPY ./compose/local/django/start /start
RUN sed -i 's/\r//' /start && chmod +x /start

WORKDIR /app

CMD ["/start"]
