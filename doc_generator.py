from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import io

def create_contract_docx(data):
    doc = Document()
    
    for section in doc.sections:
        section.top_margin = Cm(1.2)
        section.bottom_margin = Cm(1.2)
        section.left_margin = Cm(1.5)
        section.right_margin = Cm(1.5)

    # Başlık (Altı çizili, ortalı)
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(8)
    run = title.add_run("KİRA SÖZLEŞMESİ")
    run.bold = True
    run.underline = True
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)

    # Görseldeki Birebir 18 Satırlık Tablo
    rows_data = [
        ("Dairesi", data.get("il_ilce", "")),
        ("Mahallesi", data.get("mahalle", "")),
        ("Cadde/Sokağı", data.get("cadde_sokak", "")),
        ("Numarası", data.get("numara", "")),
        ("Kiralananın Cinsi", data.get("cinsi", "")),
        ("Kiralayanın Adı Soyadı", data.get("kiraya_veren_ad", "")),
        ("Kiralayanın T.C. Kimlik No", data.get("kiraya_veren_tc", "")),
        ("Kiralayanın Adresi", data.get("kiraya_veren_adres", "")),
        ("Kiracının Adı Soyadı", data.get("kiraci_ad", "")),
        ("Kiracının T.C. Kimlik No", data.get("kiraci_tc", "")),
        ("Kiracının Adresi", data.get("kiraci_adres", "")),
        ("Kiranın Başlangıç Tarihi", f"{data.get('baslangic_tarihi', '')}//{data.get('bitis_tarihi', '')}"),
        ("Kira Süresi", data.get("akdin_suresi", "")),
        ("Yıllık Kira Bedeli", data.get("yillik_kira", "")),
        ("Aylık Kira Bedeli", data.get("aylik_kira", "")),
        ("Kira Bedelinin Ödeme Şekli", data.get("odeme_sekli", "")),
        ("Kiralananın kullanım şekli", data.get("kullanim_amaci", "")),
        ("Kiralananın Durumu", data.get("simdiki_durumu", "")),
        ("Kiralananla Birlikte Teslim Edilen Demirbaşlar", data.get("demirbaslar", "")),
    ]

    table = doc.add_table(rows=len(rows_data), cols=2)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    for idx, (label, val) in enumerate(rows_data):
        row = table.rows[idx]
        row.cells[0].width = Cm(6.2)
        row.cells[1].width = Cm(11.8)
        
        p0 = row.cells[0].paragraphs[0]
        p0.paragraph_format.space_before = Pt(2)
        p0.paragraph_format.space_after = Pt(2)
        if idx == len(rows_data) - 1:
            p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r0 = p0.add_run(label)
        r0.bold = True
        r0.font.name = "Times New Roman"
        r0.font.size = Pt(10)

        p1 = row.cells[1].paragraphs[0]
        p1.paragraph_format.space_before = Pt(2)
        p1.paragraph_format.space_after = Pt(2)
        r1 = p1.add_run(str(val) if val else "")
        r1.bold = True
        r1.italic = True
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(10)

    # Alt Sayaç ve Abonelik Satırları (Görseldeki sırayla alt alta)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    alt_satirlar = [
        ("Doğalgaz Sayaç No:", data.get("dogalgaz_no", "")),
        ("Elektrik Sayaç No:", data.get("elektrik_no", "")),
        ("Dask Poliçe No:", data.get("dask_no", "")),
        ("Su Sayaç No:", data.get("su_no", "")),
        ("Apartman Şifresi:", data.get("apartman_sifresi", "")),
    ]
    for lbl, val in alt_satirlar:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(1)
        r_lbl = p.add_run(f"{lbl} ")
        r_lbl.bold = True
        r_lbl.italic = True
        r_lbl.font.name = "Times New Roman"
        r_lbl.font.size = Pt(10)
        
        r_val = p.add_run(str(val) if val else "")
        r_val.bold = True
        r_val.italic = True
        r_val.font.name = "Times New Roman"
        r_val.font.size = Pt(10)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # İmza Satırı (Sol: KİRACI, Sağ: KİRALAYAN - Kenarlıksız tablo ile hizalı)
    sig_table = doc.add_table(rows=1, cols=2)
    sig_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sig_table.rows[0].cells[0].width = Cm(9.0)
    sig_table.rows[0].cells[1].width = Cm(9.0)

    p_left = sig_table.rows[0].cells[0].paragraphs[0]
    p_left.alignment = WD_ALIGN_PARAGRAPH.LEFT
    rl = p_left.add_run(f"KİRACI: {data.get('kiraci_ad', '')}")
    rl.bold = True
    rl.font.name = "Times New Roman"
    rl.font.size = Pt(10)

    p_right = sig_table.rows[0].cells[1].paragraphs[0]
    p_right.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rr = p_right.add_run(f"KİRALAYAN: {data.get('kiraya_veren_ad', '')}")
    rr.bold = True
    rr.font.name = "Times New Roman"
    rr.font.size = Pt(10)

    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
