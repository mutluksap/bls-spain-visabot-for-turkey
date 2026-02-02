# NOT: ReadMe yapay zeka ile yazılmıştır.

# BLS İspanya Randevu Otomasyonu 🇪🇸🤖

Bu proje, BLS International İspanya vize randevu sistemindeki işlemleri otomatize etmek için geliştirilmiş bir Python scriptidir.

## Özellikler 🚀

*   **Tam Otomatik Giriş**: E-posta ve şifre ile giriş yapar.
*   **Akıllı Captcha Çözümü**: Google Gemini AI (Flash Model) kullanarak görsel captcha engellerini aşar.
*   **Oturum Koruma**: "Session Expired" hatası alındığında script kapanmaz, otomatik olarak yeniden giriş yapar.
*   **Akıllı Bekleme**: Sayfa yüklenmelerini ve dinamik elementleri akıllıca bekler.
*   **Form Doldurma**: Randevu formundaki dropdown menüleri (Şehir, Vize Tipi vb.) otomatik olarak sizin ayarlarınıza göre doldurur.
*   **Slot Kontrolü**: Sürekli tarama yapar, "No slots available" uyarısı yoksa (yani randevu varsa) sizi uyarır.

## Kurulum 🛠️

1.  Bu depoyu (repository) klonlayın veya indirin.
2.  Gerekli Python kütüphanelerini yükleyin:

```bash
pip install -r requirements.txt
```

3.  **Google Gemini API Anahtarı** edinin. (Google AI Studio üzerinden ücretsiz alınabilir).

## Ayarlar (`config.json`) ⚙️

Proje dizininde `config.json.example` dosyasının adını `config.json` olarak değiştirin ve içini doldurun:

```json
{
    "email": "SIZIN_EMAIL_ADRESINIZ",
    "password": "SIZIN_SIFRENIZ",
    "gemini_api_key": "AIzaSy...",
    "form_details": [
        {
            "label": "Jurisdiction",
            "value": "Istanbul"
        },
        ...
    ]
}
```

*   **email/password**: BLS hesabınızın giriş bilgileri.
*   **gemini_api_key**: Captcha çözümü için gerekli API anahtarı.
*   **form_details**: Randevu formunda seçilmesini istediğiniz değerler.

## Kullanım ▶️

Terminal veya komut satırında scripti çalıştırın:

```bash
python main.py
```

Script sırasıyla:
1.  Giriş yapacak.
2.  Captcha çözecek.
3.  Randevu sayfasına gidecek.
4.  Slot kontrolü yapacak. 
5.  Eğer oturum düşerse otomatik başa dönecek.
6.  Slot bulursa log ekranında "MÜJDE!" yazarak duracaktır.

## Uyarı ⚠️

Bu yazılım sadece eğitim ve test amaçlıdır. Otomasyon araçlarının kullanımı ilgili web sitesinin hizmet koşullarına aykırı olabilir. Sorumluluk kullanıcıya aittir.
