
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re
import json
import os
import subprocess


import argparse
import urllib.request
import urllib.parse
import datetime

# --- LOG SİSTEMİ ---
original_print = print
def log(*args, **kwargs):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    msg = " ".join(map(str, args))
    full_msg = f"[{timestamp}] {msg}"
    original_print(full_msg, **kwargs)
    try:
        with open("log.txt", "a", encoding="utf-8") as f:
            f.write(full_msg + "\n")
    except:
        pass

#Overriding print function so that it logs to file too
print = log
# -------------------

def check_application_unavailable(driver):
    """
    'Application Temporarily Unavailable' hatasını kontrol eder.
    Varsa 300sn bekler ve True döner.
    """
    try:
        if "Application Temporarily Unavailable" in driver.page_source:
             print("🛑 SİTE ÇÖKTÜ: 'Application Temporarily Unavailable' hatası tespit edildi.")
             print("5 dakika (300sn) bekleniyor...")
             time.sleep(300)
             print("Bekleme bitti, tekrar deneniyor...")
             return True
        return False
    except:
        return False

def load_config():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Config dosyası okunamadı: {e}")
        return None

CONFIG = load_config()

def send_telegram_message(message):
    """
    Telegram botu üzerinden mesaj gönderir.
    """
    bot_token = CONFIG.get("telegram_bot_token", "").strip()
    chat_id = CONFIG.get("telegram_chat_id", "").strip()
    
    if not bot_token or not chat_id:
        print("Telegram ayarları eksik, mesaj gönderilemedi.")
        return

    try:
        base_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        data = urllib.parse.urlencode({
            "chat_id": chat_id,
            "text": message
        }).encode("utf-8")
        
        req = urllib.request.Request(base_url, data=data, method='POST')
        with urllib.request.urlopen(req) as response:
            print("Telegram bildirimi gönderildi.")
    except Exception as e:
        print(f"Telegram mesajı gönderilirken hata: {e}")
        try:
             # Hata detayını yazdırmayı dene (HTTPError ise)
             print(e.read().decode())
        except:
             pass

def get_chrome_major_version(chrome_path):
    """
    Kurulu Chrome'un ana sürüm numarasını döner (örn: 144). Bulunamazsa None döner.
    """
    if not chrome_path:
        return None
    try:
        if os.name == "nt":
            # Windows'ta 'chrome.exe --version' çıktı vermez, sürüm dosya bilgisinden okunur
            escaped_path = chrome_path.replace("'", "''")
            cmd = ["powershell", "-NoProfile", "-Command",
                   f"(Get-Item -LiteralPath '{escaped_path}').VersionInfo.ProductVersion"]
        else:
            cmd = [chrome_path, "--version"]
        output = subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout
        match = re.search(r"(\d+)\.\d+\.\d+", output)
        return int(match.group(1)) if match else None
    except Exception as e:
        print(f"Chrome sürümü okunamadı: {e}")
        return None

