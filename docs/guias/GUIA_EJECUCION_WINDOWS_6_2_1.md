> Nota: documento de una versión anterior. El estado actual del proyecto está en el README principal.

# Guía corta de ejecución — Windows 11 — Nativa 6.2.1

Esta guía evita trabajar con más ventanas de PowerShell de las necesarias.

## Antes de iniciar

Comprueba Ollama desde **una sola ventana de prueba**:

```powershell
ollama list
Invoke-RestMethod http://127.0.0.1:11434/api/tags
```

Si ambos comandos funcionan, **Ollama ya está activo**. No ejecutes `ollama serve`.

Solo si `api/tags` no responde y Ollama no está abierto, inicia la aplicación Ollama o ejecuta `ollama serve` en una ventana dedicada.

## Ventanas recomendadas

### Ventana 1 — API central

```powershell
cd "C:\ruta\a\nativa"
.\.venv\Scripts\python.exe -m uvicorn central.main:app --host 127.0.0.1 --port 8010
```

Déjala abierta cuando aparezca:

```text
Uvicorn running on http://127.0.0.1:8010
```

### Ventana 2 — tienda Nativa

```powershell
cd "C:\ruta\a\nativa"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Déjala abierta.

### Ventana 3 — pruebas

```powershell
cd "C:\ruta\a\nativa"
.\.venv\Scripts\python.exe scripts\test_live_llama.py --output evidencias_windows\windows_despues_ajuste.json
```

Esta tercera ventana puede cerrarse y abrirse cuando quieras; no aloja ningún servidor.

## Si el puerto 8010 ya está ocupado

Primero identifica el proceso:

```powershell
Get-NetTCPConnection -LocalPort 8010 -State Listen | Select-Object LocalAddress,LocalPort,OwningProcess
```

Si corresponde a una instancia antigua de la API central, detén **solo ese PID** y luego vuelve a iniciar la Ventana 1.

## Si aparece 502 durante la inferencia

Primero prueba Ollama directamente, sin reiniciar toda la arquitectura:

```powershell
ollama run llama3.2:1b "Responde únicamente con la palabra OK"
```

Si Llama responde `OK`, vuelve a ejecutar la prueba de Nativa. Si aparece `llama-server process has terminated`, el problema está en la inferencia de Ollama/llama-server y no debe atribuirse todavía al prompt o a la tienda.

## Regla práctica

- Puerto 8000: tienda.
- Puerto 8010: API central.
- Puerto 11434: Ollama.
- Ventana de pruebas: no mantiene ningún puerto.

La evidencia previa `windows_antes_ajuste.json` debe conservarse intacta.
