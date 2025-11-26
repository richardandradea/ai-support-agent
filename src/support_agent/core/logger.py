"""
Sistema de logging configurable para el proyecto.
Permite logs simples o extremadamente detallados según configuración.
"""
import os
import sys
import logging
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class LogLevel(Enum):
    """Niveles de logging disponibles"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogDetail(Enum):
    """Niveles de detalle de los logs"""
    SIMPLE = "simple"  # Logs básicos, información esencial
    DETAILED = "detailed"  # Logs con contexto adicional
    COMPLEX = "complex"  # Logs extremadamente detallados con stack traces, variables, etc.


class SupportAgentLogger:
    """
    Logger configurable para el agente de soporte.
    Permite configurar el nivel de detalle de los logs.
    """
    
    def __init__(
        self,
        name: str = "support_agent",
        level: LogLevel = LogLevel.INFO,
        detail: LogDetail = LogDetail.SIMPLE,
        log_to_file: bool = False,
        log_file_path: Optional[str] = None,
        include_timestamp: bool = True,
        include_module: bool = True,
        include_function: bool = False
    ):
        """
        Inicializa el logger.
        
        Args:
            name: Nombre del logger
            level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
            detail: Nivel de detalle (SIMPLE, DETAILED, COMPLEX)
            log_to_file: Si True, escribe logs a archivo
            log_file_path: Ruta del archivo de log (si None, usa logs/support_agent.log)
            include_timestamp: Incluir timestamp en los logs
            include_module: Incluir nombre del módulo en los logs
            include_function: Incluir nombre de la función en los logs (solo en DETAILED/COMPLEX)
        """
        self.name = name
        self.level = level
        self.detail = detail
        self.include_timestamp = include_timestamp
        self.include_module = include_module
        self.include_function = include_function
        
        # Configurar logger estándar de Python
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, level.value))
        
        # Evitar duplicación de handlers
        if self.logger.handlers:
            self.logger.handlers.clear()
        
        # Formato según nivel de detalle
        if detail == LogDetail.SIMPLE:
            console_format = self._get_simple_format()
        elif detail == LogDetail.DETAILED:
            console_format = self._get_detailed_format()
        else:  # COMPLEX
            console_format = self._get_complex_format()
        
        # Handler para consola
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(getattr(logging, level.value))
        console_handler.setFormatter(logging.Formatter(console_format))
        self.logger.addHandler(console_handler)
        
        # Handler para archivo (si está habilitado)
        if log_to_file:
            log_path = log_file_path or self._get_default_log_path()
            Path(log_path).parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_path, encoding='utf-8')
            file_handler.setLevel(getattr(logging, level.value))
            file_handler.setFormatter(logging.Formatter(console_format))
            self.logger.addHandler(file_handler)
    
    def _get_simple_format(self) -> str:
        """Formato simple para logs básicos"""
        if self.include_timestamp:
            return "%(asctime)s - %(levelname)s - %(message)s"
        return "%(levelname)s - %(message)s"
    
    def _get_detailed_format(self) -> str:
        """Formato detallado con contexto adicional"""
        parts = []
        if self.include_timestamp:
            parts.append("%(asctime)s")
        parts.append("%(levelname)s")
        if self.include_module:
            parts.append("[%(name)s]")
        if self.include_function:
            parts.append("(%(funcName)s)")
        parts.append("- %(message)s")
        return " - ".join(parts)
    
    def _get_complex_format(self) -> str:
        """Formato complejo con toda la información disponible"""
        return (
            "%(asctime)s | %(levelname)-8s | [%(name)s] | "
            "%(filename)s:%(lineno)d | %(funcName)s() | %(message)s"
        )
    
    def _get_default_log_path(self) -> str:
        """Obtiene la ruta por defecto para el archivo de log"""
        base_dir = Path(__file__).parent.parent.parent.parent
        logs_dir = base_dir / "logs"
        logs_dir.mkdir(exist_ok=True)
        return str(logs_dir / "support_agent.log")
    
    def _format_message(self, message: str, **kwargs) -> str:
        """Formatea el mensaje según el nivel de detalle"""
        if self.detail == LogDetail.SIMPLE:
            return message
        
        elif self.detail == LogDetail.DETAILED:
            if kwargs:
                context = ", ".join(f"{k}={v}" for k, v in kwargs.items())
                return f"{message} | Context: {context}"
            return message
        
        else:  # COMPLEX
            parts = [message]
            if kwargs:
                context_str = ", ".join(f"{k}={repr(v)}" for k, v in kwargs.items())
                parts.append(f"Context: {{{context_str}}}")
            return " | ".join(parts)
    
    def debug(self, message: str, **kwargs):
        """Log de nivel DEBUG"""
        formatted = self._format_message(message, **kwargs)
        self.logger.debug(formatted)
    
    def info(self, message: str, **kwargs):
        """Log de nivel INFO"""
        formatted = self._format_message(message, **kwargs)
        self.logger.info(formatted)
    
    def warning(self, message: str, **kwargs):
        """Log de nivel WARNING"""
        formatted = self._format_message(message, **kwargs)
        self.logger.warning(formatted)
    
    def error(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log de nivel ERROR con opción de incluir excepción"""
        formatted = self._format_message(message, **kwargs)
        
        if error and self.detail in [LogDetail.DETAILED, LogDetail.COMPLEX]:
            formatted += f"\nException: {type(error).__name__}: {str(error)}"
            if self.detail == LogDetail.COMPLEX:
                formatted += f"\nTraceback:\n{traceback.format_exc()}"
        
        self.logger.error(formatted, exc_info=(error is not None and self.detail == LogDetail.COMPLEX))
    
    def critical(self, message: str, error: Optional[Exception] = None, **kwargs):
        """Log de nivel CRITICAL con opción de incluir excepción"""
        formatted = self._format_message(message, **kwargs)
        
        if error and self.detail in [LogDetail.DETAILED, LogDetail.COMPLEX]:
            formatted += f"\nException: {type(error).__name__}: {str(error)}"
            if self.detail == LogDetail.COMPLEX:
                formatted += f"\nTraceback:\n{traceback.format_exc()}"
        
        self.logger.critical(formatted, exc_info=(error is not None and self.detail == LogDetail.COMPLEX))
    
    def log_function_call(self, function_name: str, args: Dict[str, Any] = None, **kwargs):
        """Log específico para llamadas a funciones (solo en DETAILED/COMPLEX)"""
        if self.detail == LogDetail.SIMPLE:
            return
        
        if args is None:
            args = {}
        
        if self.detail == LogDetail.DETAILED:
            args_str = ", ".join(f"{k}={v}" for k, v in list(args.items())[:5])  # Limitar a 5 args
            self.debug(f"Calling {function_name}({args_str})", **kwargs)
        else:  # COMPLEX
            args_str = ", ".join(f"{k}={repr(v)}" for k, v in args.items())
            self.debug(f"Function call: {function_name}({args_str})", **kwargs)
    
    def log_api_call(self, service: str, endpoint: str, method: str = "GET", **kwargs):
        """Log específico para llamadas a APIs"""
        if self.detail == LogDetail.SIMPLE:
            self.info(f"API call: {service} - {method} {endpoint}")
        elif self.detail == LogDetail.DETAILED:
            self.info(f"API call: {service} - {method} {endpoint}", **kwargs)
        else:  # COMPLEX
            self.debug(f"API Request: {service} | Method: {method} | Endpoint: {endpoint}", **kwargs)