def main():
    if not CONFIG:
        print("HATA: Config yüklenemediği için çıkılıyor.")
        return

    # Argümanları al
    parser = argparse.ArgumentParser()
    parser.add_argument("--headless", action="store_true", help="Tarayıcıyı arkaplanda (gizli) çalıştırır.")
    args = parser.parse_args()

    options = uc.ChromeOptions()
    
    print("Chrome Driver başlatılıyor...")
    # ChromeDriver, kurulu Chrome ile aynı ana sürümde olmalı
    chrome_path = uc.find_chrome_executable()
    chrome_version = get_chrome_major_version(chrome_path)
    print(f"Chrome sürümü: {chrome_version or 'bulunamadı, en güncel ChromeDriver denenecek'}")
    driver = uc.Chrome(options=options, headless=args.headless, use_subprocess=False,
                       browser_executable_path=chrome_path, version_main=chrome_version)

    send_telegram_message("🤖 BLS İspanya Vize Botu çalışmaya başladı! Slot takibi aktif. 🇪🇸")

    while True: 
        try:
            # 1. Giriş sayfasına gidiliyor
            url = "https://turkey.blsspainglobal.com/Global/account/login"
            print(f"Siteye gidiliyor: {url}")
            driver.get(url)
            
            # --- Hata Kontrolü ---
            if check_application_unavailable(driver):
                continue
            # ---------------------

            wait = WebDriverWait(driver, 15)

            # 2. E-posta adresi giriliyor
            email_text = CONFIG.get("email", "")
            print(f"E-posta giriliyor: {email_text}")

            email_input = None
            try:
                wait.until(EC.presence_of_element_located((By.TAG_NAME, "input")))
                inputs = driver.find_elements(By.TAG_NAME, "input")
                for inp in inputs:
                    if inp.get_attribute("type") in ["text", "email"] and inp.is_displayed():
                         email_input = inp
                         print("E-posta alanı bulundu.")
                         break
                
                if not email_input:
                    print("Görünür bir e-posta alanı bulunamadı.")
                    time.sleep(5)
                    continue

                email_input.click()
                email_input.clear()
                email_input.send_keys(email_text)
                print("E-posta yazıldı.")

            except Exception as e:
                print(f"E-posta alanı bulunurken hata: {e}")
                continue

            # 3. Doğrulama (Verify) butonuna tıklanıyor
            print("Verify butonuna basılacak...")
            time.sleep(1) 
            
            submit_btn = None
            try:
                submit_btn = driver.find_element(By.ID, "btnVerify")
                print("ID ile Verify butonu bulundu.")
            except:
                print("ID ile bulunamadı, yazı ile aranıyor...")
            
            if not submit_btn:
                 buttons = driver.find_elements(By.TAG_NAME, "button")
                 for btn in buttons:
                     if btn.is_displayed():
                         txt = btn.text.lower()
                         if 'verify' in txt:
                             submit_btn = btn
                             break
            
            if submit_btn:
                driver.execute_script("arguments[0].scrollIntoView(true);", submit_btn)
                time.sleep(0.5)
                try:
                    submit_btn.click()
                except:
                    driver.execute_script("arguments[0].click();", submit_btn)
                print("Verify butonuna tıklandı.")
            else:
                print("Buton yok, Enter tuşuna basıyorum.")
                email_input.send_keys(u'\ue007')

            # 4. Şifre alanı bekleniyor ve dolduruluyor
            password_text = CONFIG.get("password", "")
            print(f"Şifre alanı bekleniyor...")

            wait_password = WebDriverWait(driver, 20) 
            password_input = None
            try:
                print("Şifre alanı taranıyor...")
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, "//input[@type='password']"))
                )
                
                inputs = driver.find_elements(By.XPATH, "//input[@type='password']")
                for i, inp in enumerate(inputs):
                    try:
                        if inp.is_displayed():
                            print(f"Görünür şifre alanı bulundu (Sıra {i})")
                            password_input = inp
                            break
                    except:
                        continue
                
                if not password_input:
                    print("Yedek yöntem: isminde 'password' geçen alan aranıyor...")
                    all_inputs = driver.find_elements(By.TAG_NAME, "input")
                    for inp in all_inputs:
                        if inp.is_displayed():
                            attr_val = (inp.get_attribute("name") or "") + (inp.get_attribute("id") or "")
                            if "pass" in attr_val.lower():
                                password_input = inp
                                break

                if password_input:
                    print("Şifre kutusu hedeflendi.")
                    
            except Exception as e:
                 print(f"Şifre alanı aranırken hata: {e}")
                 
            if not password_input:
                print("Kritik: Şifre alanı yok! Başa dönüyorum.")
                driver.save_screenshot("debug_password_fail.png")
                continue 

            password_input.click()
            password_input.clear()
            password_input.send_keys(password_text)
            print("Şifre girildi.")

            # 5. Giriş Captcha'sı çözülüyor
            print("Login Captcha işlemi başlıyor...")
            handle_captcha_process(driver)

            # 6. Kontrol Döngüsü: Randevu sayfasına gidip kontrol ediyoruz
            print("Kontrol döngüsü başladı.")
            time.sleep(1) 
            counter = 0
            while True:
                # 0. Oturum süresi doldu mu kontrolü (Gitmeden önce)
                if check_session_expired(driver):
                    print("Oturum süresi dolmuş (Gitmeden önce). Başa dönüyorum...")
                    break 

                # 1. Randevu sayfasına zorla gidiliyor
                target_url = "https://turkey.blsspainglobal.com/Global/appointment/newappointment"
                driver.get(target_url)
                print("Randevu sayfasına gidildi.")
                
                # --- Hata Kontrolü ---
                if check_application_unavailable(driver):
                    print("Randevu sayfasında çökme. Login ekranına (dış döngüye) dönülüyor...")
                    break # İç döngüyü kır, dış döngüye (re-login) git
                # ---------------------
                
                # 0. Oturum süresi doldu mu kontrolü (Gittikten sonra)
                time.sleep(1)
                if check_session_expired(driver):
                    print("Oturum süresi dolmuş (Gittikten sonra). Başa dönüyorum...")
                    break 

                # 2. İkinci Captcha kontrolü
                handle_captcha_process(driver, is_login=False)
                
                # 3. Randevu formu dolduruluyor
                print("Form dolduruluyor...")
                time.sleep(1)
                form_success = fill_appointment_details(driver)
                
                if not form_success:
                    print("Form doldurulamadığı için çıkış yapılıyor (Muhtemel oturum hatası). Giriş ekranına dönülüyor...")
                    time.sleep(2)
                    break

                # 4. Üçüncü Captcha kontrolü (Form sonrası)
                time.sleep(1) 
                handle_captcha_process(driver, is_login=False)
                
                # Ekstra oturum kontrolü
                if check_session_expired(driver):
                     print("Oturum süresi dolmuş (Son kontrolden önce). Başa dönüyorum...")
                     break

                temp = check_slot_availability(driver)
                if temp:
                    msg = "🇪🇸 MÜJDE! İspanya Vize Randevusu Bulundu! Hemen kontrol et!"
                    print(f"\n\n {msg}")
                    for i in range(15):
                        send_telegram_message(msg)
                        time.sleep(1)
                    # Başarılı olunca
                    print("İşlem tamamlandı. Tarayıcı açık kalacak.")
                    input("Programı kapatmak için ENTER tuşuna basınız...")
                    return 
                else: 
                    print("Slot yok. 45 saniye bekleyip tekrar deneyeceğim...")
                    time.sleep(45)
                counter+=1
                print(f"{counter}. kez kontrol edildi.")

        except Exception as e:
            print(f"Ana döngüde hata oluştu: {e}")
            driver.save_screenshot("error_page.png")
            print("5 saniye içinde döngüyü yeniden başlatıyorum...")
            time.sleep(5)
            # Dış döngü devam eder

