
from pysnmp.hlapi import (
    getCmd, SnmpEngine, CommunityData, UdpTransportTarget,
    ContextData, ObjectType, ObjectIdentity
)
import time
from datetime import datetime

class UPSMonitor:
    """Clase para monitorear UPS mediante SNMP"""
    
    # OIDs estándar para UPS (RFC 1628)
    OIDS = {
        'bateria_porcentaje': '1.3.6.1.2.1.33.1.2.4.0',
        'voltaje_entrada': '1.3.6.1.2.1.33.1.3.3.1.3.1',
        'voltaje_salida': '1.3.6.1.2.1.33.1.4.4.1.2.1',
        'carga_porcentaje': '1.3.6.1.2.1.33.1.4.4.1.5.1',
        'temperatura': '1.3.6.1.2.1.33.1.2.7.0',
        'autonomia_minutos': '1.3.6.1.2.1.33.1.2.3.0',
        'estado_bateria': '1.3.6.1.2.1.33.1.2.1.0',
        'bypass_activo': '1.3.6.1.2.1.33.1.8.1.0'
    }
    
    def __init__(self, ip, community='public'):
        self.ip = ip
        self.community = community
        
    def obtener_valor_snmp(self, oid):
        """Obtiene un valor SNMP de la UPS"""
        try:
            iterator = getCmd(
                SnmpEngine(),
                CommunityData(self.community),
                UdpTransportTarget((self.ip, 161), timeout=5, retries=2),
                ContextData(),
                ObjectType(ObjectIdentity(oid))
            )
            
            errorIndication, errorStatus, errorIndex, varBinds = next(iterator)
            
            if errorIndication:
                return None
            elif errorStatus:
                return None
            else:
                for varBind in varBinds:
                    return int(varBind[1])
        except Exception as e:
            print(f"Error SNMP en {self.ip}: {e}")
            return None
    
    def obtener_estado_completo(self):
        """Obtiene todos los parámetros de la UPS"""
        estado = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'ip': self.ip,
            'bateria': self.obtener_valor_snmp(self.OIDS['bateria_porcentaje']),
            'voltaje_entrada': self.obtener_valor_snmp(self.OIDS['voltaje_entrada']),
            'voltaje_salida': self.obtener_valor_snmp(self.OIDS['voltaje_salida']),
            'carga': self.obtener_valor_snmp(self.OIDS['carga_porcentaje']),
            'temperatura': self.obtener_valor_snmp(self.OIDS['temperatura']),
            'autonomia': self.obtener_valor_snmp(self.OIDS['autonomia_minutos']),
            'estado_bateria': self.obtener_valor_snmp(self.OIDS['estado_bateria']),
            'bypass': self.obtener_valor_snmp(self.OIDS['bypass_activo'])
        }
        
        # Convertir valores
        if estado['voltaje_entrada']:
            # estado['voltaje_entrada'] = estado['voltaje_entrada'] / 10
            estado['voltaje_entrada'] = estado['voltaje_entrada']
        if estado['voltaje_salida']:
            # estado['voltaje_salida'] = estado['voltaje_salida'] / 10
            estado['voltaje_salida'] = estado['voltaje_salida'] 
            
        return estado