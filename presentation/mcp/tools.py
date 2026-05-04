import os
import json
from collections import Counter

from google import genai
from dotenv import load_dotenv
from fastmcp import FastMCP
from business.student_service import StudentService
from models.dto.student_dto import StudentCreate
from data.repository_factory import get_repository

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
print("API KEY:", os.getenv("GEMINI_API_KEY"))

mcp = FastMCP("students")

# Obtener la implementación de repositorio según la configuración (.env)
repo = get_repository()

service = StudentService(repo=repo)


@mcp.tool()
async def add_student(
    name: str,
    email: str,
    age: int,
    career: str,
    semester: int
):
    """
    Registers a new student in the academic system.

    Parameters:
        name (str): Full name of the student.
        email (str): Student's personal or institutional email address.
        age (int): Student's age.
        career (str): Academic program or career name.
        semester (int): Current semester the student is enrolled in.

    Returns:
        dict | object:
            - Registered student information if successful.
            - A dictionary containing the error message and exception type if an error occurs.

    Usage:
        Use this tool to create and store a new student through the service layer.
    """
    try:
        student = StudentCreate(
            name=name,
            email=email,
            age=age,
            career=career,
            semester=semester,
        )
        return service.add_student(student)
    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}


@mcp.tool()
async def list_students():
    """
    Retrieve all registered students.

    Returns:
        List containing all students stored in the system.
    """
    return service.list_students()


@mcp.tool()
async def get_stats():
    """
    Retrieve statistics about the student database.

    Includes:
        - Total number of students
        - Average student age

    Returns:
        Dictionary containing database statistics.
    """
    return service.get_stats()


@mcp.tool()
async def get_version():
    """
    Retrieve the current version of the academic system service.

    Returns:
        str: Current application version.
    """
    return "1.0.1"


@mcp.tool()
async def consulta_dinamica(pregunta: str) -> str:
    """
    Performs a natural language query about the students using Gemini AI.

    Parameters:
        pregunta (str): Question in natural language about the student data.
            Examples:
                - '¿Cuántos estudiantes hay en Ingeniería?'
                - '¿Quién tiene el mayor número de semestres?'
                - '¿Cuál es la carrera con más estudiantes?'

    Returns:
        str: Gemini's response based on the current student data.
    """
    try:
        estudiantes = service.list_students()

        # Convertir a lista de dicts compatible con json
        if estudiantes and hasattr(estudiantes[0], "model_dump"):
            datos = [e.model_dump() for e in estudiantes]
        else:
            datos = [dict(e) for e in estudiantes]

        datos_json = json.dumps(datos, ensure_ascii=False, indent=2)

        print("\n" + "=" * 80)
        print("LOG CONSULTA_DINAMICA")
        print(f"Pregunta recibida: {pregunta}")
        print("Consulta lógica ejecutada: SELECT * FROM students;")
        print("Datos enviados a Gemini:")
        print(datos_json)
        print("=" * 80 + "\n")

        prompt = f"""Eres un asistente experto que analiza datos de estudiantes universitarios.
Responde de forma clara, concisa y en español.

Datos actuales de estudiantes registrados en el sistema:
{datos_json}

Pregunta: {pregunta}"""

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        print(response)

        return response.candidates[0].content.parts[0].text

    # except Exception as e:
    #     return {"error": str(e), "type": type(e).__name__}
    except Exception as e:
        print("ERROR EN consulta_dinamica:", e)
        import traceback
        traceback.print_exc()
        return f"Error: {str(e)}"


