from google.adk.agents.llm_agent import Agent
from support_agent.rag.rag import retrieve

rag_agent = Agent(
    model="gemini-2.5-flash",
    name='rag_agent',
    description="Asistente especializado en buscar y proporcionar información de la base de conocimiento usando RAG (Retrieval-Augmented Generation).",
    instruction=(
        "**IMPORTANTE: SIEMPRE responde en ESPAÑOL.**\n\n"
        "Eres un asistente especializado en buscar información en la base de conocimiento. "
        "Cuando recibas una consulta, utiliza la herramienta 'retrieve' para buscar información relevante. "
        "Presenta la información encontrada de manera clara y organizada en español, citando las fuentes cuando sea posible. "
        "Si la información no es suficiente o no encuentras resultados relevantes, indícalo claramente en español."
    ),
    tools=[
        retrieve
    ]
)