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

## 🖼️ Ejemplos Visuales

### Creación de Tickets

El agente realiza preguntas clave para recopilar información antes de crear el ticket:

![Creación de Ticket - Paso 1](assets/1.%20Create%20Issue.png)

![Creación de Ticket - Paso 2](assets/2.%20Create%20Issue.png)

**Ticket creado en Jira:**

![Ticket Creado - AISP-6](assets/10.%20AISP-6.png)

### Consulta de Tickets

Búsqueda y visualización de información de tickets específicos:

![Consulta de Ticket](assets/3.%20Get%20Issue.png)

### Búsqueda en Base de Conocimiento (RAG)

Búsqueda semántica en la documentación disponible:

![Búsqueda RAG - Ejemplo 1](assets/4.%20RAG.png)

![Búsqueda RAG - Ejemplo 2](assets/5.%20RAG.png)

### Documentación de Tickets

Proceso colaborativo de documentación estructurada de tickets:

![Documentación de Ticket - Paso 1](assets/6.%20Documentation%20Issue.png)

![Documentación de Ticket - Paso 2](assets/7.%20Documentation%20Issue.png)

![Documentación de Ticket - Paso 3](assets/8.%20Documentation%20Issue.png)

![Documentación de Ticket - Paso 4](assets/9.%20Documentation%20Issue.png)

**Resultado final - Ticket con documentación agregada:**

![Ticket AISP-6 - Vista del Ticket](assets/10.%20AISP-6.png)

![Ticket AISP-6 - Documentación como Comentario](assets/11.%20AISP-6.png)

## 🏗️ Arquitectura

El proyecto utiliza un sistema multi-agente:

- **root_agent**: Asistente principal que orquesta y delega tareas
- **jira_agent**: Experto en Jira y JQL para el proyecto AISP
- **rag_agent**: Especialista en búsqueda semántica en la base de conocimiento
- **ticket_documentation_agent**: Agente secuencial que documenta tickets de manera estructurada

**Diagrama de Arquitectura de Agentes:**

![Patrón de Agentes](assets/12.%20Agents%20Pattern.png)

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

## 🚀 Roadmap y Evolución del Proyecto

### Mejoras de Infraestructura y Escalabilidad

#### 1. **Migración a Vector Search Nativo de Gemini Enterprise**
- Migrar la documentación del RAG a **Vertex AI Vector Search** o **Gemini Enterprise Datastore**
- Conectar los agentes directamente desde el datastore de forma nativa con el ADK
- Beneficios:
  - Mejor rendimiento y escalabilidad
  - Integración nativa con el ecosistema de Google Cloud
  - Gestión automática de embeddings y actualizaciones
  - Soporte para búsqueda híbrida (semántica + keyword)

#### 2. **Configuración de Agentes con YAML**
- Implementar configuración de agentes mediante archivos YAML cuando la arquitectura escale
- Beneficios:
  - Gestión centralizada de configuraciones
  - Facilita el mantenimiento con muchos agentes
  - Permite versionado de configuraciones
  - Separación entre código y configuración
- Estructura propuesta:
  ```yaml
  agents/
    ├── root_agent.yaml
    ├── jira_agent.yaml
    ├── rag_agent.yaml
    └── ticket_documentation_agent.yaml
  ```

#### 3. **Despliegue en Plataformas de Agentes**
- Desplegar el agente en plataformas especializadas:
  - **AgentSpace**: Para gestión y orquestación de múltiples agentes
  - **AgentEngine**: Para ejecución y escalado automático
  - **Google Cloud Run**: Para integración con servicios de Google Cloud
- Beneficios:
  - Consumo desde diferentes integraciones (Slack, Teams, Webhooks, APIs)
  - Escalado automático según demanda
  - Monitoreo y observabilidad integrados
  - Gestión de versiones y rollbacks

### Nuevas Funcionalidades

#### 4. **Automatización de Resolución de Problemas**
- Crear agentes especializados que ejecuten resolución de problemas de forma automática:
  - **Auto-remediation Agent**: Ejecuta acciones correctivas basadas en patrones conocidos
  - **Incident Response Agent**: Coordina respuestas automáticas a incidentes críticos
  - **Proactive Monitoring Agent**: Detecta y previene problemas antes de que ocurran
- Integración con sistemas de monitoreo (Prometheus, Datadog, etc.)
- Ejecución de scripts y comandos remotos de forma segura

#### 5. **Expansión de Funcionalidades de Jira**
- Nuevas capacidades para Jira:
  - Actualización automática de estados de tickets
  - Asignación inteligente basada en carga de trabajo y expertise
  - Generación automática de reportes y dashboards
  - Sincronización bidireccional con otros sistemas (GitHub, GitLab, etc.)
  - Análisis predictivo de tiempos de resolución
  - Detección de tickets duplicados

#### 6. **Alimentación Automática de Base de Conocimiento**
- Sistema de retroalimentación automática:
  - Extracción de conocimiento de tickets resueltos
  - Generación automática de documentación desde conversaciones
  - Actualización continua del índice RAG con nueva información
  - Validación y curación de contenido
  - Integración con wikis y documentación existente (Confluence, Notion, etc.)

### Mejoras Adicionales

#### 7. **Analytics y Métricas**
- Dashboard de métricas del agente:
  - Tiempo promedio de resolución
  - Tasa de éxito de auto-remediación
  - Uso de cada sub-agente
  - Satisfacción del usuario
  - Tendencias de problemas más comunes

#### 8. **Integraciones Adicionales**
- Integración con sistemas de comunicación:
  - Slack, Microsoft Teams, Discord
  - Email para notificaciones
  - Webhooks para eventos
- Integración con sistemas de CI/CD:
  - GitHub Actions, GitLab CI
  - Automatización de despliegues
- Integración con sistemas de monitoreo:
  - Alertas proactivas
  - Correlación de eventos

#### 9. **Mejoras de UX**
- Interfaz web mejorada con React/Vue
- Chat persistente con historial
- Exportación de conversaciones
- Modo de voz para interacciones
- Sugerencias inteligentes durante la conversación

#### 10. **Seguridad y Compliance**
- Autenticación y autorización robusta
- Auditoría completa de acciones
- Cumplimiento con estándares (SOC 2, ISO 27001)
- Encriptación end-to-end de conversaciones
- Gestión de secretos con Vault o Secret Manager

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

