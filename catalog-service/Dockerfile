FROM python:3.12-slim AS build
ENV VIRTUAL_ENV=/opt/venv
RUN python -m venv $VIRTUAL_ENV
ENV PATH="$VIRTUAL_ENV/bin:$PATH"
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
FROM python:3.12-slim
ENV VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 app
COPY --from=build /opt/venv /opt/venv
WORKDIR /app
RUN chown app:app /app
COPY --chown=app:app . .
USER app
EXPOSE 8000
CMD ["gunicorn", "catalog_service.wsgi:application", "--bind", "0.0.0.0:8000", "--access-logfile", "-"]
