# Akıllı Priz – düşük gerilim tarafı pin şeması (donanımı kuracak ekip arkadaşı için)
# Çalıştır: python pin_semasi.py  →  pin_semasi.svg
# PNG/PDF:  rsvg-convert -z 2 -f png -o pin_semasi.png pin_semasi.svg ; rsvg-convert -f pdf -o pin_semasi.pdf pin_semasi.svg
# Kaynak: firmware/smartplug_firmware/smartplug_firmware.ioc (pinler), sistem.md Bölüm 5–6 (sinyal kartı değerleri)
W, H = 1640, 1560
out = []
def a(s): out.append(s)
def esc(t): return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def text(x, y, s, size=12, weight="normal", anchor="start", color="#222", italic=False):
    st = ' font-style="italic"' if italic else ""
    a(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}"{st}>{esc(s)}</text>')

def lines(x, y, arr, size=12, lh=None, anchor="start", color="#222", first_bold=False):
    lh = lh or size * 1.35
    for i, s in enumerate(arr):
        bold = "bold" if (first_bold and i == 0) or s.startswith("**") else "normal"
        text(x, y + i * lh, s.strip("*"), size, bold, anchor, color)

def rect(x, y, w, h, fill, stroke, sw=1.5, rx=6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

def poly(pts, color, w=2.4, dash=None, arrow=False):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    mk = f' marker-end="url(#ar{color[1:]})"' if arrow else ""
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round"{ds}{mk}/>')

def dot(x, y, c): a(f'<circle cx="{x}" cy="{y}" r="4.2" fill="{c}"/>')

def pin(x, y, label, side, color):
    """Kart kenarında bir pin: kare + etiket (side: 'L' sol kenar, 'R' sağ kenar)."""
    rect(x - 7, y - 7, 14, 14, "#FFF", color, 2, 2)
    if side == "L":
        text(x + 14, y + 4.5, label, 12.5, "bold", "start", "#111")
    else:
        text(x - 14, y + 4.5, label, 12.5, "bold", "end", "#111")

SIG, VB, PWR, GND, UART, INT = "#0F6E56", "#D9730D", "#C0392B", "#111111", "#534AB7", "#5F5E5A"
colors = [SIG, VB, PWR, GND, UART, INT]

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans">')
a("<defs>")
for c in colors:
    a(f'<marker id="ar{c[1:]}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
      f'<path d="M0 0 L10 5 L0 10 z" fill="{c}"/></marker>')
a("</defs>")
a(f'<rect width="{W}" height="{H}" fill="white"/>')
text(W / 2, 38, "Akıllı Priz Prototipi – NUCLEO Pin Şeması (düşük gerilim tarafı)", 22, "bold", "middle")
text(W / 2, 62, "Sürüm 2 · 22 Aralık 2026 · Firmware: smartplug_firmware (commit 8ab6470) · Pinler .ioc dosyasından, sinyal kartı değerleri sistem.md Bölüm 5'ten · Ölçekli değildir",
     11.5, "normal", "middle", "#555")

# ================= Sensörler (230 V bölgesinden gelen uçlar) =================
rect(20, 100, 200, 650, "#FCEBEB", "#A32D2D", 2, 10, dash="8 5")
lines(120, 122, ["230 V BÖLGESİ", "(sigorta kutusu)"], 12, anchor="middle", color="#A32D2D", first_bold=True)

rect(40, 175, 160, 120, "#FAC775", "#8A5A00", 1.6)
lines(120, 198, ["SCT-013-020", "akım trafosu", "0–1 V çıkış", "(yük direnci içinde)", "3.5 mm fiş →"], 11.5, anchor="middle", first_bold=True)

rect(40, 440, 160, 150, "#FAC775", "#8A5A00", 1.6)
lines(120, 463, ["ZMPT101B", "gerilim modülü", "giriş: L–N, 250 mA", "sigortadan", "çıkış pinleri:", "VCC · OUT · GND"], 11.5, anchor="middle", first_bold=True)
text(120, 612, "OUT: 2.5 V ± salınım", 10.5, "normal", "middle", "#555")
text(120, 628, "(5 V ile beslenmeli)", 10.5, "normal", "middle", "#555")

# ================= Sinyal kartı =================
rect(260, 100, 340, 650, "#E1F5EE", SIG, 2, 10)
lines(430, 124, ["SİNYAL KARTI", "(delikli pertinaks, %1 direnç, film kondansatör)"], 12, anchor="middle", color=SIG, first_bold=True)

# Vbias üreteci
rect(280, 160, 300, 105, "#FFF", VB, 1.5)
lines(292, 182, ["**① Vbias üreteci (≈1.65 V)",
                 "3V3 ─ 10 kΩ ─┬─ 10 kΩ ─ GND",
                 "             └─ 10 µF ─ GND",
                 "Çıkış: VBIAS → SCT dönüşü ve PB2"], 11.5, lh=19)

# Akım kanalı
rect(280, 285, 300, 140, "#FFF", SIG, 1.5)
lines(292, 307, ["**② Akım kanalı",
                 "3.5 mm jak: kovan → VBIAS",
                 "uç → 910 Ω → I_SIG",
                 "I_SIG ─ 68 nF ─ GND  (τ ≈ 69 µs)",
                 "I_SIG ─ 1N5819 → 3V3 ve GND ← 1N5819",
                 "Çıkış: I_SIG (≈1.65 V ± sinyal)"], 11.5, lh=19)

# Gerilim kanalı
rect(280, 445, 300, 125, "#FFF", SIG, 1.5)
lines(292, 467, ["**③ Gerilim kanalı",
                 "ZMPT OUT → 10 kΩ → V_SIG",
                 "V_SIG ─ 20 kΩ ─ GND  (2.5 → 1.67 V)",
                 "V_SIG ─ 10 nF ─ GND  (τ ≈ 67 µs)",
                 "Diyot yok (sistem.md Bölüm 5)"], 11.5, lh=19)

rect(280, 590, 300, 140, "#FFF8E8", "#B08A2E", 1.2)
lines(292, 612, ["**Dikkat",
                 "• I_SIG iki pine gider: A1 ve A3",
                 "  (kartta köprü ya da iki kablo)",
                 "• Akım ve gerilim izleri kısa, paralel",
                 "• Tüm GND'ler tek noktada birleşir",
                 "• Hiçbir pine 3.3 V üstü gelmez"], 11.5, lh=19)

# Sensör → sinyal kartı
poly([(200, 270), (245, 270), (245, 330), (278, 330)], SIG, 2.2, arrow=True)   # SCT fişi → jak
text(222, 263, "fiş", 10, "normal", "middle", "#555")
poly([(200, 500), (280, 500)], SIG, 2.2, arrow=True)            # ZMPT OUT
text(240, 493, "OUT", 10, "bold", "middle", SIG)
poly([(200, 545), (240, 545), (240, 790), (760, 790)], PWR, 2.2)   # ZMPT VCC ← 5V
text(205, 540, "VCC", 10, "bold", "start", PWR)
poly([(200, 570), (225, 570), (225, 815), (760, 815)], GND, 2.2)   # ZMPT GND
text(205, 584, "GND", 10, "bold", "start", GND)

# ================= NUCLEO-G474RE =================
NX, NY, NW, NH = 760, 100, 420, 790
rect(NX, NY, NW, NH, "#E6F1FB", "#185FA5", 2.4, 12)
lines(NX + 20, NY + 26, ["NUCLEO-G474RE", "STM32G474RET6 · 160 MHz"], 14, color="#185FA5", first_bold=True)

# Sol pinler
LP = [(200, "A0 · PA0", SIG), (330, "A1 · PA1", SIG), (380, "A3 · PB0", SIG),
      (165, "PB2 · CN10 morpho", VB), (700, "3V3", PWR), (790, "5V", PWR), (815, "GND", GND)]
for y, lab, c in LP:
    pin(NX, y, lab, "L", c)

# Sinyal kartı → NUCLEO
poly([(600, 212), (640, 212), (640, 165), (NX - 8, 165)], VB, 2.4, arrow=True)       # VBIAS → PB2
text(700, 158, "VBIAS", 10.5, "bold", "middle", VB)
poly([(600, 520), (660, 520), (660, 200), (NX - 8, 200)], SIG, 2.4, arrow=True)      # V_SIG → A0
text(630, 513, "V_SIG", 10.5, "bold", "middle", SIG)
poly([(600, 400), (710, 400), (710, 330), (NX - 8, 330)], SIG, 2.4, arrow=True)      # I_SIG → A1
poly([(710, 380), (NX - 8, 380)], SIG, 2.4, arrow=True)                              # I_SIG → A3
dot(710, 380, SIG)
text(645, 393, "I_SIG", 10.5, "bold", "middle", SIG)
poly([(NX - 8, 700), (602, 700)], PWR, 2.2, arrow=True)                               # 3V3 → kart
text(680, 693, "3V3 → ① ②", 10.5, "bold", "middle", PWR)
poly([(NX - 8, 815), (430, 815), (430, 750)], GND, 2.2)
dot(430, 815, GND)
text(680, 832, "ortak GND", 10.5, "bold", "middle", GND)

# Sağ pinler
RX0 = NX + NW
RP = [(260, "D8 · PA9 (USART1_TX)", UART), (310, "D2 · PA10 (USART1_RX)", UART),
      (420, "E5V (JP5 = 5-6)", PWR), (470, "GND", GND)]
for y, lab, c in RP:
    pin(RX0, y, lab, "R", c)

# İç bloklar
def ib(x, y, w, h, arr, fill="#FFF"):
    rect(x, y, w, h, fill, INT, 1.2, 5)
    lines(x + w / 2, y + 18, arr, 10.5, lh=14, anchor="middle", first_bold=True)

ib(NX + 150, 520, 120, 50, ["TIM6", "12.8 kHz TRGO"])
ib(NX + 30, 600, 120, 58, ["ADC1 (master)", "V: kanal 1", "×2 rank"])
ib(NX + 270, 600, 125, 58, ["ADC2 (slave)", "I×1: kanal 2", "I×8: VOPAMP3"])
ib(NX + 270, 520, 125, 50, ["OPAMP3 PGA ×8", "+ PB0 · alt uç PB2"])
ib(NX + 110, 690, 200, 50, ["DMA (dairesel)", "256 örnek / 20 ms çerçeve"])
ib(NX + 110, 765, 200, 50, ["Paket (protocol.h)", "→ USART1 + LPUART1"])
poly([(NX + 210, 570), (NX + 210, 585), (NX + 90, 585), (NX + 90, 598)], INT, 1.4, arrow=True)
poly([(NX + 210, 585), (NX + 330, 585), (NX + 330, 598)], INT, 1.4, arrow=True)
poly([(NX + 395, 545), (NX + 405, 545), (NX + 405, 630), (NX + 397, 630)], INT, 1.4, arrow=True)
poly([(NX + 90, 658), (NX + 90, 675), (NX + 210, 675), (NX + 210, 688)], INT, 1.4, arrow=True)
poly([(NX + 330, 658), (NX + 330, 675), (NX + 210, 675)], INT, 1.4)
poly([(NX + 210, 740), (NX + 210, 763)], INT, 1.4, arrow=True)
text(NX + 30, 500, "Kartın içi (firmware):", 11, "bold", "start", INT)

# Dolu pinler (NUCLEO dışında, sağ altta)
rect(1290, 772, 310, 125, "#FFF", "#999", 1, 6, dash="4 3")
lines(1302, 792, ["**Kullanma: bu pinler dolu",
                  "PA2/PA3 ST-LINK sanal COM (LPUART1)",
                  "PA5 LD2 LED · PC13 B1 buton",
                  "PA13/PA14 SWD · PF0/PF1 24 MHz kristal",
                  "PB1 boş kalsın (OPAMP3 çıkışı içeride)"], 10.5, lh=19)

# ST-LINK
rect(NX + NW - 190, NY + 12, 178, 48, "#FCEBEB", "#A32D2D", 1.6, 5)
lines(NX + NW - 101, NY + 30, ["ST-LINK micro-USB", "yalnızca fiş prizden ÇEKİLİYKEN"], 10, lh=15, anchor="middle", color="#A32D2D", first_bold=True)

# ================= CP2102 → izolatör → PC =================
CX = 1290
rect(CX, 220, 310, 290, "#EEEDFE", UART, 2, 10)
lines(CX + 155, 244, ["CP2102 USB-UART", "(HW-598, USB-A uçlu)"], 13, anchor="middle", color=UART, first_bold=True)
for y, lab, c in [(260, "RXD", UART), (310, "TXD", UART), (420, "5V", PWR), (470, "GND", GND)]:
    pin(CX, y, lab, "L", c)
poly([(RX0 + 8, 260), (CX - 8, 260)], UART, 2.4, arrow=True)
poly([(CX - 8, 310), (RX0 + 8, 310)], UART, 2.4, arrow=True)
text((RX0 + CX) / 2, 252, "TX → RXD", 10.5, "bold", "middle", UART)
text((RX0 + CX) / 2, 328, "RX ← TXD", 10.5, "bold", "middle", UART)
poly([(CX - 8, 420), (RX0 + 8, 420)], PWR, 2.4, arrow=True)
text((RX0 + CX) / 2, 412, "5 V besleme", 10.5, "bold", "middle", PWR)
poly([(RX0 + 8, 470), (CX - 8, 470)], GND, 2.4)
lines(CX + 70, 355, ["TX ↔ RX çapraz bağlanır", "1 Mbaud, 8N1", "veri: 51.8 kB/s"], 11, color="#444", first_bold=True)

rect(CX, 560, 310, 85, "#FFF", "#444", 1.6, 8)
lines(CX + 155, 585, ["ADuM3160 USB izolatörü", "Full-Speed · izole taraf ~200 mA", "kart + ZMPT + CP2102 bunu zorlayabilir"], 11.5, anchor="middle", first_bold=True)
rect(CX, 690, 310, 60, "#F1EFE8", "#666", 1.6, 8)
lines(CX + 155, 714, ["PC (dizüstü)", "python -m src.receiver izle --port COMx"], 11.5, anchor="middle", first_bold=True)
poly([(CX + 155, 510), (CX + 155, 558)], UART, 2.4, arrow=True)
text(CX + 165, 540, "USB-A", 10.5, "bold", "start", UART)
poly([(CX + 155, 645), (CX + 155, 688)], UART, 2.4, arrow=True)

# ================= Alt: pin tablosu =================
# ================= Besleme ve JP5 =================
BY = 915
rect(15, BY, W - 30, 250, "#FFF4E5", "#C0392B", 2.4, 10)
text(30, BY + 28, "⚠ BESLEME VE ÇALIŞMA MODLARI: JP5 jumper'ı (NUCLEO'da ST-LINK konnektörünün yakınında; kart üstündeki STLK / E5V yazısını esas al)", 14, "bold", "start", "#C0392B")
mc = [30, 270, 450, 640, 860, 1080]
mh = ["Mod", "Kutunun fişi", "JP5", "ST-LINK micro-USB", "CP2102 5V teli", "Veri yolu"]
mr = [["Programlama / şebekesiz test", "Prizden ÇEKİLİ", "STLK", "Takılı (besler + programlar)", "E5V'ye BAĞLI DEĞİL", "ST-LINK sanal COM portu"],
      ["Ölçüm (canlı demo)", "Prizde", "E5V (5-6)", "TAKILI DEĞİL", "E5V'ye bağlı", "USART1 → CP2102 → ADuM3160 → PC"]]
yy = BY + 58
rect(25, yy - 18, W - 50, 26, "#F7DCC8", "#E0B89A", 1, 3)
for x, h in zip(mc, mh): text(x, yy, h, 12, "bold")
for r in mr:
    yy += 28
    for x, c in zip(mc, r):
        col = "#C0392B" if c in ("Prizden ÇEKİLİ", "TAKILI DEĞİL", "E5V'ye BAĞLI DEĞİL") else "#111"
        text(x, yy, c, 12, "bold" if col != "#111" else "normal", "start", col)
lines(30, yy + 36, [
    "1. JP5'i değiştirmeden önce BÜTÜN beslemeleri ayır: micro-USB çıkar, CP2102'yi PC'den çek, kutunun fişi prizden çekili olsun.",
    "2. Fiş prizdeyken micro-USB ASLA takılmaz: ST-LINK yolu izolatörden geçmez, PC şebeke tarafına yalıtımsız bağlanır.",
    "3. Ölçüm moduna ilk geçişte (şebeke bağlamadan) E5V–GND gerilimini ölç: ≥ 4,75 V olmalı. İzolatörün izole tarafı ~200 mA verir (NUCLEO + ZMPT + CP2102).",
    "   → Düşükse: NUCLEO'yu E5V'den ayrı bir 5 V adaptörle besle, CP2102'nin 5V telini çıkar; CP2102 yalnız veri taşır (sistem.md Bölüm 6).",
    "4. Ölçüm moduna geçerken JP5'i E5V'ye almayı unutursan kart CP2102'den beslenmez ve LD2 yanıp sönmez: ilk kontrol JP5."],
    12, lh=20, color="#222")

TY = 1195
text(20, TY, "Pin tablosu", 15, "bold")
cols = [20, 210, 420, 640, 1000]
hdr = ["Nucleo üstünde", "MCU pini", "Görev (firmware)", "Nereye bağlanır", "Not"]
rows = [
    ["A0 (CN8)", "PA0", "ADC1 kanal 1: gerilim", "Sinyal kartı V_SIG", "0–3.3 V, orta nokta ≈1.67 V"],
    ["A1 (CN8)", "PA1", "ADC2 kanal 2: akım ×1", "Sinyal kartı I_SIG", "A3 ile aynı düğüm"],
    ["A3 (CN8)", "PB0", "OPAMP3 + girişi: akım ×8", "Sinyal kartı I_SIG", "A1 ile aynı düğüm (köprü)"],
    ["CN10 morpho", "PB2", "OPAMP3 VINM0: PGA alt ucu", "Sinyal kartı VBIAS", "Kart üstü şemadan PB2'yi doğrula"],
    ["D8 (CN5)", "PA9", "USART1_TX → PC", "CP2102 RXD", "TX ↔ RX çapraz bağlanır"],
    ["D2 (CN9)", "PA10", "USART1_RX ← 'C' / 'N' komutları", "CP2102 TXD", ""],
    ["E5V (CN7)", "—", "Kart beslemesi (ölçüm modu)", "CP2102 5V", "JP5 jumper'ı [5-6] E5V"],
    ["5V (CN6)", "—", "ZMPT beslemesi", "ZMPT VCC", "ZMPT 3.3 V ile çalıştırılmaz"],
    ["3V3 (CN6)", "—", "Vbias bölücü, diyot kelepçesi", "Sinyal kartı ① ②", ""],
    ["GND", "—", "Ortak toprak", "Sinyal kartı, ZMPT, CP2102", "Tek noktada birleşsin"],
]
y = TY + 28
rect(15, y - 18, W - 30, 26, "#F1EFE8", "#CCC", 1, 3)
for x, h in zip(cols, hdr):
    text(x + 6, y, h, 12, "bold")
for r in rows:
    y += 25
    a(f'<line x1="15" y1="{y - 17}" x2="{W - 15}" y2="{y - 17}" stroke="#E2E0D8" stroke-width="1"/>')
    for x, c in zip(cols, r):
        text(x + 6, y, c, 11.5)

y += 36
lines(20, y, ["Güvenlik: Kutu prize takılıyken ST-LINK micro-USB'si asla takılı olmaz (izolatörün etrafından yalıtımsız yol oluşur). Programlama yalnızca fiş prizden çekiliyken.",
              "İlk test şebekesiz yapılır: firmware/test-talimati.md (JP5 = [1-2] STLK, veri ST-LINK sanal COM portundan; aynı paketler USART1'den de çıkar)."],
      11.5, lh=18, color="#A32D2D")

a("</svg>")
open("pin_semasi.svg", "w", encoding="utf-8").write("\n".join(out))
print("pin_semasi.svg yazıldı")
