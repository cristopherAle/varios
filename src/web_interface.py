from flask import Flask, render_template_string, jsonify, request
import json
from datetime import datetime

app = Flask(__name__)

# Variable global para almacenar estados
estados_ups = {}

def actualizar_estado(ups_id, estado):
    """Actualiza el estado de una UPS"""
    estados_ups[ups_id] = estado

def obtener_estados():
    """Obtiene todos los estados"""
    return estados_ups

# Template HTML para la interfaz web
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Monitor UPS</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            min-height: 100vh;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        h1 { 
            color: white; 
            text-align: center; 
            margin-bottom: 30px; 
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .search-box {
            background: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
        }
        .search-box input {
            width: 100%;
            padding: 15px;
            font-size: 16px;
            border: 2px solid #ddd;
            border-radius: 5px;
            transition: border-color 0.3s;
        }
        .search-box input:focus {
            outline: none;
            border-color: #667eea;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
            text-align: center;
        }
        .stat-card h3 {
            color: #667eea;
            margin-bottom: 10px;
            font-size: 1.2em;
        }
        .stat-card .number {
            font-size: 2.5em;
            font-weight: bold;
            color: #333;
        }
        .ups-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(350px, 1fr));
            gap: 20px;
        }
        .ups-card {
            background: white;
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 5px 15px rgba(0,0,0,0.2);
            transition: transform 0.3s, box-shadow 0.3s;
        }
        .ups-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 8px 25px rgba(0,0,0,0.3);
        }
        .ups-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 15px;
            border-bottom: 2px solid #f0f0f0;
        }
        .ups-id {
            font-size: 1.3em;
            font-weight: bold;
            color: #333;
        }
        .ups-local {
            color: #666;
            font-size: 0.9em;
        }
        .status-badge {
            padding: 5px 15px;
            border-radius: 20px;
            font-size: 0.85em;
            font-weight: bold;
        }
        .status-ok { background: #d4edda; color: #155724; }
        .status-warning { background: #fff3cd; color: #856404; }
        .status-critical { background: #f8d7da; color: #721c24; }
        .status-offline { background: #e2e3e5; color: #383d41; }
        .metric {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid #f0f0f0;
        }
        .metric:last-child { border-bottom: none; }
        .metric-label {
            color: #666;
            font-weight: 500;
        }
        .metric-value {
            font-weight: bold;
            color: #333;
        }
        .battery-bar {
            width: 100%;
            height: 25px;
            background: #e9ecef;
            border-radius: 15px;
            overflow: hidden;
            margin-top: 10px;
            position: relative;
        }
        .battery-fill {
            height: 100%;
            transition: width 0.5s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
            font-size: 0.85em;
        }
        .battery-high { background: linear-gradient(90deg, #28a745, #20c997); }
        .battery-medium { background: linear-gradient(90deg, #ffc107, #fd7e14); }
        .battery-low { background: linear-gradient(90deg, #dc3545, #c82333); }
        .timestamp {
            text-align: center;
            color: #999;
            font-size: 0.85em;
            margin-top: 15px;
            padding-top: 15px;
            border-top: 1px solid #f0f0f0;
        }
        .no-data {
            text-align: center;
            padding: 50px;
            color: white;
            font-size: 1.2em;
        }
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        .loading {
            animation: pulse 1.5s infinite;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔋 Monitor de UPS en Tiempo Real</h1>
        
        <div class="search-box">
            <input type="text" id="searchInput" placeholder="🔍 Buscar por código de UPS o local..." 
                   onkeyup="filtrarUPS()">
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <h3>Total UPS</h3>
                <div class="number" id="totalUPS">0</div>
            </div>
            <div class="stat-card">
                <h3>✅ Operativas</h3>
                <div class="number" style="color: #28a745;" id="upsOK">0</div>
            </div>
            <div class="stat-card">
                <h3>⚠️ Con Alertas</h3>
                <div class="number" style="color: #ffc107;" id="upsWarning">0</div>
            </div>
            <div class="stat-card">
                <h3>🚨 Críticas</h3>
                <div class="number" style="color: #dc3545;" id="upsCritical">0</div>
            </div>
        </div>
        
        <div class="ups-grid" id="upsGrid">
            <div class="no-data loading">Cargando datos...</div>
        </div>
    </div>

    <script>
        function obtenerEstadoUPS(estado) {
            if (!estado.bateria) return { clase: 'status-offline', texto: 'Sin Datos' };
            
            let critico = false;
            let advertencia = false;
            
            if (estado.bateria <= 20) critico = true;
            else if (estado.bateria <= 50) advertencia = true;
            
            if (estado.temperatura && estado.temperatura > 40) advertencia = true;
            if (estado.carga && estado.carga > 80) advertencia = true;
            if (estado.estado_bateria === 3) critico = true;
            
            if (critico) return { clase: 'status-critical', texto: 'CRÍTICO' };
            if (advertencia) return { clase: 'status-warning', texto: 'ADVERTENCIA' };
            return { clase: 'status-ok', texto: 'OK' };
        }
        
        function obtenerClaseBateria(porcentaje) {
            if (porcentaje > 50) return 'battery-high';
            if (porcentaje > 20) return 'battery-medium';
            return 'battery-low';
        }
        
        function crearTarjetaUPS(ups) {
            const estado = obtenerEstadoUPS(ups.estado);
            const claseBateria = obtenerClaseBateria(ups.estado.bateria || 0);
            
            return `
                <div class="ups-card" data-ups-id="${ups.id}" data-local="${ups.local}">
                    <div class="ups-header">
                        <div>
                            <div class="ups-id">${ups.id}</div>
                            <div class="ups-local">📍 ${ups.local}</div>
                        </div>
                        <span class="status-badge ${estado.clase}">${estado.texto}</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">🔋 Batería</span>
                        <span class="metric-value">${ups.estado.bateria || 'N/A'}%</span>
                    </div>
                    <div class="battery-bar">
                        <div class="battery-fill ${claseBateria}" 
                             style="width: ${ups.estado.bateria || 0}%">
                            ${ups.estado.bateria || 0}%
                        </div>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">⚡ Voltaje Entrada</span>
                        <span class="metric-value">${ups.estado.voltaje_entrada || 'N/A'} V</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">⚡ Voltaje Salida</span>
                        <span class="metric-value">${ups.estado.voltaje_salida || 'N/A'} V</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">📈 Carga</span>
                        <span class="metric-value">${ups.estado.carga || 'N/A'}%</span>
                    </div>
                                        
                    <div class="metric">
                        <span class="metric-label">🌡️ Temperatura</span>
                        <span class="metric-value">${ups.estado.temperatura || 'N/A'}°C</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">⏱️ Autonomía</span>
                        <span class="metric-value">${ups.estado.autonomia || 'N/A'} min</span>
                    </div>
                    
                    <div class="metric">
                        <span class="metric-label">🔌 IP</span>
                        <span class="metric-value">${ups.estado.ip || 'N/A'}</span>
                    </div>
                    
                    <div class="timestamp">
                        🕐 ${ups.estado.timestamp || 'Sin actualizar'}
                    </div>
                </div>
            `;
        }
        
        function actualizarEstadisticas(datos) {
            let total = datos.length;
            let ok = 0, warning = 0, critical = 0;
            
            datos.forEach(ups => {
                const estado = obtenerEstadoUPS(ups.estado);
                if (estado.clase === 'status-ok') ok++;
                else if (estado.clase === 'status-warning') warning++;
                else if (estado.clase === 'status-critical') critical++;
            });
            
            document.getElementById('totalUPS').textContent = total;
            document.getElementById('upsOK').textContent = ok;
            document.getElementById('upsWarning').textContent = warning;
            document.getElementById('upsCritical').textContent = critical;
        }
        
        function cargarDatos() {
            fetch('/api/estados')
                .then(response => response.json())
                .then(data => {
                    const grid = document.getElementById('upsGrid');
                    
                    if (data.length === 0) {
                        grid.innerHTML = '<div class="no-data">No hay UPS configuradas</div>';
                        return;
                    }
                    
                    grid.innerHTML = data.map(ups => crearTarjetaUPS(ups)).join('');
                    actualizarEstadisticas(data);
                })
                .catch(error => {
                    console.error('Error:', error);
                    document.getElementById('upsGrid').innerHTML = 
                        '<div class="no-data">Error al cargar datos</div>';
                });
        }
        
        function filtrarUPS() {
            const filtro = document.getElementById('searchInput').value.toLowerCase();
            const tarjetas = document.querySelectorAll('.ups-card');
            
            tarjetas.forEach(tarjeta => {
                const upsId = tarjeta.getAttribute('data-ups-id').toLowerCase();
                const local = tarjeta.getAttribute('data-local').toLowerCase();
                
                if (upsId.includes(filtro) || local.includes(filtro)) {
                    tarjeta.style.display = 'block';
                } else {
                    tarjeta.style.display = 'none';
                }
            });
        }
        
        // Cargar datos inicialmente
        cargarDatos();
        
        // Actualizar cada 30 segundos
        setInterval(cargarDatos, 30000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Página principal"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/estados')
def api_estados():
    """API para obtener estados de todas las UPS"""
    estados = obtener_estados()
    
    # Convertir a formato para el frontend
    resultado = []
    for ups_id, estado in estados.items():
        resultado.append({
            'id': ups_id,
            'local': estado.get('local', 'Desconocido'),
            'estado': estado
            
        })
    
    return jsonify(resultado)

@app.route('/api/ups/<ups_id>')
def api_ups_especifica(ups_id):
    """API para obtener estado de una UPS específica"""
    estados = obtener_estados()
    if ups_id in estados:
        return jsonify(estados[ups_id])
    return jsonify({'error': 'UPS no encontrada'}), 404

def iniciar_servidor(host='0.0.0.0', port=5000):
    """Inicia el servidor web"""
    app.run(host=host, port=port, debug=False, use_reloader=False)