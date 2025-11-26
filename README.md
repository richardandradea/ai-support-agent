# AI Support Agent

Agente de soporte inteligente construido con Google ADK (Agent Development Kit) que ayuda a los usuarios con gestión de tickets en Jira, búsqueda de información en la base de conocimiento y documentación estructurada de tickets.

## 🚀 Características

- **Gestión de Tickets en Jira**: Crear, buscar y listar tickets del proyecto AISP usando JQL
- **Búsqueda Semántica (RAG)**: Buscar información en la base de conocimiento usando embeddings y FAISS
- **Documentación Automática**: Generar documentación estructurada para tickets (causa raíz, workaround, etc.)
- **Agentes Especializados**: Sistema multi-agente con orquestación inteligente
- **Interfaz Web**: Servidor web ADK para interactuar con el agente

## 📋 Requisitos

- Python 3.13+
- Docker (opcional, para ejecutar en contenedor)
- Cuenta de Google Cloud con API Key para Gemini
- Acceso a Jira con API Token

## 🛠️ Instalación

### Opción 1: Instalación Local

1. Clona el repositorio:
```bash
git clone <url-del-repo>
cd ai-support-agent
```

2. Crea un entorno virtual:
```bash
python3 -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
```

3. Instala las dependencias:
```bash
pip install -r requirements.txt
```

4. Configura las variables de entorno:
```bash
cp .env.example .env
# Edita .env con tus credenciales
```

5. Construye el índice RAG:
```bash
python -m support_agent.rag.build_index
```

6. Ejecuta el servidor:
```bash
adk web src/
```

### Opción 2: Docker

1. Clona el repositorio:
```bash
git clone <url-del-repo>
cd ai-support-agent
```

2. Configura las variables de entorno:
```bash
cp .env.example .env
# Edita .env con tus credenciales
```

3. Construye y ejecuta con Docker:
```bash
make build
make run-d
```

O manualmente:
```bash
docker build -t ai-support-agent:latest .
docker run -d --name ai-support-agent --env-file .env -p 8080:8080 ai-support-agent:latest
```

## ⚙️ Configuración

### Variables de Entorno

Crea un archivo `.env` basado en `.env.example`:

```bash
# Google ADK / Gemini
GOOGLE_API_KEY=tu_api_key_aqui

# Jira
JIRA_URL=https://tu-empresa.atlassian.net
JIRA_EMAIL=tu-email@ejemplo.com
JIRA_API_TOKEN=tu_token_aqui

# Logger (opcional)
LOG_LEVEL=INFO
LOG_DETAIL=SIMPLE
LOG_TO_FILE=false
LOG_FILE_PATH=logs/support_agent.log

# Puerto (opcional)
PORT=8080
```

### Construcción del Índice RAG

El índice RAG se construye automáticamente al iniciar el contenedor Docker. Para construirlo manualmente:

```bash
python -m support_agent.rag.build_index
```

Para forzar la reconstrucción:
```bash
python -m support_agent.rag.build_index --force
```

Coloca tus documentos en `src/support_agent/rag/documents/` antes de construir el índice.

## 📖 Uso

### Interfaz Web

Una vez iniciado el servidor, accede a:
- **URL Local**: http://localhost:8080
- **Dev UI**: http://localhost:8080/dev-ui/

### Ejemplos de Consultas

**Gestión de Tickets:**
- "Crea un ticket para un error en el sistema de login"
- "Muéstrame el ticket AISP-123"
- "Busca tickets abiertos de alta prioridad"
- "Lista todos los tickets asignados a mí"

**Búsqueda en Base de Conocimiento:**
- "¿Cómo se resuelve el error 500 en la API?"
- "Muéstrame el procedimiento para desplegar en producción"
- "¿Qué documentación hay sobre autenticación?"

**Documentación de Tickets:**
- "Documenta el ticket AISP-123"
- "Genera la documentación estructurada para el ticket AISP-456"

## 🏗️ Arquitectura

El proyecto utiliza un sistema multi-agente:

- **root_agent**: Asistente principal que orquesta y delega tareas
- **jira_agent**: Experto en Jira y JQL para el proyecto AISP
- **rag_agent**: Especialista en búsqueda semántica en la base de conocimiento
- **ticket_documentation_agent**: Agente secuencial que documenta tickets de manera estructurada

### Flujo de Documentación de Tickets

El `ticket_documentation_agent` ejecuta automáticamente:
1. Obtiene información del ticket
2. Busca información complementaria en RAG
3. Identifica la causa raíz
4. Identifica el workaround aplicado
5. Valida y mejora la documentación iterativamente
6. Agrega la documentación como comentario en el ticket

## 📁 Estructura del Proyecto

```
ai-support-agent/
├── src/
│   └── support_agent/
│       ├── agent.py                 # Agente principal (root_agent)
│       ├── core/
│       │   └── logger.py            # Sistema de logging configurable
│       ├── rag/
│       │   ├── build_index.py      # Script CLI para construir índice
│       │   ├── rag.py              # Funciones principales RAG
│       │   ├── embedder.py         # Generación de embeddings
│       │   ├── chunker.py          # División de documentos
│       │   ├── document_loader.py  # Carga de documentos
│       │   ├── documents/         # Documentos para el índice RAG
│       │   └── embeddings/        # Índices generados (ignorado en git)
│       ├── services/
│       │   └── jira_api.py        # Funciones de API de Jira
│       └── sub_agents/
│           ├── jira_agent.py
│           ├── rag_agent.py
│           └── ticket_documentation_agent.py
├── Dockerfile
├── Makefile
├── requirements.txt
├── render.yaml                    # Configuración para Render.com
├── .env.example                   # Plantilla de variables de entorno
└── README.md
```

## 🐳 Docker

### Comandos Makefile

```bash
make build          # Construir imagen Docker
make run            # Ejecutar contenedor (foreground)
make run-d          # Ejecutar contenedor (background)
make stop           # Detener y eliminar contenedor
make logs           # Ver logs del contenedor
make rebuild         # Reconstruir imagen sin cache
make clean-docker    # Limpiar contenedores e imágenes
```

### Variables de Entorno en Docker

Las variables de entorno se pasan desde el archivo `.env` usando `--env-file`.

## 🚀 Despliegue

### Render.com

El proyecto incluye `render.yaml` para despliegue en Render.com:

1. Conecta tu repositorio en Render
2. Configura las variables de entorno en el Dashboard
3. Render construirá y desplegará automáticamente

### Otras Plataformas

El proyecto es compatible con cualquier plataforma que soporte Docker:
- Google Cloud Run
- AWS ECS/Fargate
- Azure Container Instances
- Heroku (con Docker)

## 🔒 Seguridad

- **NUNCA** subas el archivo `.env` al repositorio
- Usa variables de entorno para todas las credenciales
- El `.gitignore` está configurado para ignorar archivos sensibles
- Revisa el código antes de hacer commit

## 📝 Licencia

TBD

## 🤝 Contribuciones

Las contribuciones son bienvenidas. Por favor:
1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

## 📧 Contacto

richardfelipeandrade@gmail.com

---

**Nota**: Este proyecto utiliza Google ADK (Agent Development Kit) que está en desarrollo activo. Algunas características pueden cambiar.

