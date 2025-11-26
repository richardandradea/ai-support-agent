import os
from typing import Optional, Dict, Any, List
from jira import JIRA
from support_agent.core.logger import get_logger

logger = get_logger()

def create_jira_ticket(
    summary: str,
    description: str,
    issue_type: str = "Error",
    project_key: str = "AISP"
) -> Dict[str, Any]:
    """
    Crea un ticket en Jira.
    
    Args:
        project_key: Clave del proyecto en Jira (ej: 'AISP')
        summary: Resumen/título del ticket
        description: Descripción detallada del ticket
        issue_type: Tipo de issue (default: 'Task')
    
    Returns:
        Dict con información del ticket creado, incluyendo 'key' y 'id'
    
    Raises:
        Exception: Si hay error al crear el ticket
    """
    # Obtener credenciales de variables de entorno
    jira_url = os.getenv('JIRA_URL')
    jira_email = os.getenv('JIRA_EMAIL')
    jira_api_token = os.getenv('JIRA_API_TOKEN')
    
    if not all([jira_url, jira_email, jira_api_token]):
        logger.error("Faltan credenciales de Jira", 
                    jira_url=bool(jira_url), 
                    jira_email=bool(jira_email), 
                    jira_api_token=bool(jira_api_token))
        raise ValueError(
            "Faltan credenciales de Jira. Configura las variables de entorno: "
            "JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN"
        )
    
    logger.log_function_call("create_jira_ticket", {
        'project_key': project_key,
        'issue_type': issue_type,
        'summary': summary[:50] + "..." if len(summary) > 50 else summary
    })
    
    # Conectar a Jira
    logger.debug("Conectando a Jira", server=jira_url)
    jira = JIRA(
        server=jira_url,
        basic_auth=(jira_email, jira_api_token)
    )
    
    # Construir el diccionario de campos para el ticket
    issue_dict = {
        'project': {'key': project_key},
        'summary': summary,
        'description': description,
        'issuetype': {'name': issue_type}
    }
    # Crear el ticket
    try:
        logger.info("Creando ticket en Jira", project=project_key, issue_type=issue_type)
        new_issue = jira.create_issue(fields=issue_dict)
        
        logger.info("Ticket creado exitosamente", 
                   ticket_key=new_issue.key, 
                   url=f"{jira_url}/browse/{new_issue.key}")
        
        return {
            'key': new_issue.key,
            'url': f"{jira_url}/browse/{new_issue.key}"
        }
    except Exception as e:
        logger.error("Error al crear ticket en Jira", error=e, 
                    project=project_key, issue_type=issue_type)
        raise Exception(f"Error al crear ticket en Jira: {str(e)}")


def get_jira_ticket(ticket_key: str) -> Dict[str, Any]:
    """
    Busca y obtiene información de un ticket en Jira.
    
    Args:
        ticket_key: Clave del ticket en Jira (ej: 'AISP-123')
    
    Returns:
        Dict con información del ticket, incluyendo:
        - key: Clave del ticket
        - summary: Resumen/título
        - description: Descripción
        - status: Estado actual
        - assignee: Usuario asignado
        - reporter: Usuario que reportó
        - priority: Prioridad
        - issue_type: Tipo de issue
        - created: Fecha de creación
        - updated: Fecha de última actualización
        - url: URL del ticket
    
    Raises:
        Exception: Si hay error al buscar el ticket o si no existe
    """
    # Obtener credenciales de variables de entorno
    jira_url = os.getenv('JIRA_URL')
    jira_email = os.getenv('JIRA_EMAIL')
    jira_api_token = os.getenv('JIRA_API_TOKEN')
    
    if not all([jira_url, jira_email, jira_api_token]):
        raise ValueError(
            "Faltan credenciales de Jira. Configura las variables de entorno: "
            "JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN"
        )
    
    logger.log_function_call("get_jira_ticket", {'ticket_key': ticket_key})
    
    # Conectar a Jira
    jira = JIRA(
        server=jira_url,
        basic_auth=(jira_email, jira_api_token)
    )
    
    try:
        # Buscar el ticket
        logger.debug("Buscando ticket", ticket_key=ticket_key)
        issue = jira.issue(ticket_key)
        
        logger.info("Ticket encontrado", ticket_key=ticket_key, status=issue.fields.status.name)
        
        # Extraer información relevante
        return {
            'key': issue.key,
            'summary': issue.fields.summary,
            'description': issue.fields.description or '',
            'status': issue.fields.status.name,
            'assignee': issue.fields.assignee.displayName if issue.fields.assignee else None,
            'reporter': issue.fields.reporter.displayName if issue.fields.reporter else None,
            'priority': issue.fields.priority.name if issue.fields.priority else None,
            'issue_type': issue.fields.issuetype.name,
            'created': issue.fields.created,
            'updated': issue.fields.updated
        }
    except Exception as e:
        logger.error("Error al buscar ticket en Jira", error=e, ticket_key=ticket_key)
        raise Exception(f"Error al buscar ticket {ticket_key} en Jira: {str(e)}")


