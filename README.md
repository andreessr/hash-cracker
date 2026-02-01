# Hash Cracker

Password auditing tool with graphical interface. Test password strength through brute force attacks using CPU (Python) or GPU (hashcat).

## Features

- **Two cracking engines:**
  - Python (CPU) - Multiprocessing with all cores
  - hashcat (GPU) - GPU acceleration (if installed)

- **Supported algorithms:** MD5, SHA1, SHA256

- **Charsets:** All characters, alphanumeric, lowercase, digits

- **Modern UI:** Dark theme, real-time speed graph

## Requirements

- Python 3.10+
- macOS (tested on Apple Silicon M3)
- hashcat (optional, for GPU acceleration)

## Installation

```bash
# Clone repository
git clone https://github.com/your-username/hash-cracker.git
cd hash-cracker

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run
python main.py
```

### Install hashcat (optional)

```bash
brew install hashcat
```

## Usage

1. Enter a password to test its strength
2. Select algorithm (MD5, SHA1, SHA256)
3. Select charset
4. Choose engine (GPU or CPU)
5. Click "Crack"

The app will generate the hash and attempt to crack it via brute force, showing the time and speed required.

## Performance

| Engine | MD5 Speed (Apple Silicon M3) |
|--------|------------------------------|
| Python (CPU) | ~7M hash/s |
| hashcat (GPU) | ~3.5B hash/s |

## Structure

```
hash-cracker/
├── main.py                  # Entry point
├── auditor/
│   ├── hash_bruteforce.py   # Python engine
│   ├── hashcat_engine.py    # hashcat engine
│   ├── charset.py           # Charsets
│   └── metrics.py           # Calculations
├── gui/
│   ├── app.py               # Main application
│   └── screens.py           # UI screens
└── requirements.txt
```

## License

MIT
