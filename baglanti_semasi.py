# Akıllı Priz – bağlantı şeması üretici. Çalıştır: python baglanti_semasi.py  →  baglanti_semasi.svg
# PNG/PDF: rsvg-convert -z 2 -f png -o baglanti_semasi.png baglanti_semasi.svg ; rsvg-convert -f pdf -o baglanti_semasi.pdf baglanti_semasi.svg
# Akıllı Priz – bağlantı şeması (elektrikçi için) üretici
W, H = 1700, 1515
out = []
def a(s): out.append(s)
def esc(t): return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")

def text(x, y, s, size=12, weight="normal", anchor="start", color="#222", rot=None, italic=False):
    tr = f' transform="rotate({rot} {x} {y})"' if rot else ""
    st = ' font-style="italic"' if italic else ""
    a(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}"{tr}{st}>{esc(s)}</text>')

def lines(x, y, arr, size=12, lh=None, anchor="start", color="#222", first_bold=False):
    lh = lh or size*1.3
    for i, s in enumerate(arr):
        bold = "bold" if (first_bold and i == 0) or s.startswith("**") else "normal"
        text(x, y + i*lh, s.strip("*"), size, bold, anchor, color)

def rect(x, y, w, h, fill, stroke, sw=1.5, rx=6, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

def path(d, color, w=2.6, dash=None, cap="round"):
    ds = f' stroke-dasharray="{dash}"' if dash else ""
    a(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="{cap}"{ds}/>')

def poly(pts, color, w=2.6, dash=None):
    path("M " + " L ".join(f"{x} {y}" for x, y in pts), color, w, dash)

def vhop(x, y1, y2, ycross, color, w=2.6):
    # dikey çizgi, yatay bir çizginin üstünden köprüyle geçer (y1 < y2)
    path(f"M {x} {y1} L {x} {ycross-7} A 7 7 0 0 1 {x} {ycross+7} L {x} {y2}", color, w)

def pe(pts):
    poly(pts, "#2E8B2E", 3.2); poly(pts, "#F2D21B", 3.2, dash="7 7")

def dot(x, y, c="#222"): a(f'<circle cx="{x}" cy="{y}" r="3.6" fill="{c}"/>')
def term(x, y): a(f'<circle cx="{x}" cy="{y}" r="4.5" fill="white" stroke="#222" stroke-width="1.6"/>')

def badge(x, y, n):
    a(f'<circle cx="{x}" cy="{y}" r="10" fill="#222"/>')
    text(x, y+4.2, str(n), 11.5, "bold", "middle", "white")

def gland(x, y, label, vertical=True, lab_dx=0, lab_dy=0, anchor="middle"):
    if vertical: rect(x-9, y-20, 18, 40, "#9a9a9a", "#555", 1.3, 3)
    else:        rect(x-20, y-9, 40, 18, "#9a9a9a", "#555", 1.3, 3)
    for i, s in enumerate(label.split("\n")):
        text(x+lab_dx, y+lab_dy+i*13, s, 11, "bold", anchor, "#444")

L_C, N_C = "#7B3F12", "#1F5FBF"
SIG, PWR5, GND_C, USB_C = "#0F6E56", "#C0392B", "#111111", "#534AB7"

a(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="DejaVu Sans">')
a(f'<rect width="{W}" height="{H}" fill="white"/>')
text(W/2, 38, "Akıllı Priz Prototipi – Bağlantı Şeması (elektrikçi için)", 22, "bold", "middle")
text(W/2, 62, "Sürüm 2 · 13 Aralık 2026 · Kaynak: sistem.md ve Akilli_Priz_Alinacak_Malzemeler.pdf · Ölçekli değildir; parçaların gerçek yerleşimi farklı olabilir", 12, "normal", "middle", "#555")

# ---------------- Duvar prizi ve giriş kablosu ----------------
rect(25, 140, 140, 80, "#F1EFE8", "#666")
lines(95, 165, ["Duvar prizi", "230 V, 50 Hz", "(L, N, PE)"], 12, anchor="middle", first_bold=True)
poly([(165, 170), (248, 170)], "#777", 14)          # kılıf
lines(205, 128, ["H05VV-F 3G1,5", "topraklı fişli kablo"], 10.5, anchor="middle", color="#444")

# ---------------- SİGORTA KUTUSU (230 V) ----------------
rect(258, 82, 650, 588, "#FCEBEB", "#A32D2D", 2.4, 10)
text(275, 104, "SİGORTA KUTUSU (8 modül, sıva üstü) – 230 V BÖLGESİ", 14, "bold", color="#A32D2D")
poly([(295, 280), (890, 280)], "#999", 6, dash="2 6")
text(595, 272, "DIN ray", 10.5, anchor="middle", color="#777")

gland(258, 170, "M20 rakor\n(giriş kablosu)", True, 0, 40)

# RCBO
rect(310, 200, 140, 160, "#F7C1C1", "#A32D2D", 1.8)
lines(380, 228, ["RCBO", "Schneider A9D32616", "iDPN N Vigi, 1P+N", "16 A, C eğrisi", "30 mA, A tipi", "(2 modül)", "üst: giriş · alt: çıkış"], 11, anchor="middle", first_bold=True)
for x, lab in ((345, "N"), (415, "L")):
    term(x, 200); term(x, 360)
    text(x, 196 - 6, "", 10)
text(334, 216, "N", 10.5, "bold"); text(422, 216, "L", 10.5, "bold")
text(334, 352, "N", 10.5, "bold"); text(422, 352, "L", 10.5, "bold")

# Priz
rect(740, 200, 130, 160, "#F7C1C1", "#A32D2D", 1.8)
lines(805, 226, ["ÇIKIŞ PRİZİ", "Ray tipi Schuko", "Schneider A9A15310", "(2.5 modül)", "", "Ölçülen cihaz", "buraya takılır"], 11, anchor="middle", first_bold=True)
term(770, 360); term(805, 360); term(840, 200)
text(770, 352, "L", 10.5, "bold", "middle"); text(805, 352, "N", 10.5, "bold", "middle"); text(840, 216, "PE", 10.5, "bold", "middle")

# WAGO'lar
for x, lab in ((325, "WAGO-N"), (395, "WAGO-L")):
    rect(x, 395, 40, 35, "#FFF6D6", "#B8860B", 1.5, 4)
    text(x+20, 416, "221", 10, "bold", "middle", "#7a5a00")
    text(x+20, 444 if lab == "WAGO-N" else 444, "", 1)
text(300, 412, "WAGO-N", 10, "bold", "end", "#7a5a00")
text(441, 392, "WAGO-L", 10, "bold", "start", "#7a5a00")

# Sigorta (kablolu yuva)
rect(450, 508, 80, 24, "#F7C1C1", "#A32D2D", 1.5, 10)
text(490, 524, "250 mA", 10.5, "bold", "middle")
lines(490, 552, ["sigorta (yavaş, 5×20)", "kablolu yuva"], 10, anchor="middle", color="#444")

# ZMPT
rect(560, 490, 110, 130, "#F7C1C1", "#A32D2D", 1.8, 6)
rect(670, 490, 120, 130, "#DCEBFA", "#185FA5", 1.8, 6)
lines(615, 512, ["ZMPT101B", "230 V tarafı", "(vida klemens", "açıkta: kutu", "içinde kalmalı)"], 10.5, anchor="middle", first_bold=True)
lines(730, 512, ["izole çıkış", "LM358, 5 V ile", "beslenir", "", "OUT", "GND", "VCC"], 10.5, anchor="middle", first_bold=True)
term(560, 520); term(560, 595)
text(568, 600, "", 1)
for y in (530, 555, 580): term(790, y)
text(552, 515, "L", 10.5, "bold", "end"); text(552, 590, "N", 10.5, "bold", "end")

# ---- 230 V kablolama ----
# giriş damarları
pe([(266, 150), (290, 150), (290, 115), (840, 115), (840, 196)])
poly([(266, 165), (415, 165), (415, 196)], L_C)
poly([(266, 180), (345, 180), (345, 196)], N_C)
# RCBO çıkış -> WAGO
poly([(345, 364), (345, 395)], N_C)
poly([(415, 364), (415, 395)], L_C)
# N çıkış 1 -> priz N ; N çıkış 2 -> ZMPT N
poly([(355, 430), (355, 445), (805, 445), (805, 364)], N_C)
poly([(335, 430), (335, 595), (556, 595)], N_C)
# L çıkış 1 -> SCT -> priz L ; L çıkış 2 -> sigorta -> ZMPT L
poly([(435, 412), (770, 412), (770, 364)], L_C)
vhop(415, 430, 520, 445, L_C)
poly([(415, 520), (450, 520)], L_C)
poly([(530, 520), (556, 520)], L_C)

# SCT-013 halkası (yalnız L etrafında)
a('<ellipse cx="600" cy="412" rx="11" ry="24" fill="none" stroke="#E08A00" stroke-width="6"/>')
lines(600, 375, ["SCT-013-020"], 11, anchor="middle", color="#9a5a00", first_bold=True)
lines(640, 393, [""], 1)
# SCT kablosu (düşük gerilim) -> M12 rakor 1
path("M 600 436 L 600 438", "#555", 4)
vhop(600, 436, 462, 445, "#555", 4)
poly([(600, 462), (900, 462)], "#555", 4)
text(690, 478, "SCT kablosu (3.5 mm fişli, ~1 m)", 10.5, color="#444")

# ZMPT çıkış telleri -> M12 rakor 2
poly([(794, 530), (870, 530), (880, 545), (900, 545)], SIG, 2.2)
poly([(794, 555), (900, 555)], GND_C, 2.2)
poly([(794, 580), (870, 580), (880, 565), (900, 565)], PWR5, 2.2)

gland(908, 462, "M12 rakor", True, 0, -28)
gland(908, 555, "M12 rakor", True, 0, 40)

# kutular arası
poly([(917, 462), (980, 462)], "#555", 4)
poly([(917, 545), (980, 545)], SIG, 2.2); poly([(917, 555), (980, 555)], GND_C, 2.2); poly([(917, 565), (980, 565)], PWR5, 2.2)

# ---------------- PROJE KUTUSU (düşük gerilim) ----------------
rect(980, 82, 690, 840, "#E6F1FB", "#185FA5", 2.4, 10)
text(997, 104, "PROJE KUTUSU (tahta / plastik, yalıtkan) – DÜŞÜK GERİLİM BÖLGESİ", 14, "bold", color="#185FA5")
a('<rect x="980" y="448" width="10" height="28" fill="#333"/>'); a('<rect x="980" y="535" width="10" height="40" fill="#333"/>')
text(1000, 440, "geçiş deliği", 9.5, color="#555"); text(1000, 600, "geçiş deliği", 9.5, color="#555")

# 3.5 mm jak
rect(1015, 447, 55, 30, "#FAC775", "#9a5a00", 1.5, 4)
text(1042, 466, "jak", 10.5, "bold", "middle")
lines(1042, 497, ["3.5 mm dişi", "jak (şase)"], 10, anchor="middle", color="#444")
poly([(990, 462), (1015, 462)], "#555", 4)
poly([(1070, 455), (1100, 455)], SIG, 2.2); poly([(1070, 469), (1100, 469)], SIG, 2.2)

# ZMPT telleri proje kutusunda
poly([(990, 545), (1100, 545)], SIG, 2.2)
poly([(990, 555), (1010, 555), (1010, 660), (1380, 660)], GND_C, 2.2)
poly([(990, 565), (998, 565), (998, 675), (1380, 675)], PWR5, 2.2)

# Sinyal kartı
rect(1100, 380, 220, 240, "#E1F5EE", "#0F6E56", 1.8)
text(1210, 398, "SİNYAL KOŞULLANDIRMA KARTI", 11, "bold", "middle", "#0F6E56")
text(1210, 412, "(delikli plaket, M3 distanslarla)", 9.5, "normal", "middle", "#444")
rect(1110, 420, 200, 85, "#9FE1CB", "#0F6E56", 1, 4)
lines(1118, 436, ["Akım kanalı", "Vbias 1.65 V: 10k/10k", "+ 10 µF ∥ 100 nF", "RC: 910 Ω + 68 nF", "2 × 1N5819 koruma"], 10, first_bold=True)
rect(1110, 520, 200, 85, "#9FE1CB", "#0F6E56", 1, 4)
lines(1118, 536, ["Gerilim kanalı", "bölücü 10k + (2 × 10k seri)", "→ 1.67 V ortalama", "+ 10 nF", "diyot yok"], 10, first_bold=True)
for y in (455, 469, 545): term(1100, y)
text(1094, 451, "", 1)
# NUCLEO
rect(1380, 130, 270, 600, "#B5D4F4", "#185FA5", 1.8, 8)
lines(1480, 190, ["NUCLEO-G474RE", "(STM32G474RE)"], 13, anchor="middle", first_bold=True)
lines(1480, 237, ["Timer → 12.8 kHz tetik", "ADC1 + ADC2 eşzamanlı", "dahili OPAMP ×8", "DMA çift tampon, USART", "", "JP5 = [5-6] E5V", "(kart CP2102'den beslenir)", "", "Pin numaraları CubeMX'te", "kesinleşecek; burada", "yalnızca işlevler var."], 10.5, anchor="middle")
# kart -> NUCLEO
rows = [(430, SIG, "ADC (akım ×1)"), (448, SIG, "OPAMP giriş (akım ×8)"), (466, SIG, "OPAMP ref ← Vbias"),
        (490, PWR5, "3V3 → kart"), (508, GND_C, "GND → kart"), (560, SIG, "ADC2 (gerilim)"),
        (660, GND_C, "GND (ZMPT)"), (675, PWR5, "5V → ZMPT VCC")]
for y, c, lab in rows:
    if y < 650: poly([(1320, y), (1380, y)], c, 2.2)
    term(1380, y)
    text(1388, y+4, lab, 10.5)

# ST-LINK
rect(1575, 118, 46, 18, "#555", "#333", 1, 3)
lines(1598, 152, ["ST-LINK", "micro-USB"], 9.5, anchor="middle", color="#A32D2D", first_bold=True)
lines(1598, 180, ["yalnızca fiş", "prizden", "çekiliyken", "(programlama)"], 9, anchor="middle", color="#A32D2D")
# alt pinler
for x, lab in ((1440, "E5V"), (1490, "GND"), (1540, "TX"), (1590, "RX")):
    term(x, 730); text(x, 720, lab, 10, "bold", "middle")

# CP2102
rect(1420, 790, 200, 70, "#CECBF6", "#534AB7", 1.8)
lines(1520, 820, ["CP2102 USB-UART", "(HW-598, USB-A uçlu)"], 10.5, anchor="middle", first_bold=True)
for x, lab, c in ((1440, "5V", PWR5), (1490, "GND", GND_C), (1540, "RXD", SIG), (1590, "TXD", SIG)):
    term(x, 790); text(x, 806, lab, 9.5, "bold", "middle")
    poly([(x, 734), (x, 786)], c, 2.2)
a('<path d="M 1540 742 l -5 9 l 10 0 z" fill="#0F6E56"/>')   # TX -> RXD (aşağı)
a('<path d="M 1590 778 l -5 -9 l 10 0 z" fill="#0F6E56"/>')   # TXD -> RX (yukarı)

# ADuM3160
rect(1180, 795, 170, 60, "#CECBF6", "#534AB7", 1.8)
lines(1265, 818, ["USB izolatörü", "ADuM3160 (kutulu)"], 10.5, anchor="middle", first_bold=True)
text(1352, 790, "cihaz", 9, anchor="start", color="#534AB7"); text(1178, 790, "PC", 9, anchor="end", color="#534AB7")
poly([(1420, 825), (1350, 825)], USB_C, 5)
poly([(1180, 825), (1120, 825), (1120, 937)], USB_C, 5)
a('<rect x="1106" y="915" width="28" height="12" fill="#333"/>')
lines(1140, 902, ["kablo çıkışı: delik + lastik geçiş,", "kablo bağıyla gerilim alma"], 9.5, color="#444")
lines(1128, 862, ["USB uzatma 1.5 m"], 10, color=USB_C)

# PC
rect(1035, 947, 200, 70, "#EEEDFE", "#534AB7", 1.6)
lines(1135, 972, ["PC (Python)", "laptop bataryada çalışsın"], 10.5, anchor="middle", first_bold=True)
text(1135, 1007, "dışarı çıkan tek kablo", 9.5, "normal", "middle", "#555")

# ---------------- numara rozetleri ----------------
for (x, y, n) in [(370, 156, 1), (310, 191, 2), (560, 130, 3), (430, 380, 4), (330, 380, 5),
                  (690, 401, 6), (690, 436, 7), (432, 486, 8), (450, 606, 9),
                  (855, 450, 10), (850, 520, 11), (1350, 400, 12), (1250, 650, 13),
                  (1625, 762, 14), (1385, 815, 15)]:
    badge(x, y, n)

# ---------------- alt bölüm: lejant, liste, notlar ----------------
y0 = 1045
text(25, y0, "Bağlantı listesi – 230 V tarafı", 14, "bold", color="#A32D2D")
lines(25, y0+24, [
 "1  Fişli kablo kahverengi → RCBO giriş L",
 "2  Fişli kablo mavi → RCBO giriş N",
 "3  Fişli kablo sarı-yeşil → priz PE (RCBO'ya girmez)",
 "4  RCBO çıkış L → WAGO-L",
 "5  RCBO çıkış N → WAGO-N",
 "6  WAGO-L → SCT-013'ün içinden → priz L",
 "7  WAGO-N → priz N",
 "8  WAGO-L → 250 mA sigorta → ZMPT L",
 "9  WAGO-N → ZMPT N",
 "",
 "**İletkenler: 1.5 mm² tek damar (kahverengi, mavi, sarı-yeşil).",
 "Çok telli uçlarda (fişli kablo) izoleli yüksük. Her WAGO",
 "221-413'te 3 delik dolu: 1 giriş + 2 çıkış.",
], 12, 19)

text(590, y0, "Bağlantı listesi – düşük gerilim tarafı", 14, "bold", color="#185FA5")
lines(590, y0+24, [
 "10  SCT-013 kablosu → M12 rakor → 3.5 mm jak → kart akım girişi",
 "     (fişin bir ucu Vbias'a, öbürü filtreye; harici yük direnci yok)",
 "11  ZMPT çıkışı (OUT, GND, VCC) → M12 rakor → proje kutusu",
 "12  Kart ↔ NUCLEO: akım (ADC ×1 ve OPAMP ×8), Vbias,",
 "     gerilim (ADC2); NUCLEO 3V3 ve GND → kart",
 "13  ZMPT VCC → NUCLEO 5V · GND → GND · OUT → kart",
 "14  CP2102 → NUCLEO: 5V → E5V · GND → GND ·",
 "     TXD → RX · RXD ← TX (çapraz)",
 "15  CP2102 → ADuM3160 → USB uzatma → PC",
], 12, 19)

text(1160, y0, "Çizgiler", 14, "bold")
leg = [(L_C, "L (faz) – kahverengi", None), (N_C, "N (nötr) – mavi", None), ("PE", "PE (toprak) – sarı-yeşil", None),
       ("#555", "Sensör kablosu (SCT)", 4), (SIG, "Sinyal / veri teli", 2.2), (PWR5, "5 V / 3.3 V besleme", 2.2),
       (GND_C, "GND (düşük gerilim şasesi)", 2.2), (USB_C, "USB kablosu", 5)]
for i, (c, lab, w) in enumerate(leg):
    yy = y0 + 22 + i*21
    if c == "PE": pe([(1160, yy), (1205, yy)])
    else: poly([(1160, yy), (1205, yy)], c, w or 2.6)
    text(1215, yy+4, lab, 11.5)
yy = y0 + 22 + len(leg)*21
path(f"M 1160 {yy} L 1176 {yy} A 7 7 0 0 1 1190 {yy} L 1205 {yy}", "#555", 2.2)
poly([(1183, yy-12), (1183, yy+12)], "#555", 2.2)
text(1215, yy+4, "köprü: kesişen teller BAĞLI DEĞİL", 11.5)
a(f'<circle cx="1183" cy="{yy+24}" r="4.5" fill="white" stroke="#222" stroke-width="1.6"/>')
text(1215, yy+28, "klemens / bağlantı noktası", 11.5)

y1 = 1335
text(25, y1, "Elektrikçi için notlar", 14, "bold")
lines(25, y1+24, [
 "• Schuko fiş iki yönde takılabilir: kahverengi her zaman faz olmayabilir. Fiş prizdeyken L ve N'nin ikisi de tehlikeli kabul edilir. Sistem iki yönde de doğru ölçer.",
 "• SCT-013'ün çekirdeğinden yalnızca 6 numaralı L teli geçer (N de geçerse ölçüm sıfır çıkar). Kettle ve saç kurutma ≤ 2.2 kW ise tel çekirdekten 2 tur, değilse 1 tur geçirilir.",
 "• 230 V iletkenler proje kutusuna girmez. İki kutu arasında yalnızca sensör çıkışları var; bunlar sigorta kutusunda 230 V tellerden ayrı yönlendirilip kablo bağıyla sabitlenir.",
 "• Rakor: M20 giriş kablosu için (çekince klemens zorlanmamalı). M12 ×2 sigorta kutusundan çıkan iki sensör kablosu için; proje kutusunda delik + lastik geçiş yeterli.",
 "• ZMPT modülünün 230 V tarafındaki vida klemensleri ve lehim noktaları açıkta: modül sigorta kutusunun içinde, elle erişilemeyecek yerde, distanslarla sabitlenir.",
 "• Enerji vermeden önce sistem.md 8.1'deki multimetre kontrolleri (L/N/PE ile kart GND arası açık devre, PE süreklilik) ve RCBO test butonu. ST-LINK micro-USB, fiş prizdeyken asla takılı olmaz.",
], 12, 20)

a('</svg>')
open("baglanti_semasi.svg", "w", encoding="utf-8").write("\n".join(out))
