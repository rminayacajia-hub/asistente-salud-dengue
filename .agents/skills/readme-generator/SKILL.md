---
name: readme-generator
description: Genera o actualiza README.md leyendo únicamente la estructura, manifiestos y variables reales de .env.example del repositorio.
metadata:
  opencode/autoinvoke: false
---

# Generador de README.md

Redacta un `README.md` claro en español usando solo hechos verificados del repositorio:
1. Descripción breve del problema que resuelve.
2. Requisitos y stack real (leído de `package.json`, `composer.json`, `requirements.txt`, etc.).
3. Instalación y configuración (referenciando `.env.example`, nunca `.env`).
4. Comandos exactos de ejecución y pruebas.
5. Estructura principal de carpetas.
