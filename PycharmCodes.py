"""
Nova Coffee POS - Python Veri Sunucusu v2
==========================================
Uygulama backend.php yerine bu sunucuya bağlanır.
Tüm endpoint'ler PHP API'siyle birebir uyumludur.

KURULUM : pip install flask
ÇALIŞTIR: python nova_sunucu.py
"""

from flask import Flask, request, jsonify
import sqlite3
import json
from datetime import datetime

app = Flask(__name__)

DB_DOSYASI = "nova_coffee_veriler.db"

# ─────────────────────────────────────────
# CORS — Electron'dan gelen isteklere izin ver
# ─────────────────────────────────────────
@app.after_request
def cors_ekle(response):
    response.headers["Access-Control-Allow-Origin"]  = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

@app.route("/", methods=["OPTIONS"])
@app.route("/<path:p>", methods=["OPTIONS"])
def options_handler(p=""):
    return "", 200

# ─────────────────────────────────────────
# VERİTABANI KURULUMU
# ─────────────────────────────────────────
def veritabani_olustur():
    conn = sqlite3.connect(DB_DOSYASI)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS satislar (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            table_id            TEXT,
            table_name          TEXT,
            total               REAL DEFAULT 0,
            paid                REAL DEFAULT 0,
            remaining           REAL DEFAULT 0,
            complimentary       REAL DEFAULT 0,
            complimentary_reason TEXT,
            items_summary       TEXT,
            payment_method      TEXT,
            cost_total          REAL DEFAULT 0,
            created_at          TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS masraflar (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            date        TEXT,
            description TEXT,
            amount      REAL DEFAULT 0,
            created_at  TEXT NOT NULL
        )
    """)

    # localStorage yedekleri (her 5 sn)
    c.execute("""
        CREATE TABLE IF NOT EXISTS yedekler (
            id     INTEGER PRIMARY KEY AUTOINCREMENT,
            tarih  TEXT NOT NULL,
            veri   TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()
    print("✅ Veritabanı hazır:", DB_DOSYASI)


# ─────────────────────────────────────────
# ANA ENDPOINT — uygulamanın kullandığı
# ─────────────────────────────────────────
@app.route("/", methods=["GET", "POST"])
def ana_endpoint():
    action = request.args.get("action", "")

    # ── GET istekleri ──────────────────────────────────────
    if request.method == "GET":

        if action == "get_sales":
            return get_sales()

        if action == "get_expenses":
            return get_expenses()

        # Bilinmeyen action
        return jsonify({"success": True, "data": [], "action": action})

    # ── POST istekleri ─────────────────────────────────────
    if request.method == "POST":

        if action == "save_sale":
            return save_sale()

        if action == "add_expense":
            return add_expense()

        # localStorage yedekleme (her 5 sn)
        if action == "kaydet" or action == "":
            return kaydet_localStorage()

        return jsonify({"success": True})

    return jsonify({"success": True})


# ─────────────────────────────────────────
# /kaydet  — localStorage yedekleme
# ─────────────────────────────────────────
@app.route("/kaydet", methods=["POST"])
def kaydet_endpoint():
    return kaydet_localStorage()

def kaydet_localStorage():
    try:
        veri = request.get_json(force=True) or {}
        simdi = datetime.now().isoformat()
        conn = sqlite3.connect(DB_DOSYASI)
        c = conn.cursor()
        c.execute(
            "INSERT INTO yedekler (tarih, veri) VALUES (?, ?)",
            (simdi, json.dumps(veri, ensure_ascii=False))
        )
        conn.commit()
        conn.close()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 💾 localStorage yedeği alındı ({len(veri)} anahtar)")
        return jsonify({"success": True})
    except Exception as e:
        print("❌ Yedek hatası:", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────
# SATIŞ KAYDET
# ─────────────────────────────────────────
def save_sale():
    try:
        veri = request.get_json(force=True) or {}
        simdi = datetime.now().isoformat()

        table_id            = str(veri.get("tableId", ""))
        table_name          = str(veri.get("tableName", "Bilinmiyor"))
        total               = float(veri.get("total", 0))
        paid                = float(veri.get("paid", 0))
        remaining           = float(veri.get("remaining", 0))
        complimentary       = float(veri.get("complimentary", 0))
        complimentary_reason= str(veri.get("complimentaryReason", ""))
        items_summary       = str(veri.get("itemsSummary", ""))
        payment_method      = str(veri.get("paymentMethod", "diğer"))
        cost_total          = float(veri.get("costTotal", 0))

        conn = sqlite3.connect(DB_DOSYASI)
        c = conn.cursor()
        c.execute("""
            INSERT INTO satislar
                (table_id, table_name, total, paid, remaining,
                 complimentary, complimentary_reason, items_summary,
                 payment_method, cost_total, created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (table_id, table_name, total, paid, remaining,
              complimentary, complimentary_reason, items_summary,
              payment_method, cost_total, simdi))
        conn.commit()
        conn.close()

        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Satış kaydedildi | {table_name} | {paid}₺ | {payment_method}")
        return jsonify({"success": True})

    except Exception as e:
        print("❌ Satış kayıt hatası:", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────
# SATIŞ LİSTESİ
# ─────────────────────────────────────────
def get_sales():
    try:
        conn = sqlite3.connect(DB_DOSYASI)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM satislar ORDER BY created_at DESC")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return jsonify({"success": True, "data": rows})
    except Exception as e:
        print("❌ Satış listesi hatası:", e)
        return jsonify({"success": False, "data": [], "error": str(e)}), 500


# ─────────────────────────────────────────
# MASRAF KAYDET
# ─────────────────────────────────────────
def add_expense():
    try:
        veri   = request.get_json(force=True) or {}
        simdi  = datetime.now().isoformat()
        tarih  = str(veri.get("date",        simdi[:10]))
        aciklama = str(veri.get("description", ""))
        tutar  = float(veri.get("amount",    0))

        conn = sqlite3.connect(DB_DOSYASI)
        c = conn.cursor()
        c.execute("""
            INSERT INTO masraflar (date, description, amount, created_at)
            VALUES (?,?,?,?)
        """, (tarih, aciklama, tutar, simdi))
        conn.commit()
        conn.close()

        print(f"[{datetime.now().strftime('%H:%M:%S')}] 💸 Masraf kaydedildi | {aciklama} | {tutar}₺")
        return jsonify({"success": True})

    except Exception as e:
        print("❌ Masraf kayıt hatası:", e)
        return jsonify({"success": False, "error": str(e)}), 500


# ─────────────────────────────────────────
# MASRAF LİSTESİ
# ─────────────────────────────────────────
def get_expenses():
    try:
        conn = sqlite3.connect(DB_DOSYASI)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM masraflar ORDER BY date DESC")
        rows = [dict(r) for r in c.fetchall()]
        conn.close()
        return jsonify({"success": True, "data": rows})
    except Exception as e:
        print("❌ Masraf listesi hatası:", e)
        return jsonify({"success": False, "data": [], "error": str(e)}), 500


# ─────────────────────────────────────────
# DURUM
# ─────────────────────────────────────────
@app.route("/durum", methods=["GET"])
def durum():
    conn = sqlite3.connect(DB_DOSYASI)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM satislar");  s = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM masraflar"); m = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM yedekler");  y = c.fetchone()[0]
    conn.close()
    return jsonify({
        "durum": "çalışıyor ✅",
        "satis_sayisi":  s,
        "masraf_sayisi": m,
        "yedek_sayisi":  y,
        "veritabani":    DB_DOSYASI
    })


# ─────────────────────────────────────────
# GÜNLÜK RAPOR
# ─────────────────────────────────────────
@app.route("/rapor/gunluk", methods=["GET"])
def gunluk_rapor():
    tarih = request.args.get("tarih", datetime.now().strftime("%Y-%m-%d"))
    conn  = sqlite3.connect(DB_DOSYASI)
    c     = conn.cursor()

    c.execute("""
        SELECT table_name, paid, total, remaining, payment_method,
               items_summary, complimentary, complimentary_reason, created_at
        FROM satislar WHERE DATE(created_at) = ?
        ORDER BY created_at DESC
    """, (tarih,))
    satislar = c.fetchall()

    c.execute("""
        SELECT description, amount, date FROM masraflar
        WHERE date = ? ORDER BY date DESC
    """, (tarih,))
    masraflar = c.fetchall()
    conn.close()

    ciro   = sum(s[1] for s in satislar)
    masraf = sum(m[1] for m in masraflar)
    ikram  = sum(s[6] for s in satislar)
    nakit  = sum(s[1] for s in satislar if s[4] == "nakit")
    kart   = sum(s[1] for s in satislar if s[4] == "kart")
    diger  = sum(s[1] for s in satislar if s[4] not in ("nakit","kart"))

    return jsonify({
        "tarih":          tarih,
        "toplam_ciro":    round(ciro,   2),
        "nakit":          round(nakit,  2),
        "kart":           round(kart,   2),
        "diger":          round(diger,  2),
        "toplam_ikram":   round(ikram,  2),
        "toplam_masraf":  round(masraf, 2),
        "net_kar":        round(ciro - masraf, 2),
        "satis_sayisi":   len(satislar),
        "satislar": [
            {"masa": s[0], "odenen": s[1], "toplam": s[2],
             "yontem": s[4], "urunler": s[5], "ikram": s[6], "zaman": s[8]}
            for s in satislar
        ],
        "masraflar": [
            {"aciklama": m[0], "tutar": m[1], "tarih": m[2]}
            for m in masraflar
        ]
    })


# ─────────────────────────────────────────
# AYLIK RAPOR
# ─────────────────────────────────────────
@app.route("/rapor/aylik", methods=["GET"])
def aylik_rapor():
    ay   = request.args.get("ay", datetime.now().strftime("%Y-%m"))
    conn = sqlite3.connect(DB_DOSYASI)
    c    = conn.cursor()

    c.execute("""
        SELECT table_name, paid, total, remaining, payment_method,
               items_summary, complimentary, complimentary_reason, created_at
        FROM satislar WHERE strftime('%Y-%m', created_at) = ?
        ORDER BY created_at DESC
    """, (ay,))
    satislar = c.fetchall()

    c.execute("""
        SELECT description, amount, date FROM masraflar
        WHERE strftime('%Y-%m', date) = ?
        ORDER BY date DESC
    """, (ay,))
    masraflar = c.fetchall()
    conn.close()

    ciro   = sum(s[1] for s in satislar)
    masraf = sum(m[1] for m in masraflar)
    ikram  = sum(s[6] for s in satislar)
    nakit  = sum(s[1] for s in satislar if s[4] == "nakit")
    kart   = sum(s[1] for s in satislar if s[4] == "kart")
    diger  = sum(s[1] for s in satislar if s[4] not in ("nakit","kart"))

    gunler = {}
    for s in satislar:
        gun = (s[8] or "")[:10]
        if gun not in gunler:
            gunler[gun] = {"ciro": 0, "satis": 0}
        gunler[gun]["ciro"]  += s[1]
        gunler[gun]["satis"] += 1

    return jsonify({
        "ay":             ay,
        "toplam_ciro":    round(ciro,   2),
        "nakit":          round(nakit,  2),
        "kart":           round(kart,   2),
        "diger":          round(diger,  2),
        "toplam_ikram":   round(ikram,  2),
        "toplam_masraf":  round(masraf, 2),
        "net_kar":        round(ciro - masraf, 2),
        "satis_sayisi":   len(satislar),
        "gun_bazli": [
            {"gun": g, "ciro": round(v["ciro"], 2), "satis": v["satis"]}
            for g, v in sorted(gunler.items(), reverse=True)
        ]
    })


# ─────────────────────────────────────────
# BAŞLAT
# ─────────────────────────────────────────
if __name__ == "__main__":
    veritabani_olustur()
    print()
    print("=" * 50)
    print("  Nova Coffee POS - Veri Sunucusu v2")
    print("=" * 50)
    print("  Adres  : http://localhost:5000")
    print("  Durum  : http://localhost:5000/durum")
    print("  Günlük : http://localhost:5000/rapor/gunluk")
    print("  Aylık  : http://localhost:5000/rapor/aylik")
    print("=" * 50)
    print("  Uygulamayı aç → veriler otomatik akmaya başlar")
    print("  Durdurmak için: Ctrl+C")
    print("=" * 50)
    print()
    app.run(host="0.0.0.0", port=5000, debug=False)