def list_jira_tickets(jql: str, max_results: int = 5) -> List[Dict[str, Any]]:
    """
    Lista tickets en Jira usando una consulta JQL (Jira Query Language).
    
    Args:
        jql: Consulta JQL para filtrar tickets (ej: 'project = AISP AND status = Open')
        max_results: Número máximo de resultados a retornar (default: 50, máximo recomendado: 100)
    
    Returns:
        Lista de diccionarios con información de cada ticket, incluyendo:
        - key: Clave del ticket
        - summary: Resumen/título
        - status: Estado actual
        - assignee: Usuario asignado
        - reporter: Usuario que reportó
        - priority: Prioridad
        - issue_type: Tipo de issue
        - created: Fecha de creación
        - updated: Fecha de última actualización
        - url: URL del ticket
    
    Raises:
        Exception: Si hay error al ejecutar la consulta JQL
    
    Ejemplos de JQL:
        - 'project = AISP'
        - 'project = AISP AND status = Open'
        - 'assignee = currentUser() AND status != Done'
        - 'created >= -7d ORDER BY created DESC'
    """
    # Obtener credenciales de variables de entorno
    jira_url = os.getenv('JIRA_URL')
    jira_email = os.getenv('JIRA_EMAIL')
    jira_api_token = os.getenv('JIRA_API_TOKEN')
    
    logger.log_function_call("list_jira_tickets", {'jql': jql, 'max_results': max_results})
    logger.debug("Ejecutando consulta JQL", jql=jql, max_results=max_results)
    
    if not all([jira_url, jira_email, jira_api_token]):
        raise ValueError(
            "Faltan credenciales de Jira. Configura las variables de entorno: "
            "JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN"
        )
    
    # Conectar a Jira
    jira = JIRA(
        server=jira_url,
        basic_auth=(jira_email, jira_api_token)
    )
    
    try:
        # Ejecutar consulta JQL
        logger.debug("Ejecutando búsqueda JQL", jql=jql)
        issues = jira.search_issues(jql, maxResults=max_results)
        
        logger.info("Consulta JQL ejecutada", 
                   jql=jql, 
                   results_count=len(issues), 
                   max_results=max_results)
        
        # Formatear resultados
        results = []
        for issue in issues:
            results.append({
                'key': issue.key,
                'summary': issue.fields.summary,
                'status': issue.fields.status.name,
                'assignee': issue.fields.assignee.displayName if issue.fields.assignee else None,
                'reporter': issue.fields.reporter.displayName if issue.fields.reporter else None,
                'priority': issue.fields.priority.name if issue.fields.priority else None,
                'issue_type': issue.fields.issuetype.name,
                'created': issue.fields.created,
                'updated': issue.fields.updated,
                'url': f"{jira_url}/browse/{issue.key}"
            })
        
        return results
    except Exception as e:
        logger.error("Error al ejecutar consulta JQL", error=e, jql=jql)
        raise Exception(f"Error al ejecutar consulta JQL en Jira: {str(e)}")


def add_jira_comment(ticket_key: str, comment: str) -> Dict[str, Any]:
    """
    Agrega un comentario a un ticket en Jira.
    
    Args:
        ticket_key: Clave del ticket en Jira (ej: 'AISP-123')
        comment: Contenido del comentario a agregar
    
    Returns:
        Dict con información del comentario agregado, incluyendo 'id' y 'url'
    
    Raises:
        Exception: Si hay error al agregar el comentario
    """
    # Obtener credenciales de variables de entorno
    jira_url = os.getenv('JIRA_URL')
    jira_email = os.getenv('JIRA_EMAIL')
    jira_api_token = os.getenv('JIRA_API_TOKEN')
    
    if not all([jira_url, jira_email, jira_api_token]):
        raise ValueError(
            "Faltan credenciales de Jira. Configura las variables de entorno: "
            "JIRA_URL, JIRA_EMAIL, JIRA_API_TOKEN"
        )
    
    # Conectar a Jira
    jira = JIRA(
        server=jira_url,
        basic_auth=(jira_email, jira_api_token)
    )
    
    logger.log_function_call("add_jira_comment", {
        'ticket_key': ticket_key,
        'comment_length': len(comment)
    })
    
    try:
        # Agregar comentario usando el método correcto de la biblioteca jira
        logger.debug("Agregando comentario al ticket", ticket_key=ticket_key)
        new_comment = jira.add_comment(ticket_key, comment)
        
        logger.info("Comentario agregado exitosamente", 
                   ticket_key=ticket_key, 
                   comment_id=new_comment.id)
        
        return {
            'id': new_comment.id,
            'ticket_key': ticket_key,
            'url': f"{jira_url}/browse/{ticket_key}"
        }
    except Exception as e:
        logger.error("Error al agregar comentario al ticket", error=e, ticket_key=ticket_key)
        raise Exception(f"Error al agregar comentario al ticket {ticket_key} en Jira: {str(e)}")

