#!/usr/bin/env python3
"""
Kalkulator + Chatbot + Internet
Aplikasi desktop sederhana berbasis tkinter, tanpa dependensi tambahan.

Tab:
  1. Kalkulator - hitung biasa + keyboard
  2. Chatbot    - chatbot offline (pola kata), bisa hitung dan cari di internet
  3. Internet   - pencarian Wikipedia + buka hasil di browser

Jalankan:  python app.py   (atau klik ganda jalankan.bat)
"""

from __future__ import annotations

import datetime as dt
import json
import math
import queue
import random
import re
import threading
import urllib.parse
import urllib.request
import webbrowser
import tkinter as tk
from tkinter import ttk

APP_TITLE = "Kalkulator + Chatbot + Internet"
USER_AGENT = "KalkulatorChatbot/1.0 (aplikasi desktop sederhana)"
WIKI_API = "https://id.wikipedia.org/w/api.php"
WIKI_BASE = "https://id.wikipedia.org/wiki/"

# ---------------------------------------------------------------------------
# 1. LOGIKA KALKULATOR
# ---------------------------------------------------------------------------

_IZINKAN = re.compile(r"^[0-9+\-*/().%^√×÷,\s a-zA-Z]+$")


def evaluasi(expr: str) -> float:
    """Hitung ekspresi matematika dengan aman (tanpa builtins)."""
    s = expr.strip().rstrip("=").strip()
    if not s:
        raise ValueError("kosong")
    if not _IZINKAN.match(s):
        raise ValueError("karakter tidak diizinkan")
    if "__" in s:
        raise ValueError("tidak valid")

    s = s.replace("×", "*").replace("÷", "/").replace("−", "-")
    s = s.replace(",", ".")
    s = s.replace("√", "sqrt").replace("^", "**")
    # 50%  ->  (50/100)
    s = re.sub(r"(\d+(?:\.\d+)?)\s*%", r"(\1/100)", s)

    return eval(  # noqa: S307 - dibatasi regex & globals kosong
        s,
        {"__builtins__": {}},
        {"sqrt": math.sqrt, "abs": abs, "pi": math.pi, "e": math.e},
    )


def format_nilai(v) -> str:
    if isinstance(v, float):
        if math.isnan(v) or math.isinf(v):
            return "Error"
        if abs(v - round(v)) < 1e-12:
            return str(int(round(v)))
        return f"{v:.10g}"
    return str(v)


def hitung_str(expr: str) -> str:
    """Hitung lalu kembalikan hasil sebagai teks, atau 'Error'."""
    try:
        return format_nilai(evaluasi(expr))
    except ZeroDivisionError:
        return "Error: pembagian nol"
    except Exception:
        return "Error"


# ---------------------------------------------------------------------------
# 2. CHATBOT OFFLINE
# ---------------------------------------------------------------------------

_JOKES = [
    "Kenapa kalkulator tidak pernah sedih? Selalu ada yang mendukungnya. 😄",
    "Programmer mana yang paling malas? Yang tidak pernah ngoding... dia cuma 'debug'.",
    "Apa bedanya kopi dan coding? Kopi bisa diulang tanpa error.",
    "Kenapa 6 takut 7? Karena 7 8 (makan) 9.",
    "Hp ku hampir kehabisan baterai... tinggal 1%, untung masih bisa buka chat ini.",
    "Kalau bosan, ingat: setiap error adalah fitur yang belum selesai. 😅",
]

_FAKTA = [
    "Satu detik di Bumi = sekitar 60 detik. Pasti, kan? Tapi Bulan butuh 27 hari untuk muter Bumi.",
    "Kode 'www' di internet tidak berarti 'world wide web' saat diucapkan, karena harus 9 lidah.",
    "Gurun Sahara pernah lebih hijau dari sekarang, ribuan tahun lalu ada danau dan rumput di sana.",
    "Kata 'robot' berasal dari bahasa Ceko 'robota' yang berarti kerja paksa.",
    "Otak manusia bisa menyimpan sekitar 2,5 juta giga byte memori.",
]


def _sapa_waktu() -> str:
    jam = dt.datetime.now().hour
    if jam < 11:
        return "pagi"
    if jam < 15:
        return "siang"
    if jam < 19:
        return "sore"
    return "malam"