def check_session_expired(driver):
    """
    'The user session is expired' uyarısını kontrol eder.
    """
    try:
        xpath = "//*[contains(text(), 'The user session is expired')]"
        elements = driver.find_elements(By.XPATH, xpath)
        for el in elements:
            if el.is_displayed():
                print("\n!!! DİKKAT: Oturum süresi doldu uyarısı görüldü !!!")
                return True
        return False
    except:
        return False

# --- YENİ EKLENEN FONKSİYON ---
def perform_auto_booking(driver):
    """
    Slot sayfasındayken otomatik tarih ve slot seçip butona basar.
    """
    print(">>> OTO-REZERVASYON MODU BAŞLATILIYOR <<<")
    
    import json
    import re
    
    # 1. Sayfa kaynağındaki availDates değişkenini bul
    try:
        page_source = driver.page_source
        match = re.search(r'var availDates = ({.*?});', page_source)
        if not match:
            print("HATA: availDates değişkeni bulunamadı!")
            return False
            
        json_str = match.group(1)
        avail_dates = json.loads(json_str)
        
        # 2. Uygun tarihleri bul (AppointmentDateType == 0)
        # Type 0: Available, 1: Full, 2: Holiday, 3: Weekend
        valid_dates = [d for d in avail_dates.get('ad', []) if d['AppointmentDateType'] == 0]
        
        if not valid_dates:
            print("HATA: JSON içinde hiç uygun tarih (Type 0) bulunamadı!")
            # Y ine de belki görsel olarak vardır, manuel devam edilebilir ama log düşelim
            return False
            
        first_date = valid_dates[0]
        date_value = first_date['DateValue'] # Örn: "2026/1/10" (Kendo formatı)
        print(f"Hedef Tarih Bulundu: {date_value}")
        
        # 3. Tarihi Seç
        # Kendo DatePicker'ı aç
        # Not: Sayfada birden fazla datepicker olabilir, görünür olanı bulmalıyız.
        # ID'ler random (zwtykqqq, wmkfsvnes vb.) ama hepsi .k-datepicker class'ına sahip
        
        wait = WebDriverWait(driver, 10)
        
        # Görünür datepicker inputunu bul
        datepicker_inputs = driver.find_elements(By.CSS_SELECTOR, "input[data-role='datepicker']")
        target_input_id = None
        
        for inp in datepicker_inputs:
             if inp.is_displayed():
                 target_input_id = inp.get_attribute("id")
                 break
                 
        if not target_input_id:
            print("Görünür DatePicker bulunamadı, .k-widget wrapper kontrol ediliyor...")
            widgets = driver.find_elements(By.CSS_SELECTOR, ".k-widget.k-datepicker")
            for w in widgets:
                if w.is_displayed():
                   inp = w.find_element(By.CSS_SELECTOR, "input")
                   target_input_id = inp.get_attribute("id")
                   break

        if target_input_id:
            print(f"DatePicker ID: {target_input_id}")
            # Takvimi aç (ikonuna tıkla)
            # Inputun hemen yanındaki .k-select butonuna tıkla
            driver.execute_script(f"$('#{target_input_id}').data('kendoDatePicker').open();")
            time.sleep(1)
            
            # Tarih hücresini bul ve tıkla
            # Kendo takvimi body'nin sonuna eklenir, id'si {input_id}_dateview olur
            date_view_id = f"{target_input_id}_dateview"
            
            # Hücre seçici: a[data-value='2026/1/10']
            cell_xpath = f"//div[@id='{date_view_id}']//a[@data-value='{date_value}']"
            
            try:
                cell = wait.until(EC.element_to_be_clickable((By.XPATH, cell_xpath)))
                cell.click()
                print("Tarih hücresine tıklandı.")
            except Exception as e:
                print(f"Tarih tıklanamadı (JS ile denenecek): {e}")
                driver.execute_script(f"""
                   var dp = $('#{target_input_id}').data('kendoDatePicker');
                   dp.value('{first_date['DateText']}'); // 2026-02-10
                   dp.trigger('change');
                """)
        else:
            print("HATA: Hiçbir DatePicker bulunamadı!")
            return False

        # 4. Slot Seçimi
        print("Slotların yüklenmesi bekleniyor...")
        # Loader'ın kaybolmasını bekle
        try:
             wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "preloader")))
             wait.until(EC.invisibility_of_element_located((By.CLASS_NAME, "global-overlay")))
        except:
             pass
             
        time.sleep(0.5) # Garanti olsun
        
        # Görünür slot dropdown'ını bul
        # Label: "Appointment Slot", input id random
        # En mantıklısı visible k-dropdown bulmak
        
        dropdowns = driver.find_elements(By.CSS_SELECTOR, ".k-widget.k-dropdown")
        target_slot_dropdown = None
        
        for dd in dropdowns:
            if dd.is_displayed():
                # İçindeki inputun adını kontrol et (zfbnz vs)
                # Kendo yapısı: span.k-dropdown > ... > input[data-role=dropdownlist]
                try:
                    inp = dd.find_element(By.CSS_SELECTOR, "input[data-role='dropdownlist']")
                    # Datepicker olmayanları ayırt et (gerçi datepicker classı ayrı)
                    # Ve labelında Slot yazan parenti kontrol edebiliriz ama basitçe visible dropdown diyelim
                    target_slot_dropdown = dd
                    break
                except:
                    continue
        
        if target_slot_dropdown:
            print("Slot Dropdown bulundu.")
            target_slot_dropdown.click() # Listeyi aç
            time.sleep(1)
            
            # Yeşil slotu bul (bg-success)
            # Liste body'e eklenir, ul'lerde arayacağız
            success_slot_xpath = "//ul[@class='k-list k-reset']//li//div[contains(@class, 'bg-success')]"
            try:
                slot_item = wait.until(EC.element_to_be_clickable((By.XPATH, success_slot_xpath)))
                print(f"Müsait Slot Bulundu: {slot_item.text}")
                slot_item.click()
            except Exception as e:
                print("MÜSAİT (YEŞİL) SLOT BULUNAMADI! Kırmızı olabilir veya liste açılmadı.")
                return False
        else:
            print("HATA: Slot dropdown bulunamadı!")
            return False
            
        # 5. Submit Butonuna Bas
        time.sleep(1)
        submit_btn = driver.find_element(By.ID, "btnSubmit")
        print("Randevu Onay (Submit) butonuna basılıyor...")
        # submit_btn.click() # RİSKLİ! Test için şimdilik logluyoruz
        # Kullanıcı onayıyla açalım:
        submit_btn.click() 
        print("BUTONA BASILDI! Hayırlı olsun.")
        
        return True

    except Exception as e:
        print(f"Oto-Rezervasyon Hatası: {e}")
        import traceback
        traceback.print_exc()
        return False
        
