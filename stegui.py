"""Steganography GUI (tkinter) - clean implementation.

Simple Tkinter GUI implementing:
- Load cover image, show capacity
- Embed text or file payload into cover
- Separate "Load stego image" and "Extract loaded image" flow
- Inline display of extracted payload (text or hex preview)
"""

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk
from PIL import Image, ImageTk
import os, traceback, binascii

from steg import embed_bytes, extract, build_payload, capacity_bytes


class StegUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title('Steg GUI')

        # state
        self.cover_path = None
        self.stego_path = None
        self._selected_payload = None
        self.last_extracted_payload = None
        self.last_extracted_name = None

        # Left: image preview
        left = tk.Frame(root)
        left.pack(side='left', padx=8, pady=8)
        self.canvas = tk.Canvas(left, width=320, height=240, bg='grey')
        self.canvas.pack()
        tk.Button(left, text='Load Cover Image', command=self.load_cover).pack(pady=6)
        self.cap_label = tk.Label(left, text='Capacity: -')
        self.cap_label.pack(anchor='w')

        # Right: controls
        right = tk.Frame(root)
        right.pack(side='left', fill='both', expand=True, padx=8, pady=8)

        tk.Label(right, text='Message (leave empty to use file payload)').pack(anchor='w')
        self.text = scrolledtext.ScrolledText(right, width=60, height=6)
        self.text.pack()
        tk.Button(right, text='Select File to Hide', command=self.select_payload_file).pack(anchor='w', pady=4)

        tk.Button(right, text='Embed -> Save Stego Image', command=self.embed_action).pack(anchor='w', pady=6)

        tk.Button(right, text='Load Stego Image', command=self.load_stego).pack(anchor='w', pady=4)
        tk.Button(right, text='Extract Loaded Image', command=self.extract_action).pack(anchor='w', pady=4)

        tk.Label(right, text='Extracted payload (inline)').pack(anchor='w')
        self.extract_text = scrolledtext.ScrolledText(right, width=60, height=12)
        self.extract_text.pack()
        tk.Button(right, text='Save Extracted', command=self.save_extracted).pack(anchor='w', pady=4)

    def load_cover(self):
        p = filedialog.askopenfilename(title='Select cover image', filetypes=[('Images', '*.png;*.bmp;*.jpg;*.jpeg')])
        if not p:
            return
        self.cover_path = p
        try:
            img = Image.open(p)
            img.thumbnail((320, 240))
            self.tkimg = ImageTk.PhotoImage(img)
            self.canvas.delete('all')
            self.canvas.create_image(160, 120, image=self.tkimg)
            # capacity_bytes expects an Image object
            self.cap_label.config(text=f'Capacity: {capacity_bytes(img)} bytes')
        except Exception as e:
            messagebox.showerror('Load cover error', f'{e}\n{traceback.format_exc()}')

    def select_payload_file(self):
        p = filedialog.askopenfilename(title='Select payload file')
        if not p:
            return
        with open(p, 'rb') as f:
            self._selected_payload = (os.path.basename(p), f.read())
        self.text.delete('1.0', 'end')
        self.text.insert('1.0', f'<file:{os.path.basename(p)} selected>')

    def embed_action(self):
        if not self.cover_path:
            messagebox.showwarning('Need cover', 'Load a cover image first')
            return
        out = filedialog.asksaveasfilename(defaultextension='.png', filetypes=[('PNG', '*.png'), ('BMP', '*.bmp')])
        if not out:
            return

        # select payload
        if self._selected_payload:
            filename, data = self._selected_payload
        else:
            data = self.text.get('1.0', 'end-1c').encode('utf-8')
            filename = None

        # basic capacity check
        try:
            cover_img = Image.open(self.cover_path)
            cap = capacity_bytes(cover_img)
            if len(data) + 512 > cap:
                if not messagebox.askyesno('Large payload', 'Payload is large for this cover. Continue?'):
                    return
        except Exception:
            # non-fatal; proceed and let embed_bytes raise if needed
            pass

        full = build_payload(data, filename)
        try:
            embed_bytes(self.cover_path, out, full)
            messagebox.showinfo('Done', f'Embedded -> {os.path.basename(out)}')
        except Exception as e:
            messagebox.showerror('Embed error', f'{e}\n{traceback.format_exc()}')

    def load_stego(self):
        p = filedialog.askopenfilename(title='Select stego image', filetypes=[('Images', '*.png;*.bmp')])
        if not p:
            return
        self.stego_path = p
        messagebox.showinfo('Loaded stego', os.path.basename(p))

    def extract_action(self):
        p = self.stego_path or filedialog.askopenfilename(title='Select stego image', filetypes=[('Images', '*.png;*.bmp')])
        if not p:
            return
        try:
            fname, payload = extract(p)
            self.last_extracted_payload = payload
            self.last_extracted_name = fname

            # try to display as UTF-8
            try:
                txt = payload.decode('utf-8')
                self.extract_text.delete('1.0', 'end')
                self.extract_text.insert('1.0', txt)
            except Exception:
                preview = binascii.hexlify(payload[:256]).decode('ascii')
                # format hex in groups for readability
                pretty = ' '.join(preview[i:i+2] for i in range(0, min(len(preview), 256), 2))
                self.extract_text.delete('1.0', 'end')
                self.extract_text.insert('1.0', f'Binary payload ({len(payload)} bytes) - hex preview:\n{pretty}')
        except Exception as e:
            messagebox.showerror('Extract error', f'{e}\n{traceback.format_exc()}')

    def save_extracted(self):
        if not getattr(self, 'last_extracted_payload', None):
            messagebox.showwarning('No payload', 'No extracted payload to save')
            return
        suggested = self.last_extracted_name or 'extracted.bin'
        save_to = filedialog.asksaveasfilename(initialfile=suggested, title='Save extracted file as')
        if not save_to:
            return
        try:
            with open(save_to, 'wb') as f:
                f.write(self.last_extracted_payload)
            messagebox.showinfo('Saved', f'Extracted saved to {save_to}')
        except Exception as e:
            messagebox.showerror('Save error', f'{e}\n{traceback.format_exc()}')


def main():
    root = tk.Tk()
    app = StegUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
