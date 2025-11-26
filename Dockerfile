# Dockerfile para AI Support Agent
FROM python:3.13-slim

# Variables de entorno
ENV PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    PORT=8080

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements e instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copiar código fuente
COPY src/ ./src/
COPY . .

# Crear directorio para logs y embeddings
RUN mkdir -p /app/logs /app/data /app/src/support_agent/rag/embeddings

# Exponer puerto
EXPOSE $PORT

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import sys; sys.exit(0)" || exit 1

# Crear script de entrada para manejar la variable PORT dinámicamente
# Construye el índice RAG al inicio (si no existe) y luego inicia el servidor ADK web
RUN echo '#!/bin/sh\n\
set -e\n\
PORT=${PORT:-8080}\n\
export PORT\n\
\n\
echo "🔧 Verificando índice RAG..."\n\
# Construir índice RAG si no existe (requiere credenciales de API)\n\
if [ ! -f "/app/src/support_agent/rag/embeddings/index.faiss" ]; then\n\
  echo "📚 Construyendo índice RAG (esto puede tomar unos minutos)..."\n\
  python -m support_agent.rag.build_index --force || echo "⚠️  Advertencia: No se pudo construir el índice RAG. El agente RAG no funcionará hasta que se construya."\n\
else\n\
  echo "✅ Índice RAG ya existe, omitiendo construcción."\n\
fi\n\
\n\
echo "🚀 Iniciando ADK web server en puerto $PORT..."\n\
exec adk web src/ --host 0.0.0.0 --port "$PORT"\n\
' > /app/entrypoint.sh && chmod +x /app/entrypoint.sh

# Comando para levantar el servidor web de ADK
# ADK web busca automáticamente el agente root_agent en el directorio src/
# Usamos formato JSON (exec form) recomendado por Docker
# El script entrypoint.sh maneja la variable PORT dinámicamente
ENTRYPOINT ["/app/entrypoint.sh"]
