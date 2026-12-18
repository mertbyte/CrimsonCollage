CrimsonCollage - Kolaj Stüdyosu (PySide6 + Pillow)
==================================================

Birden fazla resmi kırpmadan ve yeniden boyutlandırmadan, tam 1:1 orijinal
piksel boyutlarıyla tek bir kolajda birleştiren masaüstü uygulaması.


GEREKSİNİMLER
-------------
- Python >= 3.9
- PySide6 >= 6.2.0
- Pillow >= 9.1.0
- (Opsiyonel - .exe derlemek için) PyInstaller


KURULUM
-------
1. Depoyu indirin veya klonlayın ve proje klasörüne girin:
   cd CrimsonCollage

2. Gerekli kütüphaneleri kurun:
   pip install -r requirements.txt


ÇALIŞTIRMA
----------
python kolaj_studyosu.py


ÖZELLİKLER
----------
- 1:1 Orijinal Piksel Boyutu: Görseller kırpılmadan ve küçültülmeden doğal
  boyutlarıyla (EXIF yön bilgisi korunarak) birleştirilir.
- 5 Yerleşim Modu:
  * Yan Yana (Yatay şerit)
  * Alt Alta (Dikey şerit)
  * Izgara (Ayarlanabilir sütun sayısı)
  * Otomatik Paket (Karemsi, Geniş, Dikey hedef şekil seçenekleri)
  * Serbest Yerleşim (Sürükle-bırak, X/Y koordinat ve öne/arkaya sıralama)
- Düzenleme: Sürükle-bırak ile dosya ekleme ve listeyi yeniden sıralama,
  90 derece döndürme, resimler arası boşluk, dış kenar boşluğu ve köşe
  yuvarlatma ayarları.
- Arka Plan: Şeffaf (PNG/WebP), beyaz, siyah veya özel renk seçici.
- Önizleme: Ctrl + fare tekerleği ile yakınlaştırma/uzaklaştırma, Sığdır ve
  %100 görünüm modları.
- Dışa Aktarma: Arayüzü dondurmayan arka plan işlemiyle (QThread) PNG, JPEG
  ve WebP formatlarında (kalite ayarlı) tam boyut kayıt.
- Desteklenen Formatlar: PNG, JPG/JPEG, WebP, BMP, GIF, TIF/TIFF.
- Hızlı Test: "Örnek Resimler" butonu ile farklı boyutlarda 4 örnek görsel
  oluşturup tüm modları anında deneyebilirsiniz.


EXE OLUŞTURMA (PyInstaller)
---------------------------
Tek dosya ve pencere modunda (konsolsuz) çalıştırılabilir .exe almak için:

pip install pyinstaller
pyinstaller --onefile --windowed --icon=kolaj_studyosu.ico --add-data "kolaj_studyosu.ico;." --name "KolajStudyosu" kolaj_studyosu.py

Çıktı dosyası dist\KolajStudyosu.exe konumunda oluşturulur.


PROJE DOSYALARI
---------------
- kolaj_studyosu.py   : Ana uygulama kaynak kodu
- kolaj_studyosu.ico  : Uygulama ve .exe ikonu
- requirements.txt    : Python bağımlılık listesi
- README.txt          : Proje açıklaması ve kullanım kılavuzu

Not: GitHub'a yüklerken build/, dist/, __pycache__/ klasörlerini ve
KolajStudyosu.spec dosyasını .gitignore içine eklemeniz önerilir.
