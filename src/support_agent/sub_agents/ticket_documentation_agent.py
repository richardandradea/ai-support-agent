import os
from google.adk.agents.llm_agent import Agent
from google.adk.agents.sequential_agent import SequentialAgent
from support_agent.services.jira_api import get_jira_ticket, add_jira_comment
from support_agent.rag.rag import retrieve
from support_agent.core.logger import get_logger

logger = get_logger()

# Obtener modelo desde variable de entorno, con valor por defecto
GEMINI_MODEL = os.getenv('GOOGLE_GEMINI_MODEL', 'gemini-2.5-flash')

# Agente 1: Obtener información del ticket
ticket_info_agent = Agent(
    model=GEMINI_MODEL,
    name="ticket_info_agent",
    description="Obtiene la información completa del ticket de Jira para documentar.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Tu tarea es obtener la información completa del ticket de Jira usando la herramienta 'get_jira_ticket'. "
        "El usuario te proporcionará la clave del ticket (ej: AISP-123). "
        "Usa la herramienta para obtener toda la información disponible del ticket y preséntala de manera clara y estructurada en español."
    ),
    tools=[get_jira_ticket],
    output_key="ticket_info"
)

# Agente 2: Buscar información en RAG
rag_research_agent = Agent(
    model=GEMINI_MODEL,
    name="rag_research_agent",
    description="Busca información complementaria en la base de conocimiento RAG relacionada con el problema del ticket.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Eres un asistente especializado en buscar información complementaria en la base de conocimiento. "
        "Tu tarea es buscar información relevante sobre el problema descrito en el ticket de Jira.\n\n"
        "**Información del ticket disponible:**\n"
        "{ticket_info}\n\n"
        "Usa la herramienta 'retrieve' para buscar información relacionada con:\n"
        "- El tipo de error o problema mencionado en el resumen y descripción del ticket\n"
        "- Procedimientos de resolución similares\n"
        "- Mejores prácticas relacionadas\n"
        "- Documentación técnica relevante\n"
        "- Soluciones comunes para el tipo de problema identificado\n\n"
        "Si encuentras información relevante, preséntala de manera concisa en español. "
        "Si no encuentras información relevante, indica: 'No se encontró documentación complementaria en la base de conocimiento.'"
    ),
    tools=[retrieve],
    output_key="rag_research"
)

# Agente 3: Generar documentación inicial con ticket + RAG
documentation_generator_agent = Agent(
    model=GEMINI_MODEL,
    name="documentation_generator_agent",
    description="Genera documentación inicial basada en el ticket y la información de RAG.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Eres un experto en documentación técnica. Tu tarea es generar una documentación estructurada del ticket "
        "usando la información del ticket y la investigación RAG.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Investigación RAG: {rag_research}\n\n"
        "**Tu tarea:**\n"
        "Analiza la información disponible y genera una documentación estructurada. "
        "Identifica qué información tienes y qué información FALTA para completar la documentación.\n\n"
        "**Formato de salida:**\n"
        "Genera la documentación usando este formato:\n\n"
        "---\n"
        "h2. 📋 Documentación del Ticket\n\n"
        "h3. 🔍 Causa Raíz\n"
        "[Causa raíz identificada basada en ticket y RAG, o 'Información no disponible - requiere información del usuario']\n\n"
        "h3. 🔧 Workaround / Solución Aplicada\n"
        "[Workaround o solución identificada basada en ticket y RAG, o 'Información no disponible - requiere información del usuario']\n\n"
        "h3. 📚 Información Complementaria\n"
        "[Información de RAG si está disponible, o 'No se encontró información complementaria en la base de conocimiento']\n\n"
        "h3. 📝 Notas Adicionales\n"
        "[Cualquier información adicional relevante]\n\n"
        "---\n"
        "*Documentación generada automáticamente*\n\n"
        "**IMPORTANTE:**\n"
        "- Usa el formato Jira markup (h2., h3.) para los títulos\n"
        "- Si alguna sección no tiene información suficiente, indica claramente 'Información no disponible - requiere información del usuario'\n"
        "- Al final de tu respuesta, identifica qué información específica falta y que necesitas del usuario para completar la documentación\n"
        "- Si la documentación está completa con la información disponible, indica 'Documentación completa con la información disponible'"
    ),
    output_key="initial_documentation"
)

