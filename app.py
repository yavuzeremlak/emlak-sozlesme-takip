import io
import streamlit as st
import pandas as pd
from datetime import datetime, date
import database as db
import doc_generator as dg
import ocr_reader as ocr

def parse_date_safe(date_str):
    if not date_str:
        return date.today()
    try:
        return datetime.strptime(date_str.strip(), "%d/%m/%Y").date()
    except ValueError:
        return date.today()




# Sayfa Ayarları
st.set_page_config(page_title="Emlak Sözleşme Takip Sistemi", page_icon="🏢", layout="wide")

# Sol Menü (Sidebar) Yazı Boyutlarını Büyütme
st.markdown("""
<style>
    [data-testid="stSidebar"] .stRadio label p {
        font-size: 18px !important;
        font-weight: 500 !important;
        padding-top: 4px;
        padding-bottom: 4px;
    }
    [data-testid="stSidebar"] p {
        font-size: 16px !important;
    }
</style>
""", unsafe_allow_html=True)

# Veritabanını Başlat
db.init_db()

# Oturum (Session) Kontrolü
if "user" not in st.session_state:
    st.session_state["user"] = None

# --- GİRİŞ EKRANI ---
def login_screen():
    st.markdown("<h2 style='text-align: center;'>🏢 Emlak Sözleşme Yönetim Paneli</h2>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1.5, 1])
    with col2:
        with st.form("login_form"):
            st.subheader("Sistem Girişi")
            username = st.text_input("Kullanıcı Adı")
            password = st.text_input("Şifre", type="password")
            submit = st.form_submit_button("Giriş Yap", use_container_width=True)
            
            if submit:
                user = db.verify_user(username, password)
                if user:
                    st.session_state["user"] = user
                    st.rerun()
                else:
                    st.error("Hatalı kullanıcı adı veya şifre!")

# --- ANA UYGULAMA EKRANI ---
def main_app():
    user = st.session_state["user"]
    
    # Sol Menü (Sidebar)
    with st.sidebar:
        st.title("🏢 Emlak Panel")
        st.info(f"👤 **{user['full_name']}**\n\nYetki: `{user['role'].upper()}`")
        
        menu_options = ["📊 Ana Sayfa & Uyarılar", "➕ Yeni Sözleşme Ekle", "📂 Tüm Sözleşmeler"]
        if user["role"] == "admin":
            menu_options.append("👥 Kullanıcı Yönetimi")
            
        choice = st.radio("Menü", menu_options)
        
        st.divider()
        if st.button("🚪 Çıkış Yap", use_container_width=True):
            st.session_state["user"] = None
            st.rerun()

    # 1. SAYFA: ANA SAYFA & UYARILAR
    if choice == "📊 Ana Sayfa & Uyarılar":
        st.header("📊 Genel Durum ve Sözleşme Uyarıları")
        contracts = db.get_all_contracts()
        
        col1, col2 = st.columns(2)
        col1.metric("Toplam Kayıtlı Sözleşme", len(contracts))
        
        today = date.today()
        expiring_soon = []
        
        for c in contracts:
            if c["bitis_tarihi"]:
                try:
                    b_str = c["bitis_tarihi"].strip()
                    if "/" in b_str:
                        end_date = datetime.strptime(b_str, "%d/%m/%Y").date()
                    else:
                        end_date = datetime.strptime(b_str, "%Y-%m-%d").date()
                        
                    days_left = (end_date - today).days
                    if days_left <= 30:
                        c["kalan_gun"] = days_left
                        expiring_soon.append(c)
                except ValueError:
                    pass
                    
        col2.metric("Yenileme Dönemi Yaklaşan (≤ 30 Gün)", len(expiring_soon))
        st.divider()
        
        if expiring_soon:
            st.error(f"⚠️ DİKKAT: Bitimine 30 gün veya daha az kalmış **{len(expiring_soon)}** adet sözleşme bulunuyor!")
            for item in expiring_soon:
                durum = f"{item['kalan_gun']} gün kaldı" if item['kalan_gun'] >= 0 else f"{abs(item['kalan_gun'])} gün GEÇTİ!"
                with st.expander(f"🚨 {item['kiraci_ad']} | {item['mahalle']} {item['cadde_sokak']} No:{item['numara']} ({durum})", expanded=True):
                    st.write(f"**Kiraya Veren:** {item['kiraya_veren_ad']} | **Aylık Kira:** {item['aylik_kira']}")
                    st.write(f"**Başlangıç:** {item['baslangic_tarihi']} — **Bitiş:** {item['bitis_tarihi']}")
        else:
            st.success("✅ Şu an bitimine 30 gün ve daha az kalmış acil bir sözleşme bulunmuyor.")
    # 2. SAYFA: YENİ SÖZLEŞME EKLE
    elif choice == "➕ Yeni Sözleşme Ekle":
        st.header("➕ Yeni Kira Sözleşmesi Kaydı")
        
        # Geçmiş Sözleşme OCR Okuma Alanı
        with st.expander("📷 Geçmiş Kağıt Sözleşmeden Otomatik Doldur (Fotoğraf / PDF Yükle)", expanded=False):
            uploaded_file = st.file_uploader("Sözleşme görselini seçin (JPG, PNG, PDF)", type=["jpg", "jpeg", "png", "pdf"])
            if uploaded_file is not None:
                if st.button("🔍 Belgeyi Oku ve Kutucukları Doldur"):
                    with st.spinner("Belge okunuyor, lütfen bekleyin..."):
                        raw_text, err = ocr.extract_text_from_image(uploaded_file.getvalue(), uploaded_file.name)
                        if err:
                            st.error(f"Okuma başarısız: {err}")
                        else:
                            parsed = ocr.parse_contract_text(raw_text)
                            st.session_state["ocr_data"] = parsed
                            st.session_state["ocr_raw"] = raw_text
                            st.success("✅ Belge okundu! Aşağıdaki alanlar otomatik dolduruldu, kontrol edip kaydedebilirsiniz.")
                            
            if "ocr_raw" in st.session_state:
                with st.expander("Okunan Ham Metni Gör (Kontrol Amaçlı)"):
                    st.text(st.session_state["ocr_raw"])

        ocr_d = st.session_state.get("ocr_data", {})
        
        with st.form("contract_form", clear_on_submit=True):


            st.subheader("1. Mülk Bilgileri")
            c1, c2, c3 = st.columns(3)
            il_ilce = c1.text_input("Dairesi (İl / İlçe)", value=ocr_d.get("il_ilce", ""))
            mahalle = c2.text_input("Mahallesi", value=ocr_d.get("mahalle", ""))
            cinsi = c3.text_input("Kiralananın Cinsi", value=ocr_d.get("cinsi", "KONUT"))
            
            c4, c5 = st.columns([2, 1])
            cadde_sokak = c4.text_input("Cadde/Sokağı", value=ocr_d.get("cadde_sokak", ""))
            numara = c5.text_input("Numarası", value=ocr_d.get("numara", ""))
            
            st.subheader("2. Taraf Bilgileri")
            col_kv, col_kr = st.columns(2)
            with col_kv:
                st.markdown("**Kiralayan Bilgileri**")
                kiraya_veren_ad = st.text_input("Kiralayanın Adı Soyadı", value=ocr_d.get("kiraya_veren_ad", ""))
                kiraya_veren_tc = st.text_input("Kiralayanın T.C. Kimlik No", value=ocr_d.get("kiraya_veren_tc", ""))
                kiraya_veren_adres = st.text_area("Kiralayanın Adresi", value=ocr_d.get("kiraya_veren_adres", ""), height=68)
            with col_kr:
                st.markdown("**Kiracı Bilgileri**")
                kiraci_ad = st.text_input("Kiracının Adı Soyadı", value=ocr_d.get("kiraci_ad", ""))
                kiraci_tc = st.text_input("Kiracının T.C. Kimlik No", value=ocr_d.get("kiraci_tc", ""))
                kiraci_adres = st.text_area("Kiracının Adresi", value=ocr_d.get("kiraci_adres", ""), height=68)
            kiraci_is_adres = ""
                
            st.subheader("3. Süre ve Ödeme Bilgileri")
            s1, s2, s3 = st.columns(3)
            baslangic_tarihi = s1.date_input("Kiranın Başlangıç Tarihi", value=parse_date_safe(ocr_d.get("baslangic_tarihi")), format="DD/MM/YYYY")
            bitis_tarihi = s2.date_input("Kiranın Bitiş Tarihi", value=parse_date_safe(ocr_d.get("bitis_tarihi")), format="DD/MM/YYYY")
            akdin_suresi = s3.text_input("Kira Süresi", value=ocr_d.get("akdin_suresi", "1 YIL"))
            
            p1, p2, p3 = st.columns(3)
            yillik_kira = p1.text_input("Yıllık Kira Bedeli", value=ocr_d.get("yillik_kira", ""))
            aylik_kira = p2.text_input("Aylık Kira Bedeli", value=ocr_d.get("aylik_kira", ""))
            odeme_sekli = p3.text_input("Kira Bedelinin Ödeme Şekli", value=ocr_d.get("odeme_sekli", ""))
            
            st.subheader("4. Durum, Demirbaş ve Sayaç Bilgileri")
            d1, d2 = st.columns(2)
            kullanim_amaci = d1.text_input("Kiralananın Kullanım Şekli", value=ocr_d.get("kullanim_amaci", "KONUT"))
            simdiki_durumu = d2.text_input("Kiralananın Durumu", value=ocr_d.get("simdiki_durumu", "EŞYASIZ"))
            demirbaslar = st.text_area(
                "Kiralananla Birlikte Teslim Edilen Demirbaşlar",
                value=ocr_d.get("demirbaslar", "KONUT RESİMDE GÖRÜLDÜĞÜ GİBİ TESLİM EDİLMİŞ OLUP HERHANGİ BİR PROBLEMİ YOKTUR, KİRACI DAİREYİ AYNI ŞEKİLDE TESLİM EDECEĞİNİ TAAHHÜT ETMİŞTİR."),
                height=75
            )
            
            a1, a2, a3, a4, a5 = st.columns(5)
            dogalgaz_no = a1.text_input("Doğalgaz Sayaç No", value=ocr_d.get("dogalgaz_no", ""))
            elektrik_no = a2.text_input("Elektrik Sayaç No", value=ocr_d.get("elektrik_no", ""))
            dask_no = a3.text_input("Dask Poliçe No", value=ocr_d.get("dask_no", ""))
            su_no = a4.text_input("Su Sayaç No", value=ocr_d.get("su_no", ""))
            apartman_sifresi = a5.text_input("Apartman Şifresi", value=ocr_d.get("apartman_sifresi", ""))
            kefil_bilgisi = ""

            
            submitted = st.form_submit_button("💾 Sözleşmeyi Kaydet", type="primary", use_container_width=True)
            
            if submitted:
                if not kiraci_ad or not kiraya_veren_ad:
                    st.warning("Lütfen en azından Kiraya Veren ve Kiracı Adı Soyadı alanlarını doldurun.")
                else:
                    contract_data = {
                        "il_ilce": il_ilce,
                        "mahalle": mahalle,
                        "cadde_sokak": cadde_sokak,
                        "numara": numara,
                        "cinsi": cinsi,
                        "kiraya_veren_ad": kiraya_veren_ad,
                        "kiraya_veren_tc": kiraya_veren_tc,
                        "kiraya_veren_adres": kiraya_veren_adres,
                        "kiraci_ad": kiraci_ad,
                        "kiraci_tc": kiraci_tc,
                        "kiraci_adres": kiraci_adres,
                        "kiraci_is_adres": kiraci_is_adres,
                        "baslangic_tarihi": baslangic_tarihi.strftime("%d/%m/%Y"),
                        "bitis_tarihi": bitis_tarihi.strftime("%d/%m/%Y"),
                        "akdin_suresi": akdin_suresi,
                        "aylik_kira": aylik_kira,
                        "yillik_kira": yillik_kira,
                        "odeme_sekli": odeme_sekli,
                        "kullanim_amaci": kullanim_amaci,
                        "simdiki_durumu": simdiki_durumu,
                        "demirbaslar": demirbaslar,
                        "dogalgaz_no": dogalgaz_no,
                        "elektrik_no": elektrik_no,
                        "su_no": su_no,
                        "dask_no": dask_no,
                        "apartman_sifresi": apartman_sifresi,
                        "kefil_bilgisi": kefil_bilgisi,
                        "ekleyen_kullanici": user["full_name"]
                    }
                    db.add_contract(contract_data)
                    st.success(f"✅ {kiraci_ad} adına sözleşme başarıyla kaydedildi!")
                    st.session_state["last_saved_contract"] = contract_data

                    if "ocr_data" in st.session_state:
                        del st.session_state["ocr_data"]
                    if "ocr_raw" in st.session_state:
                        del st.session_state["ocr_raw"]



        if "last_saved_contract" in st.session_state:
            lsc = st.session_state["last_saved_contract"]
            docx_file = dg.create_contract_docx(lsc)
            st.download_button(
                label=f"📄 {lsc['kiraci_ad']} - Sözleşmeyi Word (.docx) Olarak İndir",
                data=docx_file,
                file_name=f"Kira_Sozlesmesi_{lsc['kiraci_ad'].replace(' ', '_')}.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                type="primary"
            )

    # 3. SAYFA: TÜM SÖZLEŞMELER

    elif choice == "📂 Tüm Sözleşmeler":
        st.header("📂 Kayıtlı Sözleşmeler Arşivi")
        contracts = db.get_all_contracts()
        
        if not contracts:
            st.info("Henüz sistemde kayıtlı bir sözleşme bulunmuyor.")
        else:
            search_query = st.text_input("🔍 Ara (Kiracı Adı, Mülk Sahibi, Mahalle veya T.C. No)")
            
            df = pd.DataFrame(contracts)
            if search_query:
                mask = df.apply(lambda row: search_query.lower() in str(row.values).lower(), axis=1)
                df = df[mask]
                
            display_cols = ["id", "kiraci_ad", "kiraya_veren_ad", "mahalle", "cadde_sokak", "numara", "baslangic_tarihi", "bitis_tarihi", "aylik_kira", "ekleyen_kullanici"]
            st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

            # Tüm Arşivi Excel (.xlsx) Olarak İndirme
            excel_df = pd.DataFrame(contracts).drop(columns=["kiraci_is_adres", "kefil_bilgisi"], errors="ignore")
            excel_df.rename(columns={
                "id": "Kayıt No",
                "il_ilce": "Dairesi (İl/İlçe)",
                "mahalle": "Mahallesi",
                "cadde_sokak": "Cadde/Sokağı",
                "numara": "Numarası",
                "cinsi": "Cinsi",
                "kiraya_veren_ad": "Kiralayan Adı Soyadı",
                "kiraya_veren_tc": "Kiralayan T.C.",
                "kiraya_veren_adres": "Kiralayan Adresi",
                "kiraci_ad": "Kiracı Adı Soyadı",
                "kiraci_tc": "Kiracı T.C.",
                "kiraci_adres": "Kiracı Adresi",
                "baslangic_tarihi": "Başlangıç Tarihi",
                "bitis_tarihi": "Bitiş Tarihi",
                "akdin_suresi": "Kira Süresi",
                "yillik_kira": "Yıllık Kira Bedeli",
                "aylik_kira": "Aylık Kira Bedeli",
                "odeme_sekli": "Ödeme Şekli / IBAN",
                "kullanim_amaci": "Kullanım Şekli",
                "simdiki_durumu": "Durumu",
                "demirbaslar": "Demirbaşlar",
                "dogalgaz_no": "Doğalgaz Sayaç No",
                "elektrik_no": "Elektrik Sayaç No",
                "dask_no": "DASK Poliçe No",
                "su_no": "Su Sayaç No",
                "apartman_sifresi": "Apartman Şifresi",
                "ekleyen_kullanici": "Sisteme Ekleyen",
                "kayit_tarihi": "Kayıt Tarihi"
            }, inplace=True)

            excel_buffer = io.BytesIO()
            with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                excel_df.to_excel(writer, index=False, sheet_name="Kira Sözleşmeleri")
            excel_buffer.seek(0)

            st.download_button(
                label="📥 Tüm Arşivi Excel (.xlsx) Olarak İndir",
                data=excel_buffer,
                file_name=f"Emlak_Sozlesme_Arsivi_{date.today().strftime('%d_%m_%Y')}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                type="primary"
            )


            st.divider()
            st.subheader("🖨️ Sözleşme Yazdır / İndir")
            print_id = st.number_input("Word Çıktısı Alınacak Sözleşme ID", min_value=1, step=1, key="print_id_input")
            selected_row = next((c for c in contracts if c["id"] == print_id), None)
            if selected_row:
                docx_archive = dg.create_contract_docx(selected_row)
                st.download_button(
                    label=f"📄 ID:{print_id} ({selected_row['kiraci_ad']}) Sözleşmesini İndir (.docx)",
                    data=docx_archive,
                    file_name=f"Sozlesme_{print_id}_{selected_row['kiraci_ad'].replace(' ', '_')}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                )

            
            if user["role"] == "admin":
                st.divider()
                st.subheader("🗑️ Sözleşme Silme (Yönetici Yetkisi)")
                del_id = st.number_input("Silinecek Sözleşme ID Numarası", min_value=1, step=1)
                if st.button("Seçili Sözleşmeyi Sil", type="secondary"):
                    db.delete_contract(del_id)
                    st.warning(f"ID: {del_id} numaralı sözleşme silindi.")
                    st.rerun()

    # 4. SAYFA: KULLANICI YÖNETİMİ (SADECE ADMIN)
    elif choice == "👥 Kullanıcı Yönetimi" and user["role"] == "admin":
        st.header("👥 Sistem Kullanıcıları Yönetimi")
        
        st.info(
            "**Yetki Rolleri Bilgilendirmesi:**\n"
            "* **Personel:** Yeni sözleşme ekleyebilir, eski kağıt sözleşmeleri fotoğraf/PDF ile okutabilir, kayıtlı tüm sözleşmeleri arayabilir, Word veya Excel çıktısı alabilir. *(Kayıt silme ve kullanıcı ekleme yetkisi yoktur.)*\n"
            "* **Admin (Yönetici):** Personelin yapabildiği her şeye ek olarak; sistemden hatalı sözleşmeleri silebilir ve işletmeye yeni kullanıcı (personel/yönetici) ekleyip çıkarabilir."
        )
        
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Yeni Personel / Yönetici Ekle")
            with st.form("add_user_form", clear_on_submit=True):
                new_fullname = st.text_input("Adı Soyadı")
                new_username = st.text_input("Kullanıcı Adı (Giriş için)")
                new_password = st.text_input("Şifre", type="password")
                new_role = st.selectbox("Yetki Rolü", ["personel", "admin"])
                
                if st.form_submit_button("Kullanıcı Ekle", use_container_width=True):
                    if new_fullname and new_username and new_password:
                        ok, msg = db.add_user(new_username, new_password, new_fullname, new_role)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.warning("Tüm alanları doldurun.")
                        
        with col2:
            st.subheader("Mevcut Kullanıcılar")
            users = db.get_all_users()
            for u in users:
                c_info, c_del = st.columns([3, 1])
                c_info.write(f"**{u['full_name']}** (`{u['username']}`) — Rol: *{u['role']}*")
                if u["username"] != "admin":
                    if c_del.button("Sil", key=f"del_u_{u['id']}"):
                        db.delete_user(u["id"])
                        st.rerun()

if st.session_state["user"] is None:
    login_screen()
else:
    main_app()
