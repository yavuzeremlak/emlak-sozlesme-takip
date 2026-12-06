import requests
import re

def tr_lower(text):
    return text.replace("İ", "i").replace("I", "ı").lower().strip()

def extract_text_from_image(file_bytes, filename):
    url = "https://api.ocr." + "space/parse/image"
    payload = {

        "apikey": st.secrets.get("OCR_API_KEY", "K8266791230446188957") if "st" in globals() else "SIZIN_API_ANAHTARINIZ",

        "language": "auto",
        "isTable": "False",
        "detectOrientation": "True",
        "scale": "True",
        "OCREngine": "2"
    }
    files = {"file": (filename, file_bytes)}
    
    try:
        response = requests.post(url, data=payload, files=files, timeout=30)
        if response.status_code != 200:
            return None, f"Sunucu hatası (Kod: {response.status_code})"
        result = response.json()
        if result.get("IsErroredOnProcessing"):
            return None, result.get("ErrorMessage", ["Okuma hatası"])[0]
        
        parsed_results = result.get("ParsedResults", [])
        if not parsed_results:
            return None, "Belgede okunabilir metin bulunamadı."
            
        full_text = parsed_results[0].get("ParsedText", "")
        return full_text, None
    except Exception as e:
        return None, f"Bağlantı hatası: {str(e)}"

def parse_contract_text(raw_text):
    data = {}
    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    
    # Sol sütun etiketleri (Türkçe küçük harfe göre)
    labels = {
        "kira sözleşmesi", "dairesi", "mahallesi", "cadde/sokağı", "numarası",
        "kiralananın cinsi", "kiralayanın adı soyadı", "kiralayanın t.c. kimlik no",
        "kiralayanın adresi", "kiracının adı soyadı", "kiracının t.c. kimlik no",
        "kiracının adresi", "kiranın başlangıç tarihi", "kira süresi",
        "yıllık kira bedeli", "aylık kira bedeli", "kira bedelinin ödeme şekli",
        "kiralananın kullanım şekli", "kiralananın durumu",
        "kiralananla birlikte teslim", "edilen demirbaşlar"
    }

    # 1. Alt kısımdaki etiketli satırları doğrudan yakala
    for line in lines:
        low = tr_lower(line)
        if "doğalgaz sayaç no:" in low:
            data["dogalgaz_no"] = line.split(":", 1)[1].strip()
        elif "elektrik sayaç no:" in low:
            data["elektrik_no"] = line.split(":", 1)[1].strip()
        elif "dask poliçe no:" in low:
            data["dask_no"] = line.split(":", 1)[1].strip()
        elif "su sayaç no:" in low:
            data["su_no"] = line.split(":", 1)[1].strip()
        elif "apartman şifresi:" in low:
            data["apartman_sifresi"] = line.split(":", 1)[1].strip()
        elif low.startswith("kiracı:") or low.startswith("kıracı:"):
            data["kiraci_ad"] = line.split(":", 1)[1].strip()
        elif low.startswith("kiralayan:") or low.startswith("kıralayan:"):
            data["kiraya_veren_ad"] = line.split(":", 1)[1].strip()

    # 2. Sadece sağ sütun değerlerini temiz şekilde topla
    values = []
    demirbas_parts = []
    in_demirbas = False

    for line in lines:
        low = tr_lower(line)
        if any(k in low for k in ["doğalgaz sayaç", "elektrik sayaç", "dask poliçe", "su sayaç", "apartman şifresi", "kiracı:", "kıracı:", "kiralayan:", "kıralayan:"]):
            break
        if low in labels or "helloworld" in low or low.startswith("[note:"):
            continue

            
        if in_demirbas:
            demirbas_parts.append(line)
        else:
            values.append(line)
            if low in ["eşyasız", "eşyalı", "boş", "boyalı"]:
                in_demirbas = True


    if demirbas_parts:
        data["demirbaslar"] = " ".join(demirbas_parts)

    # 3. Sıraya göre mülk bilgilerini ve isimleri eşleştir
    if len(values) >= 1:
        data["il_ilce"] = values[0]
    if len(values) >= 2:
        data["mahalle"] = values[1]
    if len(values) >= 3:
        data["cadde_sokak"] = values[2]
    if len(values) >= 4:
        data["numara"] = values[3]
    if len(values) >= 5:
        data["cinsi"] = values[4]

    # T.C. Kimlik Numaraları ve hemen üstlerindeki İsimler
    for idx, v in enumerate(values):
        clean_v = v.replace(" ", "")
        if re.fullmatch(r"\d{11}", clean_v):
            if "kiraya_veren_tc" not in data:
                data["kiraya_veren_tc"] = clean_v
                if idx > 0 and "kiraya_veren_ad" not in data:
                    data["kiraya_veren_ad"] = values[idx - 1]
            elif "kiraci_tc" not in data:
                data["kiraci_tc"] = clean_v
                if idx > 0 and "kiraci_ad" not in data:
                    data["kiraci_ad"] = values[idx - 1]

        # Tarihler
        dates = re.findall(r"\d{2}[./-]\d{2}[./-]\d{4}", v)
        if len(dates) >= 2:
            data["baslangic_tarihi"] = dates[0].replace(".", "/").replace("-", "/")
            data["bitis_tarihi"] = dates[1].replace(".", "/").replace("-", "/")
        # IBAN / Ödeme şekli
        elif "tr" in tr_lower(v) and any(ch.isdigit() for ch in v) and len(v) > 15:
            data["odeme_sekli"] = v
        # Kira süresi
        elif re.search(r"\d+\s*(yıl|ay)", tr_lower(v)):
            data["akdin_suresi"] = v
        # Kira bedelleri
        elif "tl" in tr_lower(v) and any(ch.isdigit() for ch in v):
            if "yillik_kira" not in data:
                data["yillik_kira"] = v
            elif "aylik_kira" not in data:
                data["aylik_kira"] = v

    # Kullanım şekli ve Durumu (Ödeme şeklinden sonra gelen 2 satır)
    for idx, v in enumerate(values):
        if v == data.get("odeme_sekli"):
            if idx + 1 < len(values):
                data["kullanim_amaci"] = values[idx + 1]
            if idx + 2 < len(values):
                data["simdiki_durumu"] = values[idx + 2]

    return data