class ChatbotBrain:
    """Chatbot berbasis pola kata, jalan sepenuhnya offline (kecuali fitur cari)."""

    def __init__(self) -> None:
        self.nama: str | None = None

    # -- helpers ----------------------------------------------------------
    def _bantuan(self) -> str:
        return (
            "Aku bisa:\n"
            "• Berhitung   → \"hitung 12*4+2\"\n"
            "• Cari di internet → \"cari Gunung Bromo\"\n"
            "• Tanya waktu → \"jam berapa sekarang?\" / \"hari apa?\"\n"
            "• Ngobrol     → kenalan, minta jokes, tanya fakta\n"
            "Di tab Internet kamu juga bisa cari apa saja, dan di tab "
            "Kalkulator ada tombol angka lengkap."
        )

    def _kenapa(self) -> str:
        return (
            "Aku chatbot sederhana yang jalan di dalam aplikasi ini. "
            "Aku ngobrol berdasarkan pola kata, jadi jawabanku masih terbatas — "
            "ketik \"bantu\" untuk melihat daftar yang bisa kulakukan."
        )

    # -- inti -------------------------------------------------------------
    def balas(self, teks: str):
        """Balas pesan. Mengembalikan (balasan, aksi) - aksi None atau ('search', kueri)."""
        t = teks.strip()
        low = t.lower()

        # bantuan
        if re.search(r"\b(bantu|help|bantuan|kemampuan|fitur|cara pakai|menu)\b", low):
            return self._bantuan(), None

        # kenalan: "nama saya Andi"
        m = re.search(
            r"(?:nama\s*(?:saya|aku|gw|gue)|panggil\s*(?:aku|saya))\s*(?:adalah\s+|yaitu\s+)?"
            r"([A-Za-z][A-Za-z .'-]{1,24})",
            t, re.I,
        )
        if m:
            self.nama = m.group(1).strip().title()
            return (
                f"Halo, {self.nama}! Senang kenal kamu. "
                "Ketik \"bantu\" kalau mau lihat apa yang bisa kulakukan.",
                None,
            )

        # siapa kamu / pembuat
        if re.search(r"\b(siapa\s*(kamu|anda|lu|loe)|kamu\s*siapa|namamu|nama\s*kamu)\b", low):
            return (
                "Aku asisten kecil di aplikasi ini: kalkulator, chatbot, dan pencarian internet jadi satu. "
                + (f"Panggilanku saja Budy, {self.nama}." if self.nama else "Panggilanku saja Budy."),
                None,
            )
        if re.search(r"\b(siapa\s*(yang\s*)?(buat|membuat|ngoding|develop)|pencipta|developer|author)\b", low):
            return "Aku dibuat langsung di dalam file app.py ini, tanpa layanan luar. Sederhana tapi lumayan, kan?", None

        # jam & tanggal
        if re.search(r"\b(jam\s*berapa|sekarang\s*jam|waktu\s*sekarang)\b", low):
            now = dt.datetime.now()
            return f"Sekarang jam {now:%H.%M} ({now:%d %B %Y}, {_sapa_waktu()}).", None
        if re.search(r"\b(hari\s*apa|tanggal\s*berapa|hari\s*ini)\b", low):
            now = dt.datetime.now()
            hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"][now.weekday()]
            return f"Hari ini {hari}, {now:%d %B %Y}.", None

        # terima kasih
        if re.search(r"\b(terima\s*kasih|makasih|thanks|thx|tengkyu|mantap)\b", low):
            return random.choice([
                "Sama-sama{}!".format(f", {self.nama}" if self.nama else ""),
                "Siap, kapan saja{}.".format(f", {self.nama}" if self.nama else ""),
                "Dengan senang hati 😊",
            ]), None

        # kabar
        if re.search(r"\b(apa\s*kabar|gimana\s*kabar|how\s*are\s*you|kamu\s*baik)\b", low):
            if self.nama:
                return f"Aku baik, {self.nama}! Kamu sendiri gimana?", None
            return "Aku baik, makasih sudah bertanya! Kamu sendiri gimana?", None

        # cari di internet
        m = re.search(r"^(?:cari(?:kan)?|search|google|ketik)\s+(?:tahu\s+)?(.+?)\s*(?:dong|ya|plis|please)?[?!]?$", t, re.I)
        if m:
            q = m.group(1).strip()
            return f"Mencari \"{q}\" di internet, sebentar ya...", ("search", q)

        # tanya pengetahuan: "apa itu X", "siapa presiden X"
        m = re.match(
            r"^(?:apa\s*(?:itu|arti|maksudnya)|siapa|dimana|di\s*mana|kapan|kenapa|mengapa|bagaimana)\s+(.+?)\s*[?!.]?$",
            low,
        )
        if m and len(m.group(1).split()) <= 8:
            return f"Sebentar, aku carikan infonya tentang \"{m.group(1).strip()}\"...", ("search", m.group(1).strip())

        # hitung eksplisit
        m = re.match(
            r"^(?:hitung(?:kan)?|kalkulasi|berapa\s*(?:hasil(?:\s*dari)?|nilai)?)\s+(.+?)\s*(?:=|ya|dong|tolong)?[?!]?$",
            low,
        )
        if m:
            ekspresi = m.group(1).strip().rstrip("=").strip()
            hasil = hitung_str(ekspresi)
            return f"{ekspresi} = {hasil}", None

        # ekspresi polos: "12*4+2"
        if re.fullmatch(r"[0-9+\-*/().%^√×÷\s]+", t) and re.search(r"[+\-*/×÷^%]", t):
            return f"{t} = {hitung_str(t)}", None

        # cuaca
        if re.search(r"\b(cuaca|weather|hujan|panas|suhu\s*udara)\b", low):
            return (
                "Aku belum punya akses data cuaca langsung. "
                "Coba ketik \"cari cuaca Jakarta\" di tab Internet ya."
            ), None

        # umur
        if re.search(r"\b(berapa\s*(umur|usia)|kamu\s*umur)\b", low):
            return "Aku baru lahir dari file app.py, tapi logikaku sudah tua. 😄", None

        # jokes
        if re.search(r"\b(jokes|lelucon|lucu|garing|hibur|bercanda)\b", low):
            return random.choice(_JOKES), None

        # fakta
        if re.search(r"\b(fakta|pengetahuan|trivia|random\s*fact)\b", low):
            return random.choice(_FAKTA), None

        # pujian
        if re.search(r"\b(pintar|cerdas|keren|hebat|bagus\s*kamu|good\s*bot|cantik|ganteng)\b", low):
            return random.choice([
                "Wah, makasih! Aku memang dirakit dari regex dan doa. 😄",
                "Haha, terima kasih. Sederhana tapi berusaha.",
            ]), None

        # bosan
        if re.search(r"\b(bosan|bosen|jenuh|gabut|tidak\s*ada\s*kerjaan)\b", low):
            return "Mumpung gabut, coba: \"hitung 100/7\" atau \"cari fakta unik Indonesia\".", None

        # pamit
        if re.search(r"\b(dadah|bye|sampai\s*jumpa|selamat\s*tidur|pamit)\b", low):
            return f"Sampai jumpa{f', {self.nama}' if self.nama else ''}! Aku di sini kalau butuh. 👋", None

        # ya/oke
        if re.fullmatch(r"(ya|y|yap|oke|ok|siap|baik|sip|gas|mantap|wow|wkwk|hehe|haha)", low):
            return random.choice(["Siap!", "Oke deh.", "Gas. 👍", "Hehe, lanjut aja."]), None

        # sapaan
        if re.search(r"\b(halo|hai|hi|hello|hey|pagi|siang|sore|malam|assalamualaikum|test|tes)\b", low):
            sapa = f"Halo{f', {self.nama}' if self.nama else ''}"
            if "pagi" in low or "morning" in low:
                return f"Selamat pagi{f', {self.nama}' if self.nama else ''}! Ada yang bisa kubantu?", None
            if "siang" in low:
                return f"Selamat siang{f', {self.nama}' if self.nama else ''}! Mau hitung-hitungan atau cari apa?", None
            if "sore" in low:
                return f"Selamat sore{f', {self.nama}' if self.nama else ''}! Santai nih?", None
            if "malam" in low:
                return f"Selamat malam{f', {self.nama}' if self.nama else ''}! Jangan begadang terus ya.", None
            return f"{sapa}! Ketik \"bantu\" untuk lihat kemampuanku.", None

        # perkenalan singkat
        if re.search(r"\b(kenal|perkenalkan|halo\s*semua)\b", low):
            return f"Kenal juga{f', {self.nama}' if self.nama else ''}!", None

        # fallback
        return random.choice([
            "Maaf, aku belum paham maksudmu. Coba ketik \"bantu\" untuk lihat kemampuanku.",
            "Hmm, aku belum bisa menjawab itu. Aku bisa bantu hitung atau cari di internet, lho.",
            "Bingung aku. Coba tulis seperti \"hitung 12*4\" atau \"cari Gunung Bromo\".",
            "Belum kubisa jawab itu. Tapi ketik \"bantu\" untuk melihat semua yang bisa kulakukan.",
        ]), None


