"""Quick local test for embed/extract functions.
Run: python test_embed_extract.py
"""
from steg import embed_bytes, extract, build_payload
from PIL import Image
import os

def quick_test():
    # create a small cover image
    img = Image.new('RGB', (100,100), color=(255,255,255))
    cover = 'cover_test.png'
    img.save(cover)
    message = b'Hello, this is a secret!'
    full = build_payload(message, 'greeting.txt')
    out = 'stego_test.png'
    embed_bytes(cover, out, full)
    fname, payload = extract(out)
    assert payload == message
    assert fname == 'greeting.txt'
    print('Quick test passed')

if __name__ == '__main__':
    quick_test()
