FROM python:3.12.4-slim

# Hugging Face Spaces executa o contêiner com o usuário de UID 1000.
RUN useradd -m -u 1000 user
WORKDIR /home/user/app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user . .
USER user

# Com PORT definido, app.py escuta em 0.0.0.0.
ENV PORT=7860
EXPOSE 7860
CMD ["python", "app.py"]