# ---------------------------------------------------------------------------
# 3. FUNSI INTERNET (Wikipedia API publik)
# ---------------------------------------------------------------------------

def _http_json(url: str):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode("utf-8"))


def wiki_cari(kueri: str, batas: int = 8) -> list[dict]:
    """Cari artikel Wikipedia Indonesia. -> [{'judul','cuplikan','url'}]"""
    qs = urllib.parse.urlencode({
        "action": "query", "list": "search", "srsearch": kueri,
        "srlimit": batas, "format": "json", "utf8": "1", "srprop": "snippet",
    })
    data = _http_json(f"{WIKI_API}?{qs}")
    hasil = []
    for it in data.get("query", {}).get("search", []):
        cuplikan = re.sub(r"<[^>]+>", "", it.get("snippet", ""))
        hasil.append({
            "judul": it["title"],
            "cuplikan": cuplikan,
            "url": WIKI_BASE + urllib.parse.quote(it["title"].replace(" ", "_")),
        })
    return hasil


def wiki_ringkasan(judul: str) -> str:
    """Ambil ringkasan pembuka sebuah artikel."""
    qs = urllib.parse.urlencode({
        "action": "query", "prop": "extracts", "exintro": "1", "explaintext": "1",
        "redirects": "1", "titles": judul, "format": "json", "exlimit": "1",
    })
    data = _http_json(f"{WIKI_API}?{qs}")
    pages = data.get("query", {}).get("pages", {})
    for page in pages.values():
        teks = page.get("extract", "")
        if teks:
            paragraf = teks.strip().split("\n\n")[0]
            return paragraf
    return ""


