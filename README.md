# mac-sinama

Müstedrek'in Mac paketini GitHub'ın Mac sunucularında (Apple Silicon ve Intel) kurup açan, ekran görüntüsü alan ve kaldıran otomatik deneme.

Bu depo **açıktır**: buraya konan paketi, günlükleri ve ekran görüntülerini herkes görür. Kaynak kod, anahtar ya da kişisel dosya konmaz.

## Çalıştırma

Yayımlanmış son sürüm:

    gh workflow run mustedrek.yml -R mustafa-kalfa/mac-sinama

Belli bir sürüm:

    gh workflow run mustedrek.yml -R mustafa-kalfa/mac-sinama -f etiket=v1.1.1

Yayımlanmamış paket (önce bu depoya ön sürüm olarak yüklenir, herkese görünür):

    gh release create sinama-1.1.2 mustedrek-1.1.2-mac.zip -R mustafa-kalfa/mac-sinama --prerelease --notes "deneme"
    gh workflow run mustedrek.yml -R mustafa-kalfa/mac-sinama -f depo=mustafa-kalfa/mac-sinama -f etiket=sinama-1.1.2

Sonuç çalıştırmanın özetinde tablo olarak, görüntüler ve günlükler `sonuc-*` eklerinde durur (14 gün).

## Neyi denemez

- **Gerçek Şâmile yoktur.** Kur düğmesi açılsın diye Şâmile'nin klasör iskeleti taklit edilir. Kitap ekleme, geri yükleme ve yazı tipi denenmez.
- **Gatekeeper uyarısı** (internetten indirilen imzasız programın ilk açılışı) denenmez.
- Güncelleme (`--guncelle`) denenmez.