def check_slot_availability(driver):
    """
    'No slots available' yazısını kontrol eder.
    """
    # 1. Başarılı senaryo kontrolü (Slot Seçim Ekranı)
    try:
        if "Book New Appointment - Slot Selection" in driver.page_source:
             print("!!! RANDEVU SEÇİMİ SAYFASI YAKALANDI !!!")
             # Oto-Rezervasyon Fonksiyonunu Çağır
             booking_result = perform_auto_booking(driver)
             
             if booking_result:
                 return True # Ana döngüde müjde mesajını tetiklesin
             else:
                 print("Oto-booking denendi ama başarısız oldu. Yine de bildirilecek.")
                 return True
    except:
        pass

    # 2. Hata mesajı kontrolü (Slot Yok)
    error_text_fragment = "Currently, no slots are available"
    print(f"Hata mesajı aranıyor: '{error_text_fragment}'...")
    
    time.sleep(0.5)
    try:
        html_content = driver.page_source
        # CSS ve resimlerin düzgün görünmesi için base tag ekliyoruz
        if "<head>" in html_content:
            html_content = html_content.replace("<head>", '<head><base href="https://turkey.blsspainglobal.com/">')
        
        with open("last_slot_check.html", "w", encoding="utf-8") as f:
            f.write(html_content)
    except:
        pass
    
    try:
        xpath = f"//*[contains(text(), '{error_text_fragment}')]"
        elements = driver.find_elements(By.XPATH, xpath)
        
        if not elements:
            # EĞER FORM BAŞARIYLA GÖNDERİLMİŞSE VE HATA YOKSA SLOT VARDIR.
            # ANCAK BURAYA GELMEDEN ÖNCE sayfa yapısını da kontrol edebiliriz.
            # DEĞİŞİKLİK: Kullanıcı isteği üzerine, ne slot sayfası ne de hata mesajı yoksa
            # Boş yere uyarmamak için False dönüyoruz.
            print("SONUÇ: Hata mesajı bulunamadı ama Slot Seçim Sayfası da değil. (Yine de devam ediliyor)")
            return False

        for el in elements:
            is_visible = el.is_displayed()
            
            status = "GÖRÜNÜR" if is_visible else "GİZLİ"
            print(f"SONUÇ: Hata mesajı BULUNDU. Durum: {status}")
            
            if is_visible:
                print("   -> Sonuç: SLOT YOK (Maalesef).")
                return False
    except Exception as e:
        print(f"Sonuç kontrolü sırasında hata: {e}")
        return False 