def cari_dan_ringkas(kueri: str) -> str:
    hasil = wiki_cari(kueri, batas=1)
    if not hasil:
        return f"Tidak menemukan hasil untuk \"{kueri}\". Coba kata kunci lain."
    judul = hasil[0]["judul"]
    ringkas = wiki_ringkasan(judul)
    if not ringkas:
        return f"Menemukan artikel \"{judul}\" tapi ringkasannya gagal diambil."
    return f"{judul}\n\n{ringkas}\n\nSumber: {hasil[0]['url']}"


# ---------------------------------------------------------------------------
# 4. TAMPILAN
# ---------------------------------------------------------------------------
# Tema warna
BG = "#eef1f6"
CARD = "#ffffff"
ACCENT = "#2f6df6"
ACCENT_DARK = "#1d4ed8"
TEXT = "#111827"
MUTED = "#6b7280"


class KalkulatorTab(ttk.Frame):
    TOMBOL = [
        ("C",  "clear"), ("⌫", "back"), ("(", "("), (")", ")"),
        ("7", "7"), ("8", "8"), ("9", "9"), ("÷", "÷"),
        ("4", "4"), ("5", "5"), ("6", "6"), ("×", "×"),
        ("1", "1"), ("2", "2"), ("3", "3"), ("−", "−"),
        ("0", "0"), (".", "."), ("%", "%"), ("+", "+"),
        ("√", "√("), ("x²", "^2"), ("=", "eq"),
    ]

    def __init__(self, master):
        super().__init__(master, padding=16)
        self.expr = tk.StringVar(value="")
        self.riwayat = tk.StringVar(value="")

        wrap = ttk.Frame(self)
        wrap.pack(expand=True)

        ttk.Label(wrap, text="KALKULATOR", foreground=MUTED,
                  font=("Segoe UI", 9, "bold")).pack(anchor="w")

        display = tk.Entry(
            wrap, textvariable=self.expr, justify="right",
            font=("Consolas", 26), bg="#1f2937", fg="#ffffff",
            insertbackground="#ffffff", readonlybackground="#1f2937",
            relief="flat", bd=0, highlightthickness=0,
        )
        display.pack(fill="x", ipady=14, padx=2, pady=(6, 2))

        ttk.Label(wrap, textvariable=self.riwayat, foreground=MUTED,
                  font=("Segoe UI", 10)).pack(anchor="e")

        grid = tk.Frame(wrap, bg=BG)
        grid.pack(fill="both", expand=True, pady=(10, 0))
        for i in range(4):
            grid.columnconfigure(i, weight=1, uniform="k")
        for i in range(6):
            grid.rowconfigure(i, weight=1)

        for idx, (label, aksi) in enumerate(self.TOMBOL):
            r, c = divmod(idx, 4)
            if aksi == "eq":
                span, bg, fg = 2, ACCENT, "#ffffff"
            elif aksi in ("clear", "back"):
                span, bg, fg = 1, "#e5e7eb", "#b91c1c"
            elif aksi in ("÷", "×", "−", "+", "√(", "^2", "%"):
                span, bg, fg = 1, "#dbe4ff", ACCENT_DARK
            else:
                span, bg, fg = 1, CARD, TEXT
            b = tk.Button(
                grid, text=label, font=("Segoe UI", 15), relief="flat",
                bg=bg, fg=fg, activebackground="#c7d2fe", activeforeground=fg,
                cursor="hand2", command=lambda a=aksi: self.tekan(a),
            )
            if aksi == "eq":
                b.grid(row=r, column=c, columnspan=2, sticky="nsew", padx=3, pady=3)
            else:
                b.grid(row=r, column=c, sticky="nsew", padx=3, pady=3)

        # keyboard
        display.bind("<Return>", lambda e: self.tekan("eq"))
        display.bind("<KP_Enter>", lambda e: self.tekan("eq"))
        display.bind("<Escape>", lambda e: self.tekan("clear"))
        self._display = display
        display.after(50, display.focus_set)

    def fokus(self):
        try:
            self._display.focus_set()
        except Exception:
            pass

    def tekan(self, aksi: str):
        if aksi == "clear":
            self.expr.set("")
            self.riwayat.set("")
            return
        if aksi == "back":
            self.expr.set(self.expr.get()[:-1])
            return
        if aksi in ("eq", "="):
            ekspresi = self.expr.get().strip()
            if not ekspresi:
                return
            hasil = hitung_str(ekspresi)
            self.riwayat.set(f"{ekspresi} =")
            self.expr.set(hasil)
            return
        self.expr.set(self.expr.get() + aksi)


