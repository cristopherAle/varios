import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from twilio.rest import Client
from datetime import datetime, timedelta

class AlertManager:
    """Gestiona el envío de alertas por múltiples canales"""
    
    def __init__(self, config):
        self.config = config
        self.alertas_enviadas = {}  # Para evitar duplicados
        self.tiempo_espera = 30  # minutos entre alertas del mismo tipo
        
        # Configurar Twilio
        if config.get('twilio'):
            self.twilio_client = Client(
                config['twilio']['account_sid'],
                config['twilio']['auth_token']
            )
    
    def verificar_alarmas(self, ups_id, estado, local):
        """Verifica si hay condiciones de alarma"""
        alarmas = []
        
        # Batería baja
        bateria = estado.get('bateria')
        if bateria:
            for nivel in self.config['alertas']['bateria_baja']:
                if bateria <= nivel:
                    alarmas.append({
                        'tipo': 'bateria_baja',
                        'nivel': 'CRÍTICO' if nivel <= 20 else 'ADVERTENCIA',
                        'mensaje': f"Batería al {bateria}% (umbral: {nivel}%)",
                        'valor': bateria
                    })
                    break
        
        # Carga alta
        carga = estado.get('carga')
        if carga and carga > self.config['alertas']['carga_alta']:
            alarmas.append({
                'tipo': 'carga_alta',
                'nivel': 'ADVERTENCIA',
                'mensaje': f"Carga al {carga}% (umbral: {self.config['alertas']['carga_alta']}%)",
                'valor': carga
            })
        
        # Temperatura alta
        temp = estado.get('temperatura')
        if temp and temp > self.config['alertas']['temperatura_alta']:
            alarmas.append({
                'tipo': 'temperatura_alta',
                'nivel': 'ADVERTENCIA',
                'mensaje': f"Temperatura a {temp}°C (umbral: {self.config['alertas']['temperatura_alta']}°C)",
                'valor': temp
            })
        
        # UPS en batería
        if estado.get('estado_bateria') == 3:  # 3 = en batería
            alarmas.append({
                'tipo': 'en_bateria',
                'nivel': 'CRÍTICO',
                'mensaje': "UPS funcionando con batería",
                'valor': None
            })
        
        # Enviar alertas si no son duplicadas
        for alarma in alarmas:
            if self._puede_enviar_alerta(ups_id, alarma['tipo']):
                self.enviar_alerta(ups_id, local, estado, alarma)
    
    def _puede_enviar_alerta(self, ups_id, tipo_alarma):
        """Verifica si puede enviar una alerta (evita duplicados)"""
        clave = f"{ups_id}_{tipo_alarma}"
        
        if clave in self.alertas_enviadas:
            tiempo_transcurrido = datetime.now() - self.alertas_enviadas[clave]
            if tiempo_transcurrido < timedelta(minutes=self.tiempo_espera):
                return False
        
        self.alertas_enviadas[clave] = datetime.now()
        return True
    
    def enviar_alerta(self, ups_id, local, estado, alarma):
        """Envía alerta por todos los canales configurados"""
        print(f"\n🚨 ALERTA: {ups_id} - {alarma['mensaje']}")
        
        # Email
        if self.config.get('email'):
            self.enviar_email(ups_id, local, estado, alarma)
        
        # WhatsApp
        if self.config.get('twilio') and alarma['nivel'] == 'CRÍTICO':
            self.enviar_whatsapp(ups_id, local, alarma)
        
        # SMS (solo para críticos)
        if self.config.get('twilio') and alarma['nivel'] == 'CRÍTICO':
            self.enviar_sms(ups_id, local, alarma)
    
    def enviar_email(self, ups_id, local, estado, alarma):
        """Envía alerta por email con formato HTML"""
        try:
            msg = MIMEMultipart('alternative')
            msg['Subject'] = f"🚨 Alerta UPS: {ups_id} - {alarma['tipo']}"
            msg['From'] = self.config['email']['sender_email']
            msg['To'] = ', '.join(self.config['email']['recipients'])
            
            html = self._generar_html_email(ups_id, local, estado, alarma)
            msg.attach(MIMEText(html, 'html'))
            
            with smtplib.SMTP(self.config['email']['smtp_server'], 
                            self.config['email']['smtp_port']) as server:
                server.starttls()
                server.login(self.config['email']['sender_email'], 
                           self.config['email']['sender_password'])
                server.send_message(msg)
            
            print(f"✅ Email enviado para {ups_id}")
        except Exception as e:
            print(f"❌ Error enviando email: {e}")
    
    def enviar_whatsapp(self, ups_id, local, alarma):
        """Envía alerta por WhatsApp"""
        try:
            mensaje = f"""
🚨 *ALERTA UPS - {alarma['nivel']}*

📍 Local: {local}
🔋 UPS: {ups_id}
⚠️ {alarma['mensaje']}

Hora: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
            
            for destinatario in self.config['twilio']['whatsapp_to']:
                self.twilio_client.messages.create(
                    from_=self.config['twilio']['whatsapp_from'],
                    body=mensaje,
                    to=destinatario
                )
            
            print(f"✅ WhatsApp enviado para {ups_id}")
        except Exception as e:
            print(f"❌ Error enviando WhatsApp: {e}")
    
    def enviar_sms(self, ups_id, local, alarma):
        """Envía alerta por SMS"""
        try:
            mensaje = f"ALERTA {alarma['nivel']}: {ups_id} en {local} - {alarma['mensaje']}"
            
            for destinatario in self.config['twilio']['sms_to']:
                self.twilio_client.messages.create(
                    from_=self.config['twilio']['sms_from'],
                    body=mensaje,
                    to=destinatario
                )
            
            print(f"✅ SMS enviado para {ups_id}")
        except Exception as e:
            print(f"❌ Error enviando SMS: {e}")
    
    def _generar_html_email(self, ups_id, local, estado, alarma):
        """Genera HTML profesional para el email"""
        color = '#dc3545' if alarma['nivel'] == 'CRÍTICO' else '#ffc107'
        
        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 0; }}
                .container {{ max-width: 600px; margin: 20px auto; background: white; 
                            border-radius: 10px; overflow: hidden; box-shadow: 0 0 20px rgba(0,0,0,0.1); }}
                .header {{ background: {color}; color: white; padding: 30px; text-align: center; }}
                .header h1 {{ margin: 0; font-size: 24px; }}
                .content {{ padding: 30px; }}
                .info-box {{ background: #f8f9fa; border-left: 4px solid {color}; 
                           padding: 15px; margin: 15px 0; border-radius: 5px; }}
                .info-row {{ display: flex; justify-content: space-between; padding: 8px 0; 
                           border-bottom: 1px solid #dee2e6; }}
                .info-label {{ font-weight: bold; color: #495057; }}
                .info-value {{ color: #212529; }}
                .alert-message {{ background: {color}; color: white; padding: 15px; 
                                border-radius: 5px; margin: 20px 0; text-align: center; 
                                font-size: 18px; font-weight: bold; }}
                .footer {{ background: #343a40; color: white; padding: 20px; text-align: center; 
                          font-size: 12px; }}
                .status-ok {{ color: #28a745; }}
                .status-warning {{ color: #ffc107; }}
                .status-critical {{ color: #dc3545; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🚨 Alerta de UPS</h1>
                    <p style="margin: 10px 0 0 0; font-size: 16px;">{alarma['nivel']}</p>
                </div>
                
                <div class="content">
                    <div class="alert-message">
                        {alarma['mensaje']}
                    </div>
                    
                    <div class="info-box">
                        <h3 style="margin-top: 0; color: #343a40;">📍 Información del Dispositivo</h3>
                        <div class="info-row">
                            <span class="info-label">UPS ID:</span>
                            <span class="info-value">{ups_id}</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">Local:</span>
                            <span class="info-value">{local}</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">IP:</span>
                            <span class="info-value">{estado.get('ip', 'N/A')}</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">Fecha/Hora:</span>
                            <span class="info-value">{estado.get('timestamp', 'N/A')}</span>
                        </div>
                    </div>
                    
                    <div class="info-box">
                        <h3 style="margin-top: 0; color: #343a40;">📊 Estado Actual</h3>
                        <div class="info-row">
                            <span class="info-label">🔋 Batería:</span>
                            <span class="info-value">{estado.get('bateria', 'N/A')}%</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">⚡ Voltaje Entrada:</span>
                            <span class="info-value">{estado.get('voltaje_entrada', 'N/A')} V</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">⚡ Voltaje Salida:</span>
                            <span class="info-value">{estado.get('voltaje_salida', 'N/A')} V</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">📈 Carga:</span>
                            <span class="info-value">{estado.get('carga', 'N/A')}%</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">🌡️ Temperatura:</span>
                            <span class="info-value">{estado.get('temperatura', 'N/A')}°C</span>
                        </div>
                        <div class="info-row">
                            <span class="info-label">⏱️ Autonomía:</span>
                            <span class="info-value">{estado.get('autonomia', 'N/A')} min</span>
                        </div>
                    </div>
                    
                    <p style="color: #6c757d; font-size: 14px; margin-top: 20px;">
                        ⚠️ Este es un mensaje automático del sistema de monitoreo de UPS. 
                        Por favor, tome las acciones necesarias según el nivel de alerta.
                    </p>
                </div>
                
                <div class="footer">
                    <p style="margin: 0;">Sistema de Monitoreo de UPS</p>
                    <p style="margin: 5px 0 0 0;">© 2024 - Todos los derechos reservados</p>
                </div>
            </div>
        </body>
        </html>
        """