@mcp.tool()
async def generar_dashboard() -> str:
    """
    Generates a dynamic HTML dashboard with visual statistics about the students.

    Includes:
        - Summary cards: total students, number of careers, average age.
        - Bar chart: number of students per career.
        - Doughnut chart: distribution of students by semester.
        - Line chart: student count grouped by age.

    Returns:
        str: Confirmation message with the path to the generated HTML file.
    """
    try:
        estudiantes = service.list_students()

        if estudiantes and hasattr(estudiantes[0], "model_dump"):
            datos = [e.model_dump() for e in estudiantes]
        else:
            datos = [dict(e) for e in estudiantes]

        # --- Calcular estadísticas ---
        carreras = Counter(e["career"] for e in datos)
        semestres = Counter(str(e["semester"]) for e in datos)
        edades = Counter(str(e["age"]) for e in datos)
        total = len(datos)
        num_carreras = len(carreras)
        edad_promedio = round(sum(e["age"] for e in datos) / total, 1) if total else 0

        # Ordenar semestres y edades numéricamente
        semestres_sorted = sorted(semestres.keys(), key=lambda x: int(x))
        edades_sorted = sorted(edades.keys(), key=lambda x: int(x))

        carreras_labels = json.dumps(list(carreras.keys()), ensure_ascii=False)
        carreras_valores = json.dumps(list(carreras.values()))
        semestres_labels = json.dumps([f"Semestre {k}" for k in semestres_sorted])
        semestres_valores = json.dumps([semestres[k] for k in semestres_sorted])
        edades_labels = json.dumps([f"{k} años" for k in edades_sorted])
        edades_valores = json.dumps([edades[k] for k in edades_sorted])

        html = f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard de Estudiantes</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0; }}
        body {{
            font-family: 'Segoe UI', Arial, sans-serif;
            background: #f0f2f5;
            color: #2c3e50;
            padding: 30px;
        }}
        h1 {{
            text-align: center;
            font-size: 2em;
            margin-bottom: 30px;
            color: #2c3e50;
        }}
        .stats {{
            display: flex;
            gap: 20px;
            justify-content: center;
            flex-wrap: wrap;
            margin-bottom: 30px;
        }}
        .card {{
            background: white;
            padding: 25px 35px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
            text-align: center;
            min-width: 160px;
        }}
        .card h2 {{ font-size: 2.4em; margin-bottom: 6px; }}
        .card p {{ color: #7f8c8d; font-size: 0.95em; }}
        .card.blue h2  {{ color: #3498db; }}
        .card.green h2 {{ color: #2ecc71; }}
        .card.orange h2 {{ color: #e67e22; }}
        .charts {{
            display: flex;
            gap: 25px;
            flex-wrap: wrap;
            justify-content: center;
        }}
        .chart-box {{
            background: white;
            padding: 25px;
            border-radius: 12px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.08);
            width: 460px;
        }}
        .chart-box h3 {{
            text-align: center;
            margin-bottom: 18px;
            color: #34495e;
            font-size: 1em;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }}
        footer {{
            text-align: center;
            margin-top: 40px;
            color: #95a5a6;
            font-size: 0.85em;
        }}
    </style>
</head>
<body>
    <h1>📊 Dashboard de Estudiantes</h1>

    <div class="stats">
        <div class="card blue">
            <h2>{total}</h2>
            <p>Total Estudiantes</p>
        </div>
        <div class="card green">
            <h2>{num_carreras}</h2>
            <p>Carreras Activas</p>
        </div>
        <div class="card orange">
            <h2>{edad_promedio}</h2>
            <p>Edad Promedio</p>
        </div>
    </div>

    <div class="charts">
        <div class="chart-box">
            <h3>Estudiantes por Carrera</h3>
            <canvas id="barChart"></canvas>
        </div>
        <div class="chart-box">
            <h3>Distribución por Semestre</h3>
            <canvas id="pieChart"></canvas>
        </div>
        <div class="chart-box">
            <h3>Distribución por Edad</h3>
            <canvas id="lineChart"></canvas>
        </div>
    </div>

    <footer>Generado automáticamente por el servidor MCP · Students Architecture</footer>

    <script>
        const COLORS = [
            '#3498db','#e74c3c','#2ecc71','#f39c12',
            '#9b59b6','#1abc9c','#e67e22','#34495e','#e91e63','#00bcd4'
        ];

        new Chart(document.getElementById('barChart'), {{
            type: 'bar',
            data: {{
                labels: {carreras_labels},
                datasets: [{{
                    label: 'Estudiantes',
                    data: {carreras_valores},
                    backgroundColor: COLORS,
                    borderRadius: 6,
                    borderSkipped: false
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, ticks: {{ stepSize: 1 }} }} }}
            }}
        }});

        new Chart(document.getElementById('pieChart'), {{
            type: 'doughnut',
            data: {{
                labels: {semestres_labels},
                datasets: [{{
                    data: {semestres_valores},
                    backgroundColor: COLORS
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ legend: {{ position: 'bottom' }} }}
            }}
        }});

        new Chart(document.getElementById('lineChart'), {{
            type: 'line',
            data: {{
                labels: {edades_labels},
                datasets: [{{
                    label: 'Estudiantes',
                    data: {edades_valores},
                    borderColor: '#3498db',
                    backgroundColor: 'rgba(52,152,219,0.15)',
                    fill: true,
                    tension: 0.4,
                    pointRadius: 5,
                    pointBackgroundColor: '#3498db'
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{ legend: {{ display: false }} }},
                scales: {{ y: {{ beginAtZero: true, ticks: {{ stepSize: 1 }} }} }}
            }}
        }});
    </script>
</body>
</html>"""
        
        print("\n" + "=" * 80)
        print("LOG GENERAR_DASHBOARD - HTML DEVUELTO")
        print(html)
        print("=" * 80 + "\n")

        return html

    except Exception as e:
        return {"error": str(e), "type": type(e).__name__}