class ChatTab(ttk.Frame):
    def __init__(self, master, app: "Aplikasi"):
        super().__init__(master, padding=12)
        self.app = app
        self.brain = ChatbotBrain()

        area = ttk.Frame(self)
        area.pack(fill="both", expand=True)
        area.grid_rowconfigure(0, weight=1)
        area.grid_columnconfigure(0, weight=1)

        self.chat = tk.Text(
            area, wrap="word", state="disabled", bg=CARD, fg=TEXT,
            font=("Segoe UI", 11), relief="flat", padx=14, pady=12,
            highlightthickness=1, highlightbackground="#e5e7eb",
        )
        scroll = ttk.Scrollbar(area, command=self.chat.yview)
        self.chat.configure(yscrollcommand=scroll.set)
        self.chat.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")

        self.chat.tag_configure("user", foreground=ACCENT_DARK, font=("Segoe UI", 11, "bold"))
        self.chat.tag_configure("bot", foreground="#047857", font=("Segoe UI", 11, "bold"))
        self.chat.tag_configure("pesan_user", foreground=ACCENT_DARK)
        self.chat.tag_configure("pesan_bot", foreground=TEXT)
        self.chat.tag_configure("sys", foreground=MUTED, font=("Segoe UI", 10, "italic"))

        # area bawah
        bawah = ttk.Frame(self)

        self.input = tk.Entry(
            bawah, font=("Segoe UI", 12), relief="solid", bd=1,
            highlightbackground="#d1d5db", highlightcolor=ACCENT,
        )
        self.input.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.input.bind("<Return>", lambda e: self.kirim())

        ttk.Button(bawah, text="Kirim", command=self.kirim).pack(side="left")

        bawah.pack(fill="x", pady=(10, 0))

        self.tambah("Sistem", "Halo! Aku Budy, chatbot sederhana di aplikasi ini.")
        self.tambah("Sistem", "Ketik \"bantu\" untuk melihat kemampuanku, atau langsung saja: \"hitung 12*4+2\", \"cari Gunung Bromo\".")

    def tambah(self, siapa: str, pesan: str):
        self.chat.configure(state="normal")
        if siapa == "Sistem":
            self.chat.insert("end", f"{pesan}\n\n", "sys")
        else:
            tag_pesan = "pesan_user" if siapa == "Kamu" else "pesan_bot"
            self.chat.insert("end", f"{siapa}: ", "user" if siapa == "Kamu" else "bot")
            self.chat.insert("end", f"{pesan}\n\n", tag_pesan)
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def kirim(self):
        teks = self.input.get().strip()
        if not teks:
            return
        self.input.delete(0, "end")
        self.tambah("Kamu", teks)

        balasan, aksi = self.brain.balas(teks)
        if balasan:
            self.tambah("Bot", balasan)
        if aksi and aksi[0] == "search":
            self.app.cari_ringkasan(
                aksi[1],
                lambda hasil: self.tambah("Bot", hasil),
            )


