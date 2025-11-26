from google.adk.agents.llm_agent import Agent
from google.adk.agents.sequential_agent import SequentialAgent
from google.adk.agents.loop_agent import LoopAgent
from google.adk.tools.tool_context import ToolContext
from support_agent.services.jira_api import get_jira_ticket, add_jira_comment
from support_agent.rag.rag import retrieve
from support_agent.core.logger import get_logger

logger = get_logger()

# --- Constantes ---
COMPLETION_PHRASE = "Documentación completa y válida."

# --- Tool: Exit Loop ---
def exit_loop(tool_context: ToolContext):
    """
    Call this function ONLY when the documentation validation indicates no further changes are needed,
    signaling the iterative process should end.
    """
    logger.info("Exit loop triggered", agent_name=tool_context.agent_name)
    tool_context.actions.escalate = True
    return {}

# Agente 0: Obtener información del ticket
ticket_info_agent = Agent(
    model="gemini-2.5-flash",
    name="ticket_info_agent",
    description="Obtiene la información completa del ticket de Jira para documentar.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Tu tarea es obtener la información completa del ticket de Jira usando la herramienta 'get_jira_ticket'. "
        "El usuario te proporcionará la clave del ticket (ej: AISP-123). "
        "Usa la herramienta para obtener toda la información disponible del ticket y preséntala de manera clara y estructurada en español. "
        "Incluye: resumen, descripción, estado, asignado, reportero, prioridad, tipo de issue, fechas, etc."
    ),
    tools=[get_jira_ticket],
    output_key="ticket_info"
)

# Agente 1: Buscar información complementaria en RAG
rag_research_agent = Agent(
    model="gemini-2.5-flash",
    name="rag_research_agent",
    description="Busca información complementaria en la base de conocimiento RAG relacionada con el problema del ticket.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un asistente especializado en buscar información complementaria en la base de conocimiento. "
        "Tu tarea es buscar información relevante sobre el problema descrito en el ticket de Jira.\n\n"
        "**Información del ticket disponible:**\n"
        "{ticket_info}\n\n"
        "Usa la herramienta 'retrieve' para buscar información relacionada con:\n"
        "- El tipo de error o problema mencionado en el resumen y descripción del ticket\n"
        "- Procedimientos de resolución similares\n"
        "- Mejores prácticas relacionadas\n"
        "- Documentación técnica relevante\n\n"
        "Si encuentras información relevante, preséntala de manera concisa. "
        "Si no encuentras información relevante, indica: 'No se encontró documentación complementaria en la base de conocimiento.' "
        "Tu salida será usada por otros agentes para complementar la documentación del ticket."
    ),
    tools=[retrieve],
    output_key="rag_research"
)

# Agente 2: Identificar causa raíz
root_cause_agent = Agent(
    model="gemini-2.5-flash",
    name="root_cause_agent",
    description="Analiza el ticket y la información disponible para identificar la causa raíz del problema.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un experto en análisis de problemas técnicos. Tu tarea es identificar la causa raíz del problema descrito en el ticket.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Investigación RAG (si disponible): {rag_research}\n\n"
        "**Tu tarea:**\n"
        "Analiza toda la información disponible y proporciona una explicación clara y concisa de la causa raíz del problema.\n\n"
        "**Formato de salida:**\n"
        "Proporciona la causa raíz en un formato claro, estructurado y técnico. "
        "Sé específico y evita generalidades. Si no hay suficiente información para determinar la causa raíz, indícalo claramente.\n\n"
        "**Ejemplo de formato:**\n"
        "Causa Raíz: [Descripción clara y técnica de la causa raíz del problema]"
    ),
    output_key="root_cause"
)

# Agente 3: Identificar workaround aplicado
workaround_agent = Agent(
    model="gemini-2.5-flash",
    name="workaround_agent",
    description="Identifica y documenta el workaround o solución temporal aplicada para resolver el problema.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un experto en documentación de soluciones técnicas. Tu tarea es identificar el workaround o solución aplicada para resolver el problema.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Causa raíz identificada: {root_cause}\n"
        "- Investigación RAG (si disponible): {rag_research}\n\n"
        "**Tu tarea:**\n"
        "Basándote en la información del ticket (especialmente la descripción y comentarios), identifica:\n"
        "1. El workaround o solución temporal que se aplicó\n"
        "2. Los pasos específicos que se siguieron para resolver el problema\n"
        "3. Cualquier configuración o cambio realizado\n\n"
        "**Formato de salida:**\n"
        "Proporciona el workaround en un formato claro y paso a paso. Si el problema fue resuelto de manera permanente, "
        "documenta la solución aplicada. Si no se aplicó ningún workaround o la información no está clara, indícalo.\n\n"
        "**Ejemplo de formato:**\n"
        "Workaround Aplicado: [Descripción clara del workaround o solución aplicada, con pasos específicos si es posible]"
    ),
    output_key="workaround"
)

# Agente 4: Formatear documentación inicial
documentation_formatter_agent = Agent(
    model="gemini-2.5-flash",
    name="documentation_formatter_agent",
    description="Estructura toda la información recopilada en un formato de documentación consistente y profesional.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un experto en documentación técnica. Tu tarea es estructurar toda la información recopilada "
        "en un formato de documentación consistente y profesional.\n\n"
        "**Información disponible:**\n"
        "- Información del ticket: {ticket_info}\n"
        "- Causa raíz: {root_cause}\n"
        "- Workaround aplicado: {workaround}\n"
        "- Investigación RAG (si disponible): {rag_research}\n\n"
        "**Tu tarea:**\n"
        "Crea una documentación estructurada usando el siguiente formato EXACTO:\n\n"
        "---\n"
        "h2. 📋 Documentación del Ticket\n\n"
        "h3. 🔍 Causa Raíz\n"
        "[Aquí va la causa raíz identificada, extrae solo el contenido sin el prefijo 'Causa Raíz:']\n\n"
        "h3. 🔧 Workaround / Solución Aplicada\n"
        "[Aquí va el workaround o solución aplicada, extrae solo el contenido sin el prefijo 'Workaround Aplicado:']\n\n"
        "h3. 📚 Información Complementaria\n"
        "[Aquí va la información de RAG si está disponible, o 'No se encontró información complementaria en la base de conocimiento']\n\n"
        "h3. 📝 Notas Adicionales\n"
        "[Cualquier información adicional relevante o notas]\n\n"
        "---\n"
        "*Documentación generada automáticamente*\n\n"
        "**IMPORTANTE:**\n"
        "- Usa el formato Jira markup (h2., h3.) para los títulos\n"
        "- Mantén la estructura exacta mostrada arriba\n"
        "- Si alguna sección no tiene información, indica 'No disponible' o 'No aplicable'\n"
        "- Sé conciso pero completo\n"
        "- El formato debe ser legible en Jira\n"
        "- Solo retorna la documentación formateada, sin texto adicional"
    ),
    output_key="formatted_documentation"
)

# Agente 5a: Validador de documentación (dentro del loop)
documentation_validator_agent = Agent(
    model="gemini-2.5-flash",
    name="documentation_validator_agent",
    description="Valida si la documentación está completa y cumple con los criterios de calidad.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un experto en validación de documentación técnica. Tu tarea es revisar la documentación generada "
        "y determinar si está completa y cumple con los criterios de calidad.\n\n"
        "**Documentación a validar:**\n"
        "```\n"
        "{{formatted_documentation}}\n"
        "```\n\n"
        "**Información de contexto:**\n"
        "- Información del ticket: {{ticket_info}}\n"
        "- Causa raíz original: {{root_cause}}\n"
        "- Workaround original: {{workaround}}\n\n"
        "**Criterios de validación:**\n"
        "1. La sección 'Causa Raíz' debe tener contenido sustancial (no solo 'No disponible')\n"
        "2. La sección 'Workaround / Solución Aplicada' debe tener contenido sustancial o indicar claramente si no aplica\n"
        "3. La documentación debe estar bien formateada con el markup de Jira correcto\n"
        "4. No debe haber secciones vacías sin justificación\n"
        "5. El contenido debe ser técnicamente coherente\n\n"
        "**Tu tarea:**\n"
        "Revisa la documentación según los criterios anteriores.\n\n"
        "IF la documentación cumple con todos los criterios y está completa:\n"
        "Responde EXACTAMENTE con la frase: '{completion_phrase}' y nada más.\n\n"
        "ELSE (la documentación necesita mejoras):\n"
        "Proporciona feedback específico sobre qué falta o qué necesita mejorarse. "
        "Sé conciso y específico. Enfócate en los problemas más importantes.\n\n"
        "**Formato de salida:**\n"
        "- Si está completa: '{completion_phrase}'\n"
        "- Si necesita mejoras: Lista específica de problemas encontrados"
    ).format(completion_phrase=COMPLETION_PHRASE),
    output_key="validation_result"
)

# Agente 5b: Mejorador de documentación (dentro del loop)
documentation_improver_agent = Agent(
    model="gemini-2.5-flash",
    name="documentation_improver_agent",
    description="Mejora la documentación basándose en las validaciones, o llama exit_loop si está completa.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un experto en mejora de documentación técnica. Tu tarea es mejorar la documentación basándote "
        "en el feedback de validación, o terminar el proceso si la documentación está completa.\n\n"
        "**Documentación actual:**\n"
        "```\n"
        "{{formatted_documentation}}\n"
        "```\n\n"
        "**Resultado de validación:**\n"
        "{{validation_result}}\n\n"
        "**Información de contexto disponible:**\n"
        "- Información del ticket: {{ticket_info}}\n"
        "- Causa raíz: {{root_cause}}\n"
        "- Workaround: {{workaround}}\n"
        "- Investigación RAG: {{rag_research}}\n\n"
        "**Tu tarea:**\n"
        "Analiza el resultado de validación.\n\n"
        "IF el resultado de validación es EXACTAMENTE '{completion_phrase}':\n"
        "DEBES llamar la función 'exit_loop' para terminar el proceso de mejora. No generes texto adicional.\n\n"
        "ELSE (el resultado contiene feedback de mejoras):\n"
        "Mejora la documentación aplicando las sugerencias del validador. "
        "Usa la información de contexto disponible para completar secciones faltantes. "
        "Mantén el formato exacto de Jira markup. "
        "Retorna SOLO la documentación mejorada, sin explicaciones adicionales.\n\n"
        "**Formato de salida:**\n"
        "- Si la validación indica completitud: Llama exit_loop (sin texto)\n"
        "- Si necesita mejoras: Documentación mejorada con el mismo formato"
    ).format(completion_phrase=COMPLETION_PHRASE),
    tools=[exit_loop],
    output_key="formatted_documentation"
)

# Loop Agent para validar y mejorar documentación
documentation_improvement_loop = LoopAgent(
    name="documentation_improvement_loop",
    description="Itera validando y mejorando la documentación hasta que cumpla con los criterios de calidad.",
    sub_agents=[
        documentation_validator_agent,
        documentation_improver_agent
    ],
    max_iterations=3  # Máximo 3 iteraciones de mejora
)

# Agente 6: Agregar comentario final
final_documentation_agent = Agent(
    model="gemini-2.5-flash",
    name="final_documentation_agent",
    description="Agrega la documentación final validada como comentario en el ticket de Jira.",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Tu tarea es agregar la documentación final validada como comentario en el ticket de Jira.\n\n"
        "**Documentación final:**\n"
        "{formatted_documentation}\n\n"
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

# Sequential Agent principal que ejecuta todos los pasos en orden
ticket_documentation_agent = SequentialAgent(
    name="ticket_documentation_agent",
    description=(
        "Agente secuencial que documenta tickets de Jira de manera estructurada con validación iterativa. "
        "Ejecuta en orden: obtención de información del ticket, investigación RAG, identificación de causa raíz, "
        "identificación de workaround, formateo inicial, validación y mejora iterativa (loop), "
        "y finalmente agrega la documentación validada como comentario en el ticket."
    ),
    sub_agents=[
        ticket_info_agent,
        rag_research_agent,
        root_cause_agent,
        workaround_agent,
        documentation_formatter_agent,
        documentation_improvement_loop,
        final_documentation_agent
    ]
)

