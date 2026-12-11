# portwatch

**Dinlenen portları listele, referans kaydet, değişimleri canlı izle.**

Tek komutla "şu an hangi portlar açık?" sorusunu yanıtlar; kaydettiğin referansa
göre yeni açılan veya kapanan portları gösterir. Sıfır bağımlılık — sadece
Python standart kütüphanesi.

## Kurulum

```bash
pip install .
# veya kurmadan:
python3 -m portwatch list
```

## Kullanım

```bash
# şu an dinlenen portlar
portwatch list

# JSON çıktı (script'ler için)
portwatch list --json

# mevcut durumu referans olarak kaydet
portwatch save ports.json

# referanstan bu yana ne değişti?
portwatch diff ports.json

# canlı izle: 5 saniyede bir kontrol, değişimde yaz
portwatch watch --interval 5 --baseline ports.json
```

### Örnek çıktı

```
tcp/3000   *                      node(4821)
tcp/8000   127.0.0.1              python3(5120)
tcp/22     *                      sshd(122)

3 dinleyici
```

```
$ portwatch diff ports.json
  + tcp/8080   *                      python3(9134)
  - tcp/3000   *                      node(4821)
```

## Nasıl çalışır

- Portlar `lsof -nP -iTCP -sTCP:LISTEN` ile okunur; `lsof` yoksa `netstat -an`
  yedeği devreye girer.
- `diff`, soketleri `(protokol, port, adres)` üçlüsüyle eşleştirir. Süreç adı
  değişirse port değişmiş sayılmaz.
- Referans dosyası sürümlü JSON'dur (`version: 1`); eski sürümler reddedilir.

## Test

```bash
python3 -m unittest discover -s tests -t . -v
```

15 test: ayrıştırıcılar (lsof, macOS/Linux netstat), karşılaştırma ve referans
dosyası.

## Sınırlar

- Tarama yapmaz; yalnızca yerel sistemin dinlediği soketleri okur.
- `lsof` bazı sistemlerde root gerektirebilir; o durumda `netstat` yedeği
  süreç bilgisi olmadan çalışır.
- UDP dinleyicileri şu an kapsam dışı.

## Lisans

MIT — [LICENSE](LICENSE)