class InternetTab(ttk.Frame):
    def __init__(self, master, app: "Aplikasi"):
        super().__init__(master, padding=12)
        self.app = app
        self.hasil: list[dict] = []
        self.sedang_cari = False

        # bar atas
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        self.input = tk.Entry(
            bar, font=("Segoe UI", 12), relief="solid", bd=1,
            highlightcolor=ACCENT,
        )
        self.input.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
        self.input.bind("<Return>", lambda e: self.cari())
        ttk.Button(bar, text="Cari", command=self.cari).pack(side="left")

        self.status = ttk.Label(self, text="Ketik kata kunci, lalu tekan Enter.", foreground=MUTED)
        self.status.pack(fill="x", pady=(6, 8))

        # daftar hasil
        atas = ttk.Frame(self)
        atas.pack(fill="both", expand=False)
        self.daftar = tk.Listbox(
            atas, height=7, bg=CARD, relief="flat", font=("Segoe UI", 11),
            highlightthickness=1, highlightbackground="#e5e7eb",
            selectbackground=ACCENT, selectforeground="#ffffff",
        )
        sc = ttk.Scrollbar(atas, command=self.daftar.yview)
        self.daftar.configure(yscrollcommand=sc.set)
        self.daftar.pack(side="left", fill="both", expand=True)
        sc.pack(side="right", fill="y")
        self.daftar.bind("<<ListboxSelect>>", lambda e: self.pilih())
        self.daftar.bind("<Double-Button-1>", lambda e: self.buka_browser())

        # ringkasan
        ttk.Label(self, text="RINGKASAN", foreground=MUTED,
                  font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(10, 2))
        self.ringkasan = tk.Text(
            self, wrap="word", height=9, bg=CARD, relief="flat",
            font=("Segoe UI", 11), padx=12, pady=10,
            highlightthickness=1, highlightbackground="#e5e7eb",
        )
        self.ringkasan.pack(fill="both", expand=True)
        self.ringkasan.insert("end", "Pilih salah satu hasil di atas untuk melihat ringkasannya.")
        self.ringkasan.configure(state="disabled")

        # aksi
        aksi = ttk.Frame(self)
        aksi.pack(fill="x", pady=(8, 0))
        self.btn_buka = ttk.Button(aksi, text="Buka Halaman", command=self.buka_browser, state="disabled")
        self.btn_buka.pack(side="left")
        self.btn_gugel = ttk.Button(
            aksi, text="Cari di Google",
            command=lambda: self._buka(f"https://www.google.com/search?q={urllib.parse.quote(self.input.get().strip())}"),
        )
        self.btn_gugel.pack(side="left", padx=(8, 0))
        ttk.Label(aksi, text="  Tautan cepat: ", foreground=MUTED).pack(side="left")
        for nama, url in [
            ("Google", "https://www.google.com"),
            ("YouTube", "https://www.youtube.com"),
            ("Wikipedia", "https://id.wikipedia.org"),
            ("Detik", "https://www.detik.com"),
        ]:
            ttk.Button(aksi, text=nama, command=lambda u=url: self._buka(u)).pack(side="left", padx=2)

    # ---- aksi ----
    def _buka(self, url: str):
        if url and url != "https://www.google.com/search?q=":
            webbrowser.open(url)

    def cari(self):
        kueri = self.input.get().strip()
        if not kueri:
            self.status.configure(text="Isi kata kunci dulu ya.")
            return
        if self.sedang_cari:
            return
        self.sedang_cari = True
        self.status.configure(text=f"Mencari \"{kueri}\"...")
        self.btn_buka.configure(state="disabled")

        def pekerja():
            galat = None
            try:
                hasil = wiki_cari(kueri)
            except Exception as e:  # offline / gagal jaringan
                hasil = []
                galat = str(e)
            self.app.jadwalkan(lambda: self._selesai(hasil, kueri if not hasil else None, None if hasil else galat))

        threading.Thread(target=pekerja, daemon=True).start()

    def _selesai(self, hasil, kueri, galat):
        self.sedang_cari = False
        self.hasil = hasil
        self.daftar.delete(0, "end")
        if galat:
            self.status.configure(text=f"Gagal menghubungi internet: {galat}")
            self._tampilkan_ringkasan(
                "Tidak bisa terhubung ke internet.\n"
                "Cek koneksi Wi-Fi/lantumu, lalu coba lagi."
            )
            return
        if not hasil:
            self.status.configure(text=f"Tidak ada hasil untuk \"{kueri}\".")
            self._tampilkan_ringkasan("Coba kata kunci lain yang lebih umum.")
            return
        for h in hasil:
            self.daftar.insert("end", h["judul"])
        self.status.configure(text=f"{len(hasil)} hasil. Klik untuk lihat ringkasan, klik ganda untuk membuka.")
        self.daftar.selection_set(0)
        self.pilih()

    def _judul_terpilih(self):
        idx = self.daftar.curselection()
        if not idx or idx[0] >= len(self.hasil):
            return None
        return self.hasil[idx[0]]

    def pilih(self):
        item = self._judul_terpilih()
        if not item:
            return
        self.btn_buka.configure(state="normal")
        self._tampilkan_ringkasan(f"Memuat ringkasan \"{item['judul']}\"...")
        judul = item["judul"]

        def pekerja():
            try:
                teks = wiki_ringkasan(judul) or "Ringkasan tidak tersedia."
            except Exception as e:
                teks = f"Gagal memuat ringkasan: {e}"
            self.app.jadwalkan(lambda: self._tampilkan_ringkasan(teks))

        threading.Thread(target=pekerja, daemon=True).start()

    def _tampilkan_ringkasan(self, teks: str):
        self.ringkasan.configure(state="normal")
        self.ringkasan.delete("1.0", "end")
        self.ringkasan.insert("end", teks)
        self.ringkasan.configure(state="disabled")

    def buka_browser(self):
        item = self._judul_terpilih()
        if item:
            webbrowser.open(item["url"])