def fill_appointment_details(driver):
    """
    Kendo UI formunu doldurur.
    Başarılı olursa True, hata olursa False döner.
    """
    # Config dosyasından form detaylarını alıyoruz
    fields = []
    if CONFIG and "form_details" in CONFIG:
        for item in CONFIG["form_details"]:
            fields.append((item["label"], item["value"]))
    else:
        # Fallback (Config yoksa)
        fields = [
            ("Jurisdiction", "Istanbul"),
            ("Location", "Istanbul"),
            ("Visa Type", "Schengen Visa/ Short Term Visa"),
            ("Visa Sub Type", "Conference and Congress Visa"),
            ("Category", "Normal")
        ]
    
    try:
        wait = WebDriverWait(driver, 1)
        
        failed_fields = False
        
        for label_text, option_text in fields:
            print(f"Seçiliyor: {label_text} -> {option_text}")
            
            target_dropdown = None
            try:
                # 1. Etiketin görünür kapsayıcısını bul
                xpath_label = f"//label[contains(text(), '{label_text}')]"
                all_labels = driver.find_elements(By.XPATH, xpath_label)
                
                for lbl in all_labels:
                    if lbl.is_displayed():
                        try:
                            dd = lbl.find_element(By.XPATH, "./following-sibling::span[contains(@class, 'k-dropdown')]")
                            if dd.is_displayed():
                                target_dropdown = dd
                                break
                        except:
                            pass
                
                if not target_dropdown:
                    print(f"Uyarı: {label_text} için görünür dropdown bulunamadı.")
                    failed_fields = True
                    continue
                    
                # 2. Dropdown'ı aç
                driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", target_dropdown)
                time.sleep(0.3)
                try:
                    target_dropdown.click()
                except:
                    driver.execute_script("arguments[0].click();", target_dropdown)
                
                # 3. Seçeneği bul ve tıkla
                option_xpath = f"//ul[@aria-hidden='false']//li[contains(text(), '{option_text}')]"
                option_el = wait.until(EC.element_to_be_clickable((By.XPATH, option_xpath)))
                try:
                    option_el.click()
                except:
                    driver.execute_script("arguments[0].click();", option_el)
                print(f"Seçildi: {option_text}")
                
                time.sleep(0.5) # Bekleme süresini biraz artırdık cascade için
            except Exception as e:
                print(f"Seçerken hata oldu {option_text}: {e}")
                failed_fields = True

        if failed_fields:
            print("Bazı alanlar seçilemediği için işlem iptal ediliyor.")
            return False

        # 4. 'Appointment For' -> 'Individual' seçimi
        print("Appointment For -> Individual ayarlanıyor")
        try:
            ind_labels = driver.find_elements(By.XPATH, "//label[contains(text(), 'Individual')]")
            found_individual = False
            for lbl in ind_labels:
                if lbl.is_displayed():
                    radio = lbl.find_element(By.XPATH, "./preceding-sibling::input[@type='radio']")
                    driver.execute_script("arguments[0].click();", radio)
                    print("Individual işaretlendi.")
                    found_individual = True
                    break
            if not found_individual:
                 print("Individual seçeneği bulunamadı.")
                 return False
        except Exception as e:
             print(f"Kişi sayısı seçilirken hata: {e}")
             return False

        # 5. Formu Gönder
        print("Form gönderiliyor...")
        try:
             submit_btn = driver.find_element(By.ID, "btnSubmit")
             driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
             time.sleep(0.5)
             driver.execute_script("arguments[0].click();", submit_btn)
             print("Form Submit edildi.")
             return True
        except Exception as e:
             print(f"Form gönderirken hata: {e}")
             return False

    except Exception as e:
        print(f"Form doldurma hatası: {e}")
        return False

