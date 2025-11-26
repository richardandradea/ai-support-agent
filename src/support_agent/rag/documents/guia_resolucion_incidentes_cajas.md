# Guía de Resolución de Incidentes de Cajas

Esta guía documenta los procedimientos para resolver diferentes tipos de incidentes relacionados con sistemas de cajas, incluyendo análisis de causa raíz y workarounds aplicables.

---

## 📋 Tabla de Contenidos

1. [Incidentes de Caja Lenta](#incidentes-de-caja-lenta)
2. [Incidentes de Caja Bloqueada](#incidentes-de-caja-bloqueada)
3. [Incidentes de Caja con Errores de Conexión](#incidentes-de-caja-con-errores-de-conexión)
4. [Incidentes de Caja con Problemas de Impresión](#incidentes-de-caja-con-problemas-de-impresión)
5. [Incidentes de Caja con Errores de Pago](#incidentes-de-caja-con-errores-de-pago)
6. [Incidentes de Caja con Problemas de Inventario](#incidentes-de-caja-con-problemas-de-inventario)

---

## Incidentes de Caja Lenta

### Síntomas
- La caja tarda más de 5 segundos en procesar transacciones
- La interfaz se congela intermitentemente
- Los reportes tardan más de lo normal en generarse
- Alta utilización de CPU/memoria en el sistema

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Base de datos sobrecargada**: Consultas lentas debido a índices faltantes o tablas fragmentadas
2. **Conexión de red inestable**: Latencia alta entre la caja y el servidor
3. **Recursos del sistema insuficientes**: Memoria RAM o CPU al límite
4. **Procesos en segundo plano**: Actualizaciones o sincronizaciones ejecutándose simultáneamente
5. **Cache lleno**: Sistema de caché sin limpiar por tiempo prolongado

**Procedimiento de Diagnóstico:**
```bash
# Verificar uso de recursos
top -p $(pgrep -f caja_process)

# Verificar conexión de red
ping -c 10 servidor-cajas

# Verificar estado de base de datos
psql -U admin -d cajas_db -c "SELECT pid, state, query FROM pg_stat_activity WHERE state = 'active';"

# Verificar logs de la aplicación
tail -f /var/log/cajas/app.log | grep -i "slow\|timeout\|error"
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Reiniciar el servicio de caja:**
   ```bash
   sudo systemctl restart caja-service
   ```

2. **Limpiar cache del sistema:**
   ```bash
   # Limpiar cache de la aplicación
   rm -rf /var/cache/cajas/*
   
   # Limpiar cache del sistema operativo
   sync && echo 3 | sudo tee /proc/sys/vm/drop_caches
   ```

3. **Deshabilitar sincronizaciones automáticas temporalmente:**
   - Acceder a Configuración → Sincronización
   - Desactivar "Sincronización automática"
   - Programar sincronización manual para horario de menor tráfico

#### Solución Permanente
1. **Optimizar base de datos:**
   ```sql
   -- Reindexar tablas principales
   REINDEX TABLE transacciones;
   REINDEX TABLE productos;
   
   -- Analizar estadísticas
   ANALYZE transacciones;
   ANALYZE productos;
   
   -- Crear índices faltantes
   CREATE INDEX IF NOT EXISTS idx_transacciones_fecha ON transacciones(fecha);
   CREATE INDEX IF NOT EXISTS idx_productos_codigo ON productos(codigo_barras);
   ```

2. **Aumentar recursos del sistema:**
   - Aumentar memoria RAM asignada a la aplicación
   - Configurar límites de recursos en systemd:
     ```ini
     [Service]
     MemoryLimit=2G
     CPUQuota=80%
     ```

3. **Optimizar red:**
   - Verificar y mejorar conexión de red
   - Configurar conexión persistente al servidor
   - Implementar compresión de datos

---

## Incidentes de Caja Bloqueada

### Síntomas
- La caja no responde a ninguna acción del usuario
- Pantalla congelada sin posibilidad de interacción
- Transacción en proceso que no se puede completar ni cancelar
- Sistema operativo responde pero la aplicación no

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Deadlock en base de datos**: Transacciones bloqueadas mutuamente
2. **Proceso de aplicación colgado**: Thread principal bloqueado esperando recurso
3. **Memoria agotada (OOM)**: Sistema sin memoria disponible
4. **Archivo de lock corrupto**: Archivo de bloqueo no liberado correctamente
5. **Problema con dispositivo hardware**: Lector de código de barras o impresora bloqueada

**Procedimiento de Diagnóstico:**
```bash
# Verificar procesos de la aplicación
ps aux | grep caja

# Verificar deadlocks en base de datos
psql -U admin -d cajas_db -c "
SELECT blocked_locks.pid AS blocked_pid,
       blocking_locks.pid AS blocking_pid,
       blocked_activity.usename AS blocked_user,
       blocking_activity.usename AS blocking_user,
       blocked_activity.query AS blocked_statement
FROM pg_catalog.pg_locks blocked_locks
JOIN pg_catalog.pg_stat_activity blocked_activity ON blocked_activity.pid = blocked_locks.pid
JOIN pg_catalog.pg_locks blocking_locks ON blocking_locks.locktype = blocked_locks.locktype
JOIN pg_catalog.pg_stat_activity blocking_activity ON blocking_activity.pid = blocking_locks.pid
WHERE NOT blocked_locks.granted;"

# Verificar memoria disponible
free -h

# Verificar archivos de lock
ls -la /var/lock/cajas/
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Forzar cierre y reinicio de la aplicación:**
   ```bash
   # Encontrar PID del proceso
   PID=$(pgrep -f caja_process)
   
   # Enviar señal SIGTERM (graceful)
   kill -TERM $PID
   
   # Esperar 10 segundos
   sleep 10
   
   # Si no responde, forzar cierre
   if ps -p $PID > /dev/null; then
       kill -KILL $PID
   fi
   
   # Reiniciar servicio
   sudo systemctl restart caja-service
   ```

2. **Liberar locks de base de datos:**
   ```sql
   -- Ver transacciones bloqueadas
   SELECT pid, usename, query, state, wait_event_type, wait_event
   FROM pg_stat_activity
   WHERE state = 'active' AND wait_event_type IS NOT NULL;
   
   -- Terminar transacciones bloqueadas (usar con precaución)
   SELECT pg_terminate_backend(pid)
   FROM pg_stat_activity
   WHERE pid IN (
       SELECT blocked_locks.pid
       FROM pg_catalog.pg_locks blocked_locks
       WHERE NOT blocked_locks.granted
   );
   ```

3. **Eliminar archivos de lock corruptos:**
   ```bash
   # Eliminar locks de la aplicación
   rm -f /var/lock/cajas/*.lock
   
   # Eliminar locks de dispositivos
   sudo fuser -k /dev/ttyUSB0  # Ajustar según dispositivo
   ```

#### Solución Permanente
1. **Implementar timeout en transacciones:**
   ```python
   # En código de la aplicación
   import signal
   
   def timeout_handler(signum, frame):
       raise TimeoutError("Transacción excedió tiempo límite")
   
   signal.signal(signal.SIGALRM, timeout_handler)
   signal.alarm(30)  # 30 segundos timeout
   try:
       # Ejecutar transacción
       resultado = ejecutar_transaccion()
   finally:
       signal.alarm(0)  # Cancelar alarm
   ```

2. **Configurar límites de recursos:**
   ```ini
   # /etc/systemd/system/caja-service.service
   [Service]
   TimeoutStartSec=30
   TimeoutStopSec=30
   Restart=on-failure
   RestartSec=5
   ```

3. **Implementar monitoreo y alertas:**
   - Configurar alertas para procesos bloqueados
   - Monitorear deadlocks en base de datos
   - Alertas de memoria baja

---

## Incidentes de Caja con Errores de Conexión

### Síntomas
- Mensaje "No se puede conectar al servidor"
- Transacciones no se sincronizan
- Timeout en operaciones de red
- Pérdida intermitente de conectividad

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Servidor de cajas no disponible**: Servidor caído o en mantenimiento
2. **Problemas de red**: Router/Switch con problemas, cables desconectados
3. **Firewall bloqueando conexiones**: Reglas de firewall demasiado restrictivas
4. **DNS no resuelve**: Problemas con resolución de nombres
5. **Certificados SSL expirados**: Certificados de seguridad vencidos
6. **Puerto bloqueado**: Puerto de comunicación bloqueado por firewall

**Procedimiento de Diagnóstico:**
```bash
# Verificar conectividad básica
ping servidor-cajas.dominio.com

# Verificar resolución DNS
nslookup servidor-cajas.dominio.com
dig servidor-cajas.dominio.com

# Verificar puerto específico
telnet servidor-cajas.dominio.com 8080
# O con nc
nc -zv servidor-cajas.dominio.com 8080

# Verificar certificado SSL
openssl s_client -connect servidor-cajas.dominio.com:443 -showcerts

# Verificar rutas de red
traceroute servidor-cajas.dominio.com

# Verificar configuración de firewall
sudo iptables -L -n -v
sudo ufw status verbose
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Modo offline temporal:**
   - Activar modo offline en la caja
   - Las transacciones se guardan localmente
   - Sincronizar cuando se restablezca la conexión

2. **Usar IP directa en lugar de DNS:**
   ```bash
   # Editar /etc/hosts
   sudo nano /etc/hosts
   # Agregar línea:
   192.168.1.100 servidor-cajas.dominio.com
   ```

3. **Reiniciar servicios de red:**
   ```bash
   sudo systemctl restart network-manager
   # O en sistemas con systemd-networkd
   sudo systemctl restart systemd-networkd
   ```

4. **Verificar y reiniciar router/switch:**
   - Verificar LEDs de conexión
   - Reiniciar dispositivo de red
   - Verificar cables de red

#### Solución Permanente
1. **Configurar conexión redundante:**
   - Implementar conexión de respaldo (backup link)
   - Configurar failover automático

2. **Optimizar configuración de red:**
   ```bash
   # Aumentar timeout de conexión
   echo "net.ipv4.tcp_keepalive_time = 300" | sudo tee -a /etc/sysctl.conf
   echo "net.ipv4.tcp_keepalive_intvl = 30" | sudo tee -a /etc/sysctl.conf
   echo "net.ipv4.tcp_keepalive_probes = 5" | sudo tee -a /etc/sysctl.conf
   sudo sysctl -p
   ```

3. **Configurar firewall correctamente:**
   ```bash
   # Permitir puerto de cajas
   sudo ufw allow 8080/tcp
   sudo ufw allow from 192.168.1.0/24 to any port 8080
   ```

4. **Implementar monitoreo de conectividad:**
   ```bash
   # Script de monitoreo
   #!/bin/bash
   while true; do
       if ! ping -c 1 servidor-cajas.dominio.com > /dev/null 2>&1; then
           logger "ALERTA: Pérdida de conectividad con servidor de cajas"
           # Enviar notificación
       fi
       sleep 60
   done
   ```

---

## Incidentes de Caja con Problemas de Impresión

### Síntomas
- La impresora no imprime tickets
- Tickets impresos con formato incorrecto
- Impresora reporta errores (papel atascado, sin papel, etc.)
- Impresión lenta o intermitente

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Impresora sin papel o papel atascado**: Problema físico más común
2. **Driver de impresora desactualizado o corrupto**: Drivers incompatibles
3. **Cola de impresión bloqueada**: Trabajos de impresión atascados
4. **Cable USB/conexión defectuoso**: Problemas de hardware
5. **Configuración de impresora incorrecta**: Parámetros mal configurados
6. **Formato de ticket incompatible**: Template de ticket con formato incorrecto

**Procedimiento de Diagnóstico:**
```bash
# Verificar estado de impresora
lpstat -p impresora_cajas -l

# Ver cola de impresión
lpq -P impresora_cajas

# Verificar trabajos bloqueados
lpstat -o

# Verificar drivers instalados
lpinfo -v
lpinfo -m | grep -i "ticket\|thermal"

# Verificar logs de impresión
tail -f /var/log/cups/error_log

# Probar impresión de prueba
echo "TEST" | lp -d impresora_cajas
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Limpiar cola de impresión:**
   ```bash
   # Cancelar todos los trabajos
   cancel -a -x impresora_cajas
   
   # O cancelar trabajo específico
   cancel trabajo_id
   ```

2. **Reiniciar servicio de impresión:**
   ```bash
   sudo systemctl restart cups
   # O en sistemas antiguos
   sudo service cups restart
   ```

3. **Verificar y corregir problemas físicos:**
   - Verificar que hay papel
   - Limpiar cabezal de impresión
   - Verificar que no hay papel atascado
   - Verificar tapa de impresora cerrada

4. **Reconectar impresora:**
   ```bash
   # Desconectar y reconectar USB
   sudo usb_modeswitch -v 0x04f9 -p 0x2042 -R
   
   # O reiniciar puerto USB
   echo "0" | sudo tee /sys/bus/usb/devices/1-1/authorized
   sleep 2
   echo "1" | sudo tee /sys/bus/usb/devices/1-1/authorized
   ```

#### Solución Permanente
1. **Actualizar drivers de impresora:**
   ```bash
   # Instalar driver correcto
   sudo apt-get update
   sudo apt-get install printer-driver-escpos  # Para impresoras térmicas
   
   # O descargar driver específico del fabricante
   ```

2. **Configurar impresora correctamente:**
   ```bash
   # Agregar impresora
   lpadmin -p impresora_cajas -E -v usb://VENDOR/MODEL -m driver_name
   
   # Configurar como impresora por defecto
   lpadmin -d impresora_cajas
   
   # Configurar opciones de impresión
   lpoptions -p impresora_cajas -o PageSize=80mm -o MediaType=thermal
   ```

3. **Implementar retry automático:**
   ```python
   # En código de la aplicación
   import subprocess
   import time
   
   def imprimir_ticket(ticket_data, max_retries=3):
       for intento in range(max_retries):
           try:
               proceso = subprocess.Popen(
                   ['lp', '-d', 'impresora_cajas'],
                   stdin=subprocess.PIPE,
                   stdout=subprocess.PIPE,
                   stderr=subprocess.PIPE
               )
               stdout, stderr = proceso.communicate(input=ticket_data.encode())
               if proceso.returncode == 0:
                   return True
           except Exception as e:
               logger.error(f"Error en intento {intento + 1}: {e}")
           time.sleep(2)  # Esperar antes de reintentar
       return False
   ```

---

## Incidentes de Caja con Errores de Pago

### Síntomas
- Transacciones de pago fallan
- Errores al procesar tarjetas
- Timeout en procesamiento de pagos
- Rechazo de pagos válidos

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Procesador de pagos no disponible**: Servicio de pago caído
2. **Certificados de seguridad expirados**: Certificados SSL/TLS vencidos
3. **Configuración incorrecta de terminal de pago**: Parámetros mal configurados
4. **Problemas de comunicación con procesador**: Latencia alta o timeouts
5. **Límites de transacción excedidos**: Límites diarios o por transacción alcanzados
6. **Tarjeta bloqueada o sin fondos**: Problema del lado del cliente

**Procedimiento de Diagnóstico:**
```bash
# Verificar conectividad con procesador de pagos
curl -v https://api.procesador-pagos.com/health

# Verificar certificados
openssl s_client -connect api.procesador-pagos.com:443 -showcerts

# Verificar logs de transacciones
tail -f /var/log/cajas/pagos.log | grep -i "error\|fail\|timeout"

# Verificar configuración de terminal
cat /etc/cajas/terminal_config.json

# Probar conexión de prueba
curl -X POST https://api.procesador-pagos.com/test \
  -H "Content-Type: application/json" \
  -d '{"test": true}'
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Procesar pago en efectivo:**
   - Ofrecer alternativa de pago en efectivo
   - Registrar transacción manualmente
   - Procesar pago con tarjeta después cuando se restablezca servicio

2. **Reiniciar servicio de pagos:**
   ```bash
   sudo systemctl restart cajas-pagos-service
   ```

3. **Verificar y actualizar certificados:**
   ```bash
   # Verificar fecha de expiración
   openssl x509 -in /etc/ssl/certs/procesador-pagos.crt -noout -dates
   
   # Si está expirado, actualizar
   # (procedimiento específico según proveedor)
   ```

4. **Modo offline para pagos:**
   - Activar modo offline si está disponible
   - Procesar pagos más tarde cuando se restablezca conexión
   - Validar con procesador cuando vuelva servicio

#### Solución Permanente
1. **Implementar retry con backoff exponencial:**
   ```python
   import time
   import requests
   
   def procesar_pago(datos_pago, max_retries=3):
       for intento in range(max_retries):
           try:
               respuesta = requests.post(
                   'https://api.procesador-pagos.com/pagar',
                   json=datos_pago,
                   timeout=10
               )
               if respuesta.status_code == 200:
                   return respuesta.json()
           except requests.exceptions.RequestException as e:
               logger.warning(f"Intento {intento + 1} falló: {e}")
               if intento < max_retries - 1:
                   tiempo_espera = 2 ** intento  # Backoff exponencial
                   time.sleep(tiempo_espera)
       raise Exception("No se pudo procesar pago después de múltiples intentos")
   ```

2. **Configurar timeouts apropiados:**
   ```python
   # Configuración de timeouts
   TIMEOUT_CONEXION = 5  # segundos
   TIMEOUT_LECTURA = 10  # segundos
   
   respuesta = requests.post(
       url,
       json=datos,
       timeout=(TIMEOUT_CONEXION, TIMEOUT_LECTURA)
   )
   ```

3. **Implementar monitoreo de disponibilidad:**
   ```bash
   # Script de monitoreo
   #!/bin/bash
   while true; do
       if ! curl -f https://api.procesador-pagos.com/health > /dev/null 2>&1; then
           logger "ALERTA: Procesador de pagos no disponible"
           # Enviar notificación a administradores
       fi
       sleep 30
   done
   ```

---

## Incidentes de Caja con Problemas de Inventario

### Síntomas
- Productos no aparecen en la caja
- Precios incorrectos o desactualizados
- Stock incorrecto (muestra disponible cuando no hay)
- Sincronización de inventario falla

### Análisis de Causa Raíz

**Causas Comunes:**
1. **Sincronización de inventario fallida**: No se actualizó inventario desde servidor
2. **Base de datos local desactualizada**: Cache local no sincronizado
3. **Problemas de integridad de datos**: Datos corruptos en base de datos
4. **Conflicto de versiones**: Versión de datos incompatible
5. **Problemas de permisos**: Usuario sin permisos para leer inventario

**Procedimiento de Diagnóstico:**
```bash
# Verificar última sincronización
cat /var/log/cajas/sincronizacion.log | tail -20

# Verificar integridad de base de datos
psql -U admin -d cajas_db -c "
SELECT 
    schemaname,
    tablename,
    pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) AS size
FROM pg_tables
WHERE schemaname = 'public'
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;"

# Verificar productos sin stock
psql -U admin -d cajas_db -c "
SELECT codigo, nombre, stock_disponible
FROM productos
WHERE stock_disponible <= 0
ORDER BY nombre;"

# Verificar sincronización pendiente
psql -U admin -d cajas_db -c "
SELECT COUNT(*) as pendientes
FROM sincronizacion_pendiente
WHERE estado = 'pendiente';"
```

### Workarounds y Soluciones

#### Workaround Temporal (Aplicable inmediatamente)
1. **Forzar sincronización manual:**
   ```bash
   # Ejecutar script de sincronización
   /usr/local/bin/sincronizar_inventario.sh --force
   
   # O desde la aplicación
   # Menú → Inventario → Sincronizar Ahora
   ```

2. **Actualizar producto específico manualmente:**
   ```sql
   -- Actualizar stock de producto específico
   UPDATE productos
   SET stock_disponible = 10,
       precio = 25.99,
       ultima_actualizacion = NOW()
   WHERE codigo = 'PROD-12345';
   ```

3. **Limpiar cache de inventario:**
   ```bash
   # Limpiar cache de la aplicación
   rm -rf /var/cache/cajas/inventario/*
   
   # Reiniciar servicio para recargar cache
   sudo systemctl restart caja-service
   ```

#### Solución Permanente
1. **Implementar sincronización automática robusta:**
   ```python
   import schedule
   import time
   import logging
   
   def sincronizar_inventario():
       try:
           # Obtener inventario del servidor
           inventario = obtener_inventario_servidor()
           
           # Actualizar base de datos local
           actualizar_inventario_local(inventario)
           
           # Limpiar cache
           limpiar_cache_inventario()
           
           logging.info("Sincronización de inventario completada")
       except Exception as e:
           logging.error(f"Error en sincronización: {e}")
           # Reintentar después de 5 minutos
           schedule.every(5).minutes.do(sincronizar_inventario)
   
   # Programar sincronización cada hora
   schedule.every().hour.do(sincronizar_inventario)
   
   # Ejecutar en background
   while True:
       schedule.run_pending()
       time.sleep(60)
   ```

2. **Implementar validación de integridad:**
   ```sql
   -- Crear función de validación
   CREATE OR REPLACE FUNCTION validar_inventario()
   RETURNS TABLE(producto_codigo TEXT, problema TEXT) AS $$
   BEGIN
       RETURN QUERY
       SELECT 
           p.codigo::TEXT,
           'Stock negativo'::TEXT
       FROM productos p
       WHERE p.stock_disponible < 0
       
       UNION ALL
       
       SELECT 
           p.codigo::TEXT,
           'Precio cero o negativo'::TEXT
       FROM productos p
       WHERE p.precio <= 0;
   END;
   $$ LANGUAGE plpgsql;
   
   -- Ejecutar validación periódicamente
   SELECT * FROM validar_inventario();
   ```

3. **Configurar alertas de inventario:**
   ```bash
   # Script de monitoreo de inventario
   #!/bin/bash
   
   PRODUCTOS_BAJO_STOCK=$(psql -U admin -d cajas_db -t -c "
       SELECT COUNT(*) 
       FROM productos 
       WHERE stock_disponible < stock_minimo;")
   
   if [ "$PRODUCTOS_BAJO_STOCK" -gt 0 ]; then
       logger "ALERTA: $PRODUCTOS_BAJO_STOCK productos con stock bajo"
       # Enviar notificación
   fi
   ```

---

## 📝 Notas Generales

### Mejores Prácticas

1. **Siempre documentar el incidente:**
   - Registrar hora de inicio y fin
   - Documentar síntomas observados
   - Registrar workarounds aplicados
   - Documentar causa raíz identificada

2. **Comunicación durante incidentes:**
   - Notificar a usuarios afectados
   - Mantener actualizado el estado del incidente
   - Comunicar tiempo estimado de resolución

3. **Post-mortem:**
   - Realizar análisis post-mortem después de incidentes críticos
   - Identificar mejoras preventivas
   - Actualizar documentación y procedimientos

### Contactos de Soporte

- **Soporte Técnico**: soporte@empresa.com
- **Urgencias**: +1-800-SOPORTE
- **Portal de Tickets**: https://tickets.empresa.com

### Recursos Adicionales

- [Documentación del Sistema de Cajas](https://docs.empresa.com/cajas)
- [Base de Conocimiento](https://kb.empresa.com)
- [Foro de Desarrolladores](https://forum.empresa.com)

---

*Última actualización: 2024-11-26*
*Versión del documento: 1.0*

