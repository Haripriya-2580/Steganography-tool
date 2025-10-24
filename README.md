# Steganography Image Hider

Simple Python tool to hide text or files inside images using LSB steganography.

Features
- Embed text or files into images (PNG/BMP recommended).
- Extract hidden payloads back to files or display text.
- Optional encryption using a password (Fernet / cryptography).
- GUI using tkinter; optional drag-and-drop via `tkinterdnd2`.

# Steganography Image Hider

Simple Python tool to hide text or files inside images using LSB steganography.

Features
- Embed text or files into images (PNG/BMP recommended).
- Extract hidden payloads back to files or display text.
- Optional encryption using a password (Fernet / cryptography).
- GUI using tkinter; optional drag-and-drop via `tkinterdnd2`.

Requirements
- Python 3.8+
- Install runtime dependencies with:

```powershell
pip install -r requirements.txt
```

Quick start
- Run GUI (from repository root):

```powershell
python stegui.py
```

- Or run the test harness:

```powershell
python test_embed_extract.py
```

Notes & limitations
- This implementation uses 1 LSB per RGB channel (3 bits/pixel). Capacity ~ (width*height*3)/8 bytes.
- Avoid lossy formats like JPEG — they will destroy hidden data. Use PNG or BMP.
- Drag-and-drop requires `tkinterdnd2` (optional). If not available, use file dialogs.
- Encryption requires `cryptography`. If missing, encryption features will be disabled.

Security
- If you enable encryption, use a strong password. The code derives a key with PBKDF2 (100k iterations) and uses Fernet for authenticated encryption.

Repository contents
- `steg.py` — core LSB steganography library.
- `steg_cli.py` — command-line wrapper (embed/extract).
- `stegui.py` — Tkinter GUI (load cover, embed, load stego, extract inline, save payload).
- `test_embed_extract.py` — small functional test used during development.

Publishing checklist
- Add a license (MIT provided in this repo).
- Add `requirements.txt` (created) and `.gitignore` (created).
- Add CI workflow to run tests on push (optional; included here).

Next steps
- Improve tests and add GitHub Actions for CI.
- Add examples and screenshots for the README.
