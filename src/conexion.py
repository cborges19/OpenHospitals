"""Conexión a MongoDB y Neo4j con las credenciales de .env.

La usan src/cargar_bd.py y los scripts de la Parte C. Las credenciales se leen del
fichero .env de la raíz (ver .env.example) o de variables de entorno con el mismo nombre.
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _leer_env():
    ruta = RAIZ / ".env"
    if not ruta.exists():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#") or "=" not in linea:
            continue
        clave, valor = linea.split("=", 1)
        os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _variable(nombre, defecto=None):
    _leer_env()
    valor = os.environ.get(nombre) or defecto
    if not valor:
        sys.exit(f"Falta {nombre}. Copia .env.example como .env y rellénalo "
                 "(las credenciales son obligatorias para la Parte C).")
    return valor


def mongo_db():
    """Devuelve la base de datos de MongoDB (comprueba antes que responde)."""
    try:
        from pymongo import MongoClient
    except ImportError:
        sys.exit("Falta pymongo: pip install -r requirements.txt")
    cliente = MongoClient(_variable("MONGO_URI"), serverSelectionTimeoutMS=10000)
    cliente.admin.command("ping")
    return cliente[_variable("MONGO_DB", "hospitales")]


def neo4j_driver():
    """Devuelve (driver, nombre_bd) de Neo4j (comprueba antes que responde)."""
    try:
        from neo4j import GraphDatabase
    except ImportError:
        sys.exit("Falta el paquete neo4j: pip install -r requirements.txt")
    driver = GraphDatabase.driver(_variable("NEO4J_URI"),
                                  auth=(_variable("NEO4J_USER", "neo4j"), _variable("NEO4J_PASSWORD")))
    driver.verify_connectivity()
    return driver, _variable("NEO4J_DATABASE", "neo4j")
