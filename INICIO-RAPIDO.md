# 🚀 DenIA — Inicio Rápido en tu PC

## 1. Clonar

```bash
git clone https://github.com/multiproductosstoreonline-sketch/Automatico.git
cd Automatico
```

## 2. Configurar .env

```bash
cp .env.example .env
# Edita .env con tu proveedor preferido
```

**Sin API key = modo local** (funciona sin internet, pero más limitado).
**Con GitHub Copilot** = GPT-4.1 gratis (si tienes Copilot activo).
**Con Groq** = gratis, solo registrarse en console.groq.com.

## 3. Instalar

```bash
pip install -r requirements.txt
playwright install chromium
```

## 4. Usar

```bash
# Terminal interactiva (recomendado)
python3 -m denia.main

# O desde cualquier carpeta si instalaste el CLI:
denia

# Setup guiado:
denia-setup

# Pregunta directa:
denia --preguntar "qué hora es"

# Razonamiento con herramientas:
denia --razonar "ejecuta el preoperacional de davey"
```

## 5. Comandos dentro de DenIA

| Comando | Qué hace |
|---------|----------|
| `!daily` | Preoperacional de Davey |
| `!status` | Usuarios en DB |
| `!modo plan` | Solo planifica |
| `!modo auto` | Ejecuta sin preguntar |
| `!provider groq` | Cambia a Groq |
| `!provider local` | Cambia a local |
| `!setup` | Configuración guiada |
| `salir / q` | Salir |