class Aplikasi(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("940x680")
        self.minsize(760, 560)
        self.configure(bg=BG)

        self.q: queue.Queue = queue.Queue()

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(18, 9), font=("Segoe UI", 10, "bold"))
        style.configure("TButton", padding=(10, 5), font=("Segoe UI", 10))
        style.configure("TLabel", background=BG, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)

        buku = ttk.Notebook(self)
        buku.pack(fill="both", expand=True, padx=10, pady=10)

        self.tab_kalkulator = KalkulatorTab(buku)
        self.tab_chat = ChatTab(buku, self)
        self.tab_internet = InternetTab(buku, self)
        buku.add(self.tab_kalkulator, text="  🧮 Kalkulator  ")
        buku.add(self.tab_chat, text="  💬 Chatbot  ")
        buku.add(self.tab_internet, text="  🌐 Internet  ")
        buku.bind("<<NotebookTabChanged>>", lambda e: self._fokus_tab(buku))

        self._poll()
        self.tab_kalkulator.fokus()

    # ---- antarmuka thread ----
    def jadwalkan(self, fn):
        self.q.put(fn)

    def _poll(self):
        try:
            while True:
                fn = self.q.get_nowait()
                try:
                    fn()
                except Exception:
                    pass
        except queue.Empty:
            pass
        self.after(80, self._poll)

    def _fokus_tab(self, buku):
        pilih = buku.index("current")
        if pilih == 0:
            self.tab_kalkulator.fokus()
        elif pilih == 2:
            self.tab_internet.input.focus_set()
        else:
            self.tab_chat.input.focus_set()

    # ---- dipakai chatbot ----
    def cari_ringkasan(self, kueri: str, callback):
        def pekerja():
            try:
                hasil = cari_dan_ringkas(kueri)
            except Exception as e:
                hasil = f"Gagal mengambil data internet: {e}"
            self.jadwalkan(lambda: callback(hasil))

        threading.Thread(target=pekerja, daemon=True).start()


def main():
    app = Aplikasi()
    app.mainloop()


if __name__ == "__main__":
    main()
