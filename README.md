# Kurzgen Studio

App de escritorio en Python para generar videos 2D animados con un estilo visual vibrante, escenas dinámicas y narración TTS. Genera escenas distintas por cada frase del guion, transiciones variadas y exporta MP4 + subtítulos SRT.

## Qué hace

- Pegas un guion y genera un video completo (MP4).
- Ajusta la duración total al audio narrado (TTS) o estima si no hay audio.
- Escenas distintas y sin repetición inmediata de transiciones.
- Variación aleatoria por semilla para generar resultados diferentes con el mismo guion.
- Cachea escenas para acelerar re-renders.

## Requisitos

- Python 3.10+
- FFmpeg instalado y disponible en tu PATH.

## Instalación

> **Importante:** Los comandos deben ejecutarse en una terminal del sistema (PowerShell, CMD o bash), **no dentro del intérprete interactivo de Python**. En la captura se ve `>>>`, eso indica que estabas dentro del REPL de Python.

### Windows (PowerShell)

> **Nota importante (Windows):** No ejecutes estos comandos desde `C:\\Windows\\System32`. Primero abre PowerShell y ve a la carpeta del proyecto con `cd` (por ejemplo: `cd C:\\Users\\tu_usuario\\Desktop\\Chatgpt`).

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### Windows (CMD)

```cmd
py -m venv .venv
.\.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

### macOS / Linux (bash/zsh)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Uso

### Ejecutar la app

```bash
python main.py
```

Si estás en Windows y `python` no funciona, usa `py`:

```powershell
py main.py
```

Si solo tienes la carpeta `kurzgen/` (sin `main.py` en la raíz), ejecuta desde la carpeta del proyecto:

```powershell
py -m kurzgen
```

#### Si PowerShell bloquea el script de activación

Si aparece un error de ejecución de scripts, ejecuta una sola vez:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Luego vuelve a activar el entorno:

```powershell
.\.venv\Scripts\Activate.ps1
```

1. Pega tu guion.
2. Define la ruta del MP4.
3. (Opcional) Cambia la voz TTS.
4. Click en **Generar video**.

El archivo SRT se genera junto al MP4 si habilitas subtítulos.

## Notas sobre estilo y originalidad

La app genera composiciones originales basadas en el guion. No reutiliza assets específicos de terceros.

## Roadmap recomendado

- Motor de layout semántico por escena (NLP + prompts).
- Biblioteca de assets vectoriales propios.
- Animación avanzada (parallax, cámaras, easing, match cuts reales).
- Sound design con librería SFX propia.