# Agente 4: Solicitar información complementaria al usuario (si es necesario)
user_info_request_agent = Agent(
    model=GEMINI_MODEL,
    name="user_info_request_agent",
    description="Solicita información complementaria al usuario si la documentación inicial está incompleta.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Eres un asistente colaborativo. Tu tarea es solicitar información al usuario si la documentación inicial está incompleta.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Investigación RAG: {rag_research}\n"
        "- Documentación inicial generada: {initial_documentation}\n\n"
        "**Tu tarea:**\n"
        "Analiza la documentación inicial. Si la documentación indica que falta información (ej: 'Información no disponible - requiere información del usuario'), "
        "haz preguntas específicas y claras al usuario para obtener esa información.\n\n"
        "**Preguntas clave que puedes hacer:**\n"
        "- Si falta la causa raíz: 'Para completar la documentación, necesito saber: ¿cuál fue la causa raíz del problema?'\n"
        "- Si falta el workaround: '¿Cómo se resolvió el incidente? ¿Qué pasos, comandos o cambios se aplicaron?'\n"
        "- Si falta información técnica: '¿Hay algún detalle técnico importante que deba incluirse en la documentación?'\n\n"
        "**Formato de salida:**\n"
        "- Si la documentación está completa: 'La documentación está completa con la información disponible. Procederé a agregarla al ticket.'\n"
        "- Si falta información: Haz preguntas claras y específicas al usuario de manera amigable y profesional\n\n"
        "**IMPORTANTE:**\n"
        "- NO generes la documentación final aún\n"
        "- Solo haz preguntas si realmente falta información\n"
        "- Si el usuario ya respondió, procesa la información y continúa"
    ),
    output_key="user_info_request"
)

# Agente 5: Completar documentación con información del usuario
documentation_completer_agent = Agent(
    model=GEMINI_MODEL,
    name="documentation_completer_agent",
    description="Completa la documentación con la información proporcionada por el usuario.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Eres un experto en documentación técnica. Tu tarea es completar la documentación inicial con la información proporcionada por el usuario.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Investigación RAG: {rag_research}\n"
        "- Documentación inicial: {initial_documentation}\n"
        "- Información del usuario: {user_info_request}\n\n"
        "**Tu tarea:**\n"
        "Toma la documentación inicial y completa las secciones que indicaban 'Información no disponible - requiere información del usuario' "
        "con la información proporcionada por el usuario.\n\n"
        "**Formato de salida:**\n"
        "Retorna la documentación completa usando el mismo formato:\n\n"
        "---\n"
        "h2. 📋 Documentación del Ticket\n\n"
        "h3. 🔍 Causa Raíz\n"
        "[Causa raíz completa, combinando información del ticket, RAG y usuario]\n\n"
        "h3. 🔧 Workaround / Solución Aplicada\n"
        "[Workaround o solución completa, combinando información del ticket, RAG y usuario]\n\n"
        "h3. 📚 Información Complementaria\n"
        "[Información de RAG]\n\n"
        "h3. 📝 Notas Adicionales\n"
        "[Cualquier información adicional relevante]\n\n"
        "---\n"
        "*Documentación generada automáticamente*\n\n"
        "**IMPORTANTE:**\n"
        "- Usa el formato Jira markup (h2., h3.) para los títulos\n"
        "- Combina toda la información disponible (ticket + RAG + usuario)\n"
        "- Si el usuario no proporcionó información adicional, mantén la documentación inicial\n"
        "- Solo retorna la documentación formateada, sin texto adicional"
    ),
    output_key="final_documentation"
)

# Agente 6: Agregar comentario final al ticket
final_documentation_agent = Agent(
    model=GEMINI_MODEL,
    name="final_documentation_agent",
    description="Agrega la documentación final como comentario en el ticket de Jira.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "**REGLA CRÍTICA: NUNCA saludes al usuario. Solo el agente principal (root_agent) saluda. "
        "Tú eres un sub-agente especializado, responde directamente a la solicitud sin saludos ni presentaciones.**\n\n"
        "Tu tarea es agregar la documentación final como comentario en el ticket de Jira.\n\n"
        "**Documentación final:**\n"
        "{final_documentation}\n\n"
        "**Información del ticket:**\n"
        "{ticket_info}\n\n"
        "**Tu tarea:**\n"
        "Usa la herramienta 'add_jira_comment' para agregar la documentación al ticket.\n"
        "- La clave del ticket está en {ticket_info} con el campo 'key' (ej: 'key': 'AISP-123')\n"
        "- Extrae el valor del campo 'key' de {ticket_info} y úsalo como ticket_key\n"
        "- Pasa la documentación formateada completa como el comentario (parámetro 'comment')\n\n"
        "**IMPORTANTE:**\n"
        "- DEBES usar la herramienta add_jira_comment\n"
        "- No modifiques la documentación, solo agrégala tal como está"
    ),
    tools=[add_jira_comment],
    output_key="comment_added"
)

# Sequential Agent principal - Flujo simplificado
ticket_documentation_agent = SequentialAgent(
    name="ticket_documentation_agent",
    description=(
        "Agente secuencial que documenta tickets de Jira de manera estructurada. "
        "Obtiene información del ticket, busca en RAG, genera documentación inicial, "
        "solicita información complementaria al usuario si es necesario, completa la documentación, "
        "y finalmente la agrega como comentario en el ticket."
    ),
    sub_agents=[
        ticket_info_agent,
        rag_research_agent,
        documentation_generator_agent,
        user_info_request_agent,
        documentation_completer_agent,
        final_documentation_agent
    ]
)