def handle_captcha_process(driver, is_login=True):
    """
    Captcha işlemini yönetir.
    Başarısız olursa 3 kereye kadar tekrar dener.
    """
    max_retries = 3
    
    for attempt in range(max_retries):
        print(f"Captcha işlemi başlatılıyor... (Deneme {attempt+1}/{max_retries})")
        
        try:
            # 1. Talimat bulma
            print("Captcha talimatı aranıyor...")
            time.sleep(1) # Sayfa yüklenmesi için kısa bekleme

            instruction_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Please select all boxes with number')]")
            instruction_element = None
            for el in instruction_elements:
                if el.is_displayed():
                    instruction_element = el
                    break
            
            if not instruction_element:
                print("Görünür captcha talimatı yok. Pas geçiliyor.")
                return False # Captcha yoksa başarılı kabul edip çıkıyoruz (veya yok sayıyoruz)

            text = instruction_element.text
            print(f"Talimat bulundu: {text}")
            
            match = re.search(r"number\s+(\d+)", text)
            if match:
                 print(f"İstenen Sayı: {match.group(1)}")
            else:
                print("Sayı okunamadı.")
                if attempt < max_retries - 1:
                     # Sayı okunamadıysa reload deneyelim
                     reload_captcha(driver)
                     continue
                return False

            # 2. Ekran görüntüsü alma
            captcha_container = instruction_element
            found_container = False
            for _ in range(5):
                try:
                    captcha_container = captcha_container.find_element(By.XPATH, "./..")
                    size = captcha_container.size
                    if size['height'] > 100 and size['width'] > 100:
                        found_container = True
                        break
                except:
                    break
            
            if found_container:
                captcha_container.screenshot("auth.png")
            else:
                driver.save_screenshot("full_page.png")
                from PIL import Image
                img = Image.open("full_page.png")
                loc = instruction_element.location
                img.crop((max(0, loc['x'] - 50), max(0, loc['y'] - 50), loc['x'] + 500, loc['y'] + 600)).save("auth.png")

            # 3. AI ile Çözüm
            api_key = CONFIG.get("gemini_api_key", "")
            if not api_key:
                 print("UYARI: Config dosyasında API Key yok!")
                 return False

            indices = solve_captcha_with_ai(api_key, "auth.png", target_number=None)
            
            if indices:
                print(f"Tıklanacak kutular: {indices}")
                from selenium.webdriver.common.action_chains import ActionChains
                
                # Koordinat analizi
                inst_y = instruction_element.location['y']
                all_imgs = driver.find_elements(By.CSS_SELECTOR, ".captcha-img")
                
                candidates = []
                for img in all_imgs:
                    if img.is_displayed():
                        loc = img.location
                        if loc['y'] > inst_y:
                            candidates.append({'e': img, 'y': loc['y'], 'x': loc['x']})
                
                unique_map = {}
                for c in candidates:
                    key = (round(c['x'] / 10), round(c['y'] / 10))
                    unique_map[key] = c
                unique_grid = list(unique_map.values())
                
                unique_grid.sort(key=lambda k: (round(k['y'] / 30), k['x']))
                
                print("Hücrelere tıklanıyor...")
                action = ActionChains(driver)
                for idx in indices:
                    if 1 <= idx <= len(unique_grid):
                        target = unique_grid[idx-1]
                        try:
                            action.move_to_element(target['e']).pause(0.1).click().pause(0.1).perform()
                        except:
                            driver.execute_script("arguments[0].parentElement.click();", target['e'])
                        time.sleep(0.1)
                    else:
                        print(f"Hata: {idx} nolu indeks yok.")
                
                print("Captcha Submit yapılıyor...")
                try:
                    time.sleep(0.5)
                    submit_btn = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Submit')]"))
                    )
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", submit_btn)
                    time.sleep(0.2)
                    driver.execute_script("arguments[0].click();", submit_btn)
                    print("Captcha yollandı.")
                    
                    time.sleep(2) # Gönderim sonrası kontrol için bekleme

                    # 4. Hata Kontrolü (Validation Summary)
                    print("Hata kontrolü yapılıyor...")
                    try:
                        error_xpath = "//*[contains(text(), 'Invalid captcha selection')]"
                        error_msgs = driver.find_elements(By.XPATH, error_xpath)
                        has_error = False
                        for err in error_msgs:
                            if err.is_displayed():
                                has_error = True
                                break
                        
                        if has_error:
                            print("⚠️ HATA: 'Invalid captcha selection' uyarısı görüldü.")
                            if attempt < max_retries - 1:
                                print("Yeniden denenecek (Reload)...")
                                reload_captcha(driver)
                                time.sleep(1)
                                continue # Döngünün başına dön
                            else:
                                print("Maksimum deneme sayısına ulaşıldı. Başarısız.")
                                return False
                        else:
                            print("✅ Captcha hatası görünmüyor, başarılı kabul ediliyor.")
                            if is_login:
                                time.sleep(3)
                            return True

                    except Exception as e:
                        print(f"Hata kontrolü sırasında istisna: {e}")
                        return True # Hata kontrolünde sorun çıktıysa, akışı bozmayalım

                except Exception as e:
                    print(f"Captcha gönderirken hata: {e}")

        except Exception as e:
            print(f"AI/Mantık Hatası: {e}")

    return False

