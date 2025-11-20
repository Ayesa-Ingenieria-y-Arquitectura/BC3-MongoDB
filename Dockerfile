FROM python:3.12-slim

# Crear directorio de trabajo
WORKDIR /app

# Copiar tus archivos
COPY . /app

# Instalar librerías de Python
RUN pip install --no-cache-dir -r requirements.txt

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Comando por defecto
CMD ["python", "app.py"]
