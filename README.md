# Hash Cracker

Herramienta de auditoría de contraseñas con interfaz gráfica. Permite probar la fortaleza de contraseñas mediante ataques de fuerza bruta usando CPU (Python) o GPU (hashcat).

## Características

- **Dos motores de cracking:**
  - Python (CPU) - Multiprocessing con todos los cores
  - hashcat (GPU) - Aceleración por GPU (si está instalado)

- **Algoritmos soportados:** MD5, SHA1, SHA256

- **Charsets:** Todos los caracteres, alfanumérico, minúsculas, números

- **Interfaz moderna:** Dark theme, gráfico de velocidad en tiempo real

## Requisitos

- Python 3.10+
- macOS (probado en Apple Silicon M3)
- hashcat (opcional, para aceleración GPU)

## Instalación

```bash
# Clonar repositorio
git clone https://github.com/tu-usuario/hash-cracker.git
cd hash-cracker

# Crear entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt

# Ejecutar
python main.py
```

### Instalar hashcat (opcional)

```bash
brew install hashcat
```

## Uso

1. Introduce una contraseña para probar su fortaleza
2. Selecciona algoritmo (MD5, SHA1, SHA256)
3. Selecciona charset
4. Elige motor (GPU o CPU)
5. Click en "Crackear"

La app generará el hash de tu contraseña y luego intentará crackearlo mediante fuerza bruta, mostrando el tiempo y velocidad necesarios.

## Rendimiento

| Motor | Velocidad MD5 (Apple Silicon M3) |
|-------|----------------------------------|
| Python (CPU) | ~7M hash/s |
| hashcat (GPU) | ~3.5B hash/s |

## Estructura

```
hash-cracker/
├── main.py                  # Entry point
├── auditor/
│   ├── hash_bruteforce.py   # Motor Python
│   ├── hashcat_engine.py    # Motor hashcat
│   ├── charset.py           # Charsets
│   └── metrics.py           # Cálculos
├── gui/
│   ├── app.py               # Aplicación principal
│   └── screens.py           # Pantallas UI
└── requirements.txt
```

## Licencia

MIT