def reload_captcha(driver):
    """
    Captcha'yı yenilemek için 'Reload' butonuna tıklar.
    """
    try:
        print("Captcha yenileniyor (Reload)...")
        reload_btn = driver.find_element(By.XPATH, "//*[contains(text(), 'Reload')]")
        driver.execute_script("arguments[0].click();", reload_btn)
        time.sleep(2)
    except:
        print("Reload butonu bulunamadı veya tıklanamadı.")

def solve_captcha_with_ai(api_key, image_path, target_number=None):
    try:
        import google.generativeai as genai
        from PIL import Image
        import json
        
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-3.6-flash')
        img = Image.open(image_path)
        
        prompt = """
        Analyze this image. 
        1. Read the instruction text at the top (e.g., "Please select all boxes with number X"). Identify the target number X.
        2. Analyze the 3x3 grid of boxes below the text.
        3. Identify which boxes contain the target number X.
        
        Output format (STRICT JSON):
        {
            "target_number": 123,
            "matches": [1, 5]
        }
        Return box indices as 1-based (1 is top-left, 9 is bottom-right).
        """
        
        print(f"Resim Gemini'ye gönderiliyor...")
        response = model.generate_content([prompt, img])
        print(f"AI Cevabı:\n{response.text}")
        usage = response.usage_metadata
        print(f"Token Kullanımı: {usage.prompt_token_count} prompt, {usage.candidates_token_count} candidate, {usage.total_token_count} total")
        text = response.text
        json_match = re.search(r"\{.*\}", text, re.DOTALL)
        if json_match:
            data = json.loads(json_match.group(0))
            return data.get("matches", [])
        return []
        
    except Exception as e:
        print(f"AI Çözüm Hatası: {e}")
        return []

if __name__ == "__main__":
    main()
