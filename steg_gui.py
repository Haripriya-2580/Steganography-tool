"""Small, robust Steg GUI.

This is a compact, single-file GUI to replace the corrupted version. It
implements the separate "Load Stego Image" then "Extract Loaded Image"
workflow and displays extracted payload inline.
"""

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, simpledialog
from tkinter import ttk
from PIL import Image, ImageTk
import os, json, traceback, binascii

from steg import embed_bytes, extract, build_payload, capacity_bytes

try:
    from cryptography.fernet import Fernet
    HAVE_CRYPTO = True
except Exception:
    HAVE_CRYPTO = False


class StegUI:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title('Steg GUI')
        self.cover_path = None
        self.stego_path = None
        self.last_extracted_payload = None
        self.last_extracted_name = None

        left = tk.Frame(root)
        left.pack(side='left', padx=8, pady=8)
        self.canvas = tk.Canvas(left, width=320, height=240, bg='grey')
        self.canvas.pack()
        tk.Button(left, text='Load Cover Image', command=self.load_cover).pack(pady=6)
        self.cap_label = tk.Label(left, text='Capacity: —')
        self.cap_label.pack(anchor='w')

        right = tk.Frame(root)
        right.pack(side='left', fill='both', expand=True, padx=8, pady=8)
        tk.Label(right, text='Message (leave empty to use file payload)').pack(anchor='w')
        self.text = scrolledtext.ScrolledText(right, width=60, height=6)
        self.text.pack()
        tk.Button(right, text='Select File to Hide', command=self.select_payload_file).pack(anchor='w', pady=4)

        tk.Button(right, text='Embed -> Save Stego Image', command=self.embed_action).pack(anchor='w', pady=4)

        tk.Button(right, text='Load Stego Image', command=self.load_stego).pack(anchor='w', pady=4)
        tk.Button(right, text='Extract Loaded Image', command=self.extract_action).pack(anchor='w', pady=4)

        tk.Label(right, text='Extracted payload').pack(anchor='w')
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
            img.thumbnail((320,240))
            self.tkimg = ImageTk.PhotoImage(img)
            self.canvas.delete('all')
            self.canvas.create_image(160,120,image=self.tkimg)
            self.cap_label.config(text=f'Capacity: {capacity_bytes(img)} bytes')
        except Exception as e:
            messagebox.showerror('Error', str(e))

    def select_payload_file(self):
        p = filedialog.askopenfilename(title='Select payload file')
        if not p:
            return
        with open(p,'rb') as f:
            self._selected_payload = (os.path.basename(p), f.read())
        self.text.delete('1.0','end')
        self.text.insert('1.0', f'<file:{os.path.basename(p)} selected>')

    def embed_action(self):
        if not self.cover_path:
            messagebox.showwarning('Need cover', 'Load a cover image first')
            return
        out = filedialog.asksaveasfilename(defaultextension='.png', filetypes=[('PNG','*.png')])
        if not out:
            return
        data = self.text.get('1.0','end-1c').encode('utf-8')
        # if file was selected, prefer that
        if hasattr(self, '_selected_payload'):
            name, b = self._selected_payload
            data = b
            filename = name
        else:
            filename = None
        full = build_payload(data, filename)
        try:
            embed_bytes(self.cover_path, out, full)
            messagebox.showinfo('Done','Embedded')
        except Exception as e:
            messagebox.showerror('Error', str(e))

    def load_stego(self):
        p = filedialog.askopenfilename(title='Select stego image', filetypes=[('Images','*.png;*.bmp')])
        if not p:
            return
        self.stego_path = p
        messagebox.showinfo('Loaded stego', os.path.basename(p))

    def extract_action(self):
        if not self.stego_path:
            messagebox.showwarning('No stego loaded','Load a stego image first')
            return
        try:
            fname, payload = extract(self.stego_path)
            self.last_extracted_payload = payload
            self.last_extracted_name = fname
            try:
                txt = payload.decode('utf-8')
                self.extract_text.delete('1.0','end')
                self.extract_text.insert('1.0', txt)
            except Exception:
                preview = binascii.hexlify(payload[:128]).decode('ascii')
                self.extract_text.delete('1.0','end')
                self.extract_text.insert('1.0', f'Binary payload ({len(payload)} bytes) - hex preview:\n{preview}')
        except Exception as e:
            messagebox.showerror('Extract error', str(e))

    def save_extracted(self):
        if not getattr(self,'last_extracted_payload',None):
            messagebox.showwarning('No payload','Nothing to save')
            return
        save_to = filedialog.asksaveasfilename(initialfile=self.last_extracted_name or 'extracted.bin')
        if not save_to:
            return
        with open(save_to,'wb') as f:
            f.write(self.last_extracted_payload)
        messagebox.showinfo('Saved', f'Saved to {save_to}')


def main():
    root = tk.Tk()
    app = StegUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
