"""
Core steganography functions: embed/extract using LSB of image pixels.

Header format (binary):
- 4 bytes: ASCII 'STEG' magic
- 1 byte: version (0x01)
- 1 byte: filename length (N, 0..255)
- N bytes: filename (UTF-8) if N>0
- 8 bytes: payload length (unsigned big-endian)
- payload bytes

"""
from PIL import Image
import struct
import io
from typing import Tuple, Optional

MAGIC = b'STEG'
VERSION = 1

def _to_bits(data: bytes):
    for byte in data:
        for i in range(7, -1, -1):
            yield (byte >> i) & 1

def _bits_to_bytes(bits):
    b = bytearray()
    cur = 0
    cnt = 0
    for bit in bits:
        cur = (cur << 1) | bit
        cnt += 1
        if cnt == 8:
            b.append(cur)
            cur = 0
            cnt = 0
    return bytes(b)

def build_payload(payload: bytes, filename: Optional[str]) -> bytes:
    if filename is None:
        fname_bytes = b''
    else:
        fname_bytes = filename.encode('utf-8')
        if len(fname_bytes) > 255:
            raise ValueError('Filename too long (max 255 bytes UTF-8)')
    header = bytearray()
    header += MAGIC
    header += struct.pack('B', VERSION)
    header += struct.pack('B', len(fname_bytes))
    header += fname_bytes
    header += struct.pack('>Q', len(payload))
    return bytes(header) + payload

def parse_payload(raw: bytes) -> Tuple[Optional[str], bytes]:
    buf = io.BytesIO(raw)
    magic = buf.read(4)
    if magic != MAGIC:
        raise ValueError('Not a valid STEG payload (bad magic)')
    version = buf.read(1)
    if not version or version[0] != VERSION:
        raise ValueError('Unsupported version')
    flen_b = buf.read(1)
    if not flen_b:
        raise ValueError('Truncated header')
    flen = flen_b[0]
    fname = None
    if flen:
        fname = buf.read(flen).decode('utf-8')
    payload_len_b = buf.read(8)
    if len(payload_len_b) != 8:
        raise ValueError('Truncated header (payload length)')
    payload_len = struct.unpack('>Q', payload_len_b)[0]
    payload = buf.read(payload_len)
    if len(payload) != payload_len:
        raise ValueError('Truncated payload')
    return fname, payload

def capacity_bits(image: Image.Image) -> int:
    # We'll use RGB channels only (ignore alpha) -> 3 bits per pixel
    w, h = image.size
    return w * h * 3

def capacity_bytes(image: Image.Image) -> int:
    """Return the maximum payload bytes that can be embedded in the image.

    Uses 1 LSB per R,G,B channel => 3 bits/pixel, so bytes = (w*h*3)//8
    """
    return capacity_bits(image) // 8

def embed_bytes(cover_path: str, out_path: str, data: bytes, progress_callback=None) -> None:
    """Embed `data` into `cover_path` and write result to `out_path`.

    progress_callback, if provided, will be called as progress_callback(written_bits, total_bits)
    so GUI/CLI can show progress.
    """
    img = Image.open(cover_path)
    # work in RGBA or RGB
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA')
    pixels = list(img.getdata())
    total_bits = len(data) * 8
    cap = capacity_bits(img)
    if total_bits > cap:
        raise ValueError(f'Payload too large for cover image: needs {total_bits} bits, capacity {cap}')
    bits = _to_bits(data)
    new_pixels = []
    bit_iter = iter(bits)
    used = 0
    pixel_count = len(pixels)
    # iterate pixels and write bits; call progress occasionally
    for idx, px in enumerate(pixels):
        channels = list(px)
        for ci in range(3):
            try:
                b = next(bit_iter)
                channels[ci] = (channels[ci] & ~1) | b
                used += 1
            except StopIteration:
                # no more bits
                pass
        new_pixels.append(tuple(channels))
        # Call progress callback per 1024 pixels to avoid too-frequent updates
        if progress_callback and (idx % 1024 == 0 or idx == pixel_count - 1):
            try:
                progress_callback(used, total_bits)
            except Exception:
                # ignore progress callback errors
                pass
    img2 = Image.new(img.mode, img.size)
    img2.putdata(new_pixels)
    # Preserve info like PNG metadata if present
    img2.save(out_path)

def extract_bytes(stego_path: str) -> bytes:
    img = Image.open(stego_path)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA')
    pixels = list(img.getdata())
    bits = []
    for px in pixels:
        for ci in range(3):
            bits.append(px[ci] & 1)
    # assemble bytes
    raw = _bits_to_bytes(bits)
    # We don't know exact payload length until header parsed. But we can parse from start of raw.
    # Because raw may contain extra trailing bytes (from unused bits), parse_payload will validate length.
    # To be safe, trim raw to a reasonable size: header up to payload length.
    # Try progressively larger slices until parse succeeds or we run out.
    # Minimum header length: 4+1+1+0+8 = 14 bytes
    min_header = 14
    for end in range(min_header, len(raw)+1):
        try:
            candidate = raw[:end]
            # parse_payload will check payload length and raise if truncated
            fname, payload = parse_payload(candidate + raw[end:])
            # If parsing succeeded, return full payload bytes (we need to use exact lengths)
            return candidate + raw[end:]
        except Exception:
            continue
    # If we couldn't parse (rare), attempt to parse directly from raw and let errors surface
    # Try a direct parse; this will raise a descriptive error
    fname, payload = parse_payload(raw)
    return raw

def embed_text(cover_path: str, out_path: str, text: str, filename: Optional[str]=None) -> None:
    payload = text.encode('utf-8')
    full = build_payload(payload, filename)
    embed_bytes(cover_path, out_path, full)

def extract(stego_path: str) -> Tuple[Optional[str], bytes]:
    img = Image.open(stego_path)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA')
    pixels = list(img.getdata())
    bits = []
    for px in pixels:
        for ci in range(3):
            bits.append(px[ci] & 1)
    raw = _bits_to_bytes(bits)
    # parse header
    fname, payload = parse_payload(raw)
    return fname, payload

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 4:
        print('Usage: steg.py embed|extract <cover_or_stego> <out_or_none> [filename_for_payload]')
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == 'embed':
        cover = sys.argv[2]
        out = sys.argv[3]
        # read stdin for payload
        data = sys.stdin.buffer.read()
        embed_bytes(cover, out, data)
        print('Done')
    elif cmd == 'extract':
        stego = sys.argv[2]
        fname, payload = extract(stego)
        sys.stdout.buffer.write(payload)
    else:
        print('Unknown command')