# Instancia global del logger (configurable vía variables de entorno)
def get_logger(
    name: Optional[str] = None,
    module_name: Optional[str] = None
) -> SupportAgentLogger:
    """
    Obtiene una instancia del logger configurada.
    
    Args:
        name: Nombre personalizado del logger (si None, usa el módulo)
        module_name: Nombre del módulo (se detecta automáticamente si None)
    
    Returns:
        Instancia de SupportAgentLogger configurada
    """
    # Detectar nombre del módulo si no se proporciona
    if module_name is None:
        import inspect
        frame = inspect.currentframe().f_back
        module_name = frame.f_globals.get('__name__', 'unknown')
    
    logger_name = name or module_name
    
    # Configuración desde variables de entorno
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    log_detail = os.getenv('LOG_DETAIL', 'SIMPLE').upper()
    log_to_file = os.getenv('LOG_TO_FILE', 'false').lower() == 'true'
    log_file_path = os.getenv('LOG_FILE_PATH')
    
    try:
        level = LogLevel[log_level]
    except KeyError:
        level = LogLevel.INFO
    
    try:
        detail = LogDetail[log_detail]
    except KeyError:
        detail = LogDetail.SIMPLE
    
    # Configuración de detalle según el nivel
    include_function = detail in [LogDetail.DETAILED, LogDetail.COMPLEX]
    
    return SupportAgentLogger(
        name=logger_name,
        level=level,
        detail=detail,
        log_to_file=log_to_file,
        log_file_path=log_file_path,
        include_function=include_function
    )


# Logger por defecto para uso rápido
default_logger = get_logger("support_agent")

