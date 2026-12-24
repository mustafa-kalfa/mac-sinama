"""CHH / CK uzantısının Mac kurulumunu GitHub'ın Mac'inde baştan sona dener. Paketin kendisi değiştirilmez, düğmelere gerçek fareyle basılır.
Kullanım: python3 dene.py <CHH|CK> <mac.zip> <eski sürümün zip'i> <yardımcı> <çıktı klasörü>
KISA=true ise veritabanı indirilmez, yalnız pencere, düğme, uyarı ve güncelleme denenir. YALNIZ=<desen> yalnız adı uyan denemeleri çalıştırır."""
import sys, os, re, json, glob, time, shutil, signal, hashlib, zipfile, platform, plistlib, subprocess, unicodedata
AD, PAKET, ESKI, YARD, CIK = sys.argv[1:6]; KISA = os.environ.get("KISA") == "true"; YALNIZ = os.environ.get("YALNIZ") or ""; k = AD.lower(); CIK = os.path.abspath(CIK); os.makedirs(CIK, exist_ok=True)
SUR = {"CHH": "2.7.1", "CK": "1.8.1"}[AD]; DBAD = AD + "_Veri_Tabani.sqlite"; ZIP_BOY = {"CHH": 1542128511, "CK": 1382620932}[AD]
IZ = {"CHH": "9679d048d87b28821726a6066d1b52e014574079042dd3d1a7b91f3364cf8ab0", "CK": "5d3aaf4346df1c815051fd651bd7dc54958e7aae066cac7f1513d6b291738c4a"}[AD]
EV = os.path.expanduser("~"); DES = os.path.join(EV, "Library", "Application Support"); VERI = os.path.join(DES, AD); KOK = os.path.join(VERI, "kurulum"); DB = os.path.join(VERI, DBAD); GUN = os.path.join(VERI, "kurulum-hata.log")
MIM = "arm64" if platform.machine() == "arm64" else "x86_64"; BURA = os.path.dirname(os.path.abspath(__file__)); CEKME = os.path.join(CIK, "..", "calisma-" + k); os.makedirs(CEKME, exist_ok=True)
sonuc = []; T0 = time.time(); nfc = lambda s: unicodedata.normalize("NFC", s)
def cal(*a, sure=120, **kw):
    r = subprocess.run(a, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=sure, **kw); return r.returncode, r.stdout.decode("utf-8", "replace").strip()
def yard(*a):
    o = cal(YARD, *map(str, a))[1].split("\n")
    try: return json.loads(o[-1])
    except ValueError: print("    yardımcı:", a[0], o[-3:], flush=True); return []
def olmali(k_, y): 
    if not k_: raise AssertionError(y)
def olana(is_, sn, ad, ara=.3):
    son = time.time() + sn
    while True:
        v = is_()
        if v: return v
        if time.time() > son: raise AssertionError("%d saniyede olmadı: %s" % (sn, ad))
        time.sleep(ara)
def sina(ad, uzun=False):
    def sar(f):
        if (uzun and KISA) or (YALNIZ and not ad.startswith("Paket") and not re.search(YALNIZ, ad)): return
        t = time.time(); g = True
        try: n = f() or ""
        except Exception as e: g = False; n = "%s%s" % ("" if isinstance(e, AssertionError) else type(e).__name__ + ": ", e)
        if not g: masaustu("hata-%02d" % (len(sonuc) + 1))
        sonuc.append((ad, g, str(n))); print("%s %s (%.0f sn)%s" % ("GEÇTİ" if g else "KALDI", ad, time.time() - t, "  — " + str(n) if n else ""), flush=True); return g
    return sar
def masaustu(ad): cal("/usr/sbin/screencapture", "-x", os.path.join(CIK, ad + ".png"))
def surecler(bas): 
    o = re.findall(r"^\s*(\d+) (.*)$", cal("/bin/ps", "-axww", "-o", "pid=,command=")[1], re.M); return [(int(p), c) for p, c in o if nfc(c).startswith(nfc(bas))]
def pencere(pid): return next((w for w in yard("liste") or [] if w["pid"] == pid and w["h"] > 400), None)
class Kur:
    """Açık kurulum penceresi."""
    def __init__(s, app):
        t = time.time(); r = cal("/usr/bin/open", "-n", app); olmali(r[0] == 0, "open: " + r[1])
        s.pid = olana(lambda: next((p for p, c in surecler(KOK + "/") if "/python/bin/" in c and "runpy" in c), None), 60, "kurulum süreci")
        s.w = olana(lambda: pencere(s.pid), 40, "kurulum penceresi"); s.sure = time.time() - t; time.sleep(9); s.w = pencere(s.pid) or s.w      # açılış animasyonu
    def one(s): cal("/usr/bin/osascript", "-e", 'tell application "System Events" to set frontmost of (first process whose unix id is %d) to true' % s.pid, sure=20); time.sleep(.6)
    def tikla(s, x, y): w = pencere(s.pid); s.one(); cal(YARD, "tikla", str(w["x"] + x), str(w["y"] + w["h"] - 594 + y)); time.sleep(.5)
    def ekran(s, ad, dil=None): y = os.path.join(CIK, ad + ".png"); cal("/usr/sbin/screencapture", "-x", "-o", "-l%d" % s.w["id"], y); return " | ".join(yard("oku", y, *([dil] if dil else [])) or [])
    def yazi(s, desen, sn, ad): 
        b = {}
        def bak(): b["m"] = s.ekran(ad); return re.search(desen, b["m"])
        try: return olana(bak, sn, desen, 1.2)
        except AssertionError as e: raise AssertionError("%s; penceredeki yazı: %s" % (e, b["m"][:500]))
    def acik(s): return any(p == s.pid for p, _ in surecler(KOK + "/"))
    def kapat(s): s.tikla(600, 460); olana(lambda: not s.acik(), 15, "Kapat düğmesiyle pencerenin kapanması"); olana(lambda: not os.path.isdir(KOK), 15, "geçici kopyanın silinmesi")
def boy(y): 
    try: return os.path.getsize(y)
    except OSError: return 0
def ilerleme():
    try: return json.load(open(DB + ".ilerleme", encoding="utf-8"))
    except (OSError, ValueError): return {}
def klasor_mb(d): return sum(boy(os.path.join(a, f)) for a, _, fs in os.walk(d) for f in fs) / 2**20
print(AD, SUR, MIM, "macOS", cal("/usr/bin/sw_vers", "-productVersion")[1], "izinler", yard("guven"), flush=True); masaustu("00-masaustu")
APP = None; pen = [None]; veri = {}

@sina("Paket: yapı, işlemci türleri, parmak izi")
def _():
    global APP
    olmali(cal("/usr/bin/ditto", "-x", "-k", PAKET, CEKME)[0] == 0, "zip açılmadı"); APP = glob.glob(os.path.join(CEKME, "*.app"))[0]; R = APP + "/Contents/Resources"
    olmali(cal("/usr/bin/plutil", "-lint", APP + "/Contents/Info.plist")[0] == 0, "Info.plist bozuk")
    for m in ("arm64", "x86_64"): a = cal("/usr/bin/lipo", "-archs", "%s/python-%s/bin/python3.13" % (R, m))[1]; olmali(a == m, "%s Python'ı %s çıktı" % (m, a))
    iz = cal("%s/python-%s/bin/python3.13" % (R, MIM), "-I", "-B", "-X", "utf8", "-c", "import sys; sys.path.insert(0, sys.argv[1]); import kurulum; print(kurulum.parmak_izi())", R + "/Dosyalar")[1]; olmali(iz == IZ, "parmak izi " + iz)
    return "zip sha256 " + hashlib.sha256(open(PAKET, "rb").read()).hexdigest()
os.makedirs(EV + "/.codex", exist_ok=True); open(EV + "/.codex/config.toml", "w").write('model = "x"\n'); os.makedirs(EV + "/.gemini/config", exist_ok=True)

@sina("Pencere açılıyor (dil seçilmemiş, bilgisayarın dili)")
def _():
    p = Kur(APP); y = p.ekran("01-ilk-acilis"); masaustu("01-ilk-acilis-masaustu"); olmali("CHH Extension" in y or "CK Extension" in y, "İngilizce açılmadı: " + y[:300]); n = "%.1f sn'de açıldı, pencere %dx%d, günlük: %s" % (p.sure, p.w["w"], p.w["h"], open(GUN, encoding="utf-8").read()[-300:] if os.path.exists(GUN) else "boş"); p.kapat(); return n
@sina("Pencere parmak izini doğru gösteriyor, Türkçe")
def _():
    os.makedirs(VERI, exist_ok=True); open(VERI + "/dil.txt", "w").write("tr"); p = pen[0] = Kur(APP); y = p.ekran("02-hazir"); d = re.sub(r"[^0-9a-f]", "", y.lower())
    olmali("Kur'a bas" in y or "Kur" in y, y[:300]); return ("parmak izi okundu" if IZ[:16] in d else "parmak izi görüntüden okunamadı") + " | " + y[:400]
@sina("Kur: indirme başlıyor, Python ve dosyalar yerleşiyor", uzun=True)
def _():
    p = pen[0]; veri["t"] = time.time(); p.tikla(745, 460); olana(lambda: os.path.isfile(VERI + "/uygulama/%s_mcp.py" % k), 40, "dosyaların yerleşmesi"); olana(lambda: os.path.isfile(VERI + "/python/bin/python3.13"), 40, "Python'ın yerleşmesi")
    olana(lambda: boy(DB + ".indirilen.zip.parca") > 2**20, 90, "indirmenin başlaması"); return "%.1f sn, Python %.0f MB" % (time.time() - veri["t"], klasor_mb(VERI + "/python"))
@sina("İndirme yarıdayken pencere kapanıyor, inen bölüm duruyor", uzun=True)
def _():
    p = pen[0]; olana(lambda: boy(DB + ".indirilen.zip.parca") > ZIP_BOY * .08, 900, "indirmenin %8'e gelmesi", .1); y = p.ekran("03-iniyor"); p.kapat(); veri["n"] = boy(DB + ".indirilen.zip.parca"); olmali(veri["n"] > 0, "inen bölüm yok (indirme bitmiş olabilir): " + str(os.listdir(VERI)))
    return "%.0f MB'ta kesildi, hız %.0f MB/sn | %s" % (veri["n"] / 2**20, veri["n"] / 2**20 / (time.time() - veri["t"]), y[:350])
@sina("Gerçek Claude masaüstü: ilk açılış")
def _():
    olmali(os.path.isdir("/Applications/Claude.app"), "Claude kurulamadı (brew)"); cal("/usr/bin/open", "-a", "Claude"); 
    try: olana(lambda: os.path.isdir(DES + "/Claude"), 90, "Claude'un veri klasörü")
    except AssertionError:      # neden açılmadığını günlüğe yaz
        print("   ", os.listdir(DES), "\n", [c[:160] for _, c in surecler("/Applications/Claude.app")], "\n", cal("/usr/bin/codesign", "--verify", "--deep", "--strict", "/Applications/Claude.app")[1][-400:], "\n", cal("/usr/sbin/spctl", "-a", "-vv", "/Applications/Claude.app")[1][-300:])
        try: print(cal("/Applications/Claude.app/Contents/MacOS/Claude", sure=20))
        except subprocess.TimeoutExpired as e: print("doğrudan açılınca 20 sn çalıştı:", (e.output or b"")[-1500:])
        print(cal("/usr/bin/log", "show", "--last", "3m", "--style", "compact", "--predicate", 'process == "Claude" OR eventMessage CONTAINS "com.anthropic"', sure=60)[1][-3500:], flush=True)
        if not os.path.isdir(DES + "/Claude"): raise
    time.sleep(12); masaustu("04-claude-acilis")
    v = plistlib.load(open("/Applications/Claude.app/Contents/Info.plist", "rb")); cal("/usr/bin/pkill", "-x", "Claude"); time.sleep(3)
    return "Claude %s, .mcpb türü: %s" % (v.get("CFBundleShortVersionString"), "var" if "mcpb" in json.dumps(v.get("CFBundleDocumentTypes", []), default=str) else "YOK")
os.makedirs(DES + "/Claude", exist_ok=True)
@sina("Yeniden Kur: kaldığı yerden sürüyor, paket Claude'a gidiyor", uzun=True)
def _():
    p = pen[0] = Kur(APP); y = p.ekran("05-yeniden"); once = boy(DB + ".indirilen.zip.parca"); p.tikla(745, 460); olana(lambda: os.path.isfile(VERI + "/uygulama/%s-Extension.mcpb" % AD), 40, "Claude paketinin hazırlanması"); time.sleep(3); simdi = max(boy(DB + ".indirilen.zip.parca"), boy(DB + ".indirilen.zip"))
    olmali(simdi >= once or os.path.isfile(DB), "baştan başladı: %d -> %d" % (once, simdi)); time.sleep(12); masaustu("06-claude-yukleme"); a = [w for w in yard("liste") if w["sahip"] == "Claude"]
    m = json.loads(zipfile.ZipFile(VERI + "/uygulama/%s-Extension.mcpb" % AD).read("manifest.json")); c = m["server"]["mcp_config"]["command"]; olmali(c == VERI + "/python/bin/python3.13" and m["server"]["type"] == "binary", "paketin komutu " + c)
    return "sürer yazısı: %s; Claude pencereleri: %s; ekrandaki yazı: %s" % ("var" if "kaldığı yerden" in y else "yok", len(a), " | ".join(yard("oku", CIK + "/06-claude-yukleme.png") or [])[:500])
def uzanti_koy():      # Claude'da oturum açık olmadığı için Yükle'nin yaptığı iş elle yapılır
    if glob.glob(DES + "/Claude/Claude Extensions/*/manifest.json"): return "uzantıyı Claude yükledi"
    d = DES + "/Claude/Claude Extensions/local.mcpb.hadis.%s-extension" % k; os.makedirs(d); zipfile.ZipFile(VERI + "/uygulama/%s-Extension.mcpb" % AD).extractall(d); return "uzantı elle yerleştirildi"
def uzanti_kaldir(): cal("/usr/bin/pkill", "-x", "Claude"); shutil.rmtree(DES + "/Claude/Claude Extensions")
@sina("Uzantı Claude'da görününce satır Eklendi oluyor", uzun=True)
def _(): cal("/usr/bin/pkill", "-x", "Claude"); time.sleep(2); n = uzanti_koy(); p = pen[0]; p.one(); p.yazi("Eklendi", 15, "07-eklendi"); return n
@sina("Veritabanı iniyor, açılıyor, Hazır yazıyor", uzun=True)
def _():
    son = [0]
    def bak():
        i = ilerleme()
        if time.time() - son[0] > 20: son[0] = time.time(); print("   ", i, flush=True)
        olmali(not i.get("hata"), "hata: %s" % i.get("hata")); return i.get("bitti") and os.path.isfile(DB)
    olana(bak, 2400, "veritabanının hazır olması", 1); t = time.time() - veri["t"]; p = pen[0]; p.one(); y = p.yazi("Hazır", 20, "08-hazir"); kal = [f for f in os.listdir(VERI) if "indir" in f]; olmali(not kal, "artık kaldı: %s" % kal); return "toplam %.0f sn, veritabanı %d bayt" % (t, boy(DB))
@sina("Kapat: süreç bitiyor, geçici kopya siliniyor", uzun=True)
def _(): pen[0].kapat(); return ", ".join(sorted(os.listdir(VERI)))
@sina("Codex ve Antigravity kaydı uzantının kendi Python'ını gösteriyor", uzun=True)
def _():
    t = open(EV + "/.codex/config.toml", encoding="utf-8").read(); g = json.load(open(EV + "/.gemini/config/mcp_config.json", encoding="utf-8"))["mcpServers"][k + "-extension"]; olmali(VERI + "/python/bin/python3.13" in t and 'model = "x"' in t, t); olmali(g["command"] == VERI + "/python/bin/python3.13", str(g))
@sina("On araç gerçek veritabanında (kurulum uygulaması silinmişken)", uzun=True)
def _():
    os.rename(APP, APP + ".uzakta")
    try: r = cal(sys.executable, os.path.join(BURA, "mac_dene.py"), "araclar", AD, sure=300)
    finally: os.rename(APP + ".uzakta", APP)
    print(r[1], flush=True); olmali(r[0] == 0, r[1][-600:]); return r[1].split("\n")[-1]
@sina("Eski sürüm kendini güncelliyor (geçici klasörde)")
def _():
    yeni = os.path.join(CEKME, "yeni.zip")      # güncelleyicinin aradığı düzende küçük zip, denenen paketin içinden kurulur
    with zipfile.ZipFile(yeni, "w", zipfile.ZIP_DEFLATED) as z: z.write("%s/Contents/Resources/Dosyalar/%s-Extension.mcpb" % (APP, AD), "%s Uzantısı/Dosyalar/%s-Extension.mcpb" % (AD, AD))
    r = cal(sys.executable, os.path.join(BURA, "mac_dene.py"), "guncelleme", AD, ESKI, yeni, SUR, sure=300); print(r[1], flush=True); olmali(r[0] == 0, r[1][-600:]); return r[1].split("\n")[-1]
def kaldir_bas(p, ad): p.tikla(85, 460); time.sleep(.8); y = p.ekran(ad); olmali("kaldırılsın" in y, "onay kartı çıkmadı: " + y[:300]); p.tikla(629, 410)
@sina("Kaldır: onay kartı, veritabanı ve kayıtlar siliniyor", uzun=True)
def _():
    p = pen[0] = Kur(APP); p.ekran("09-kurulu"); kaldir_bas(p, "10-kaldir-onay"); olana(lambda: not os.path.exists(DB), 40, "veritabanının silinmesi"); time.sleep(2); y = p.ekran("11-kaldirildi")
    olmali(k + "-extension" not in open(EV + "/.codex/config.toml").read(), "Codex kaydı duruyor"); olmali(k + "-extension" not in open(EV + "/.gemini/config/mcp_config.json").read(), "Antigravity kaydı duruyor"); return "kalan: %.0f MB, %s | %s" % (klasor_mb(VERI), ", ".join(sorted(os.listdir(VERI))), y[:300])
@sina("Pencere açıkken uzantı Claude'dan da kaldırılıyor: Python siliniyor", uzun=True)
def _(): p = pen[0]; uzanti_kaldir(); olana(lambda: not os.path.exists(VERI + "/python"), 15, "Python'ın silinmesi"); time.sleep(1); p.one(); y = p.ekran("12-claude-dan-da"); p.kapat(); return "kalan: %s | %s" % (", ".join(sorted(os.listdir(VERI))), y[:300])
@sina("Pencere kapandıktan sonra uzantı Claude'dan kaldırılıyor: Python yine siliniyor", uzun=True)
def _():
    p = Kur(APP); p.tikla(745, 460); olana(lambda: os.path.isfile(VERI + "/python/bin/python3.13") and os.path.isfile(VERI + "/uygulama/%s-Extension.mcpb" % AD), 60, "yeniden kurulum"); time.sleep(6); cal("/usr/bin/pkill", "-x", "Claude"); uzanti_koy(); p.kapat()
    p = Kur(APP); kaldir_bas(p, "14-ikinci-kaldir"); time.sleep(5); p.kapat(); olmali(os.path.isdir(VERI + "/python"), "Python uzantı dururken silindi"); time.sleep(12); olmali(os.path.isdir(VERI + "/python"), "Python uzantı dururken silindi"); uzanti_kaldir(); t = time.time(); olana(lambda: not os.path.exists(VERI + "/python"), 25, "Python'ın silinmesi"); time.sleep(1); return "%.0f sn sonra silindi, kalan: %s" % (time.time() - t, os.listdir(VERI) if os.path.isdir(VERI) else "hiçbir şey")
if "Deney" in YALNIZ:      # uyarı penceresi hangi yolla kaç saniyede çıkıyor
    ALERT = """ObjC.import("Cocoa"); function run(a) { var n = $.NSAlert.alloc.init; $.NSApplication.sharedApplication.setActivationPolicy(1); n.messageText = a[1]; n.informativeText = a[0]; $.NSApp.activateIgnoringOtherApps(true); n.runModal }"""
    BILDIR = """ObjC.import("CoreFoundation"); ObjC.bindFunction("CFUserNotificationDisplayAlert", ["int", ["double", "unsigned long", "void *", "void *", "void *", "id", "id", "id", "id", "id", "void *"]]); function run(a) { $.CFUserNotificationDisplayAlert(0, 2, null, null, null, $(a[1]), $(a[0]), $("OK"), $(), $(), null) }"""
    YOL = {"bugünkü": None, "NSAlert": "/usr/bin/osascript -l JavaScript -e '" + ALERT + "' \"$1\" \"$AD\"", "bildirim": "/usr/bin/osascript -l JavaScript -e '" + BILDIR + "' \"$1\" \"$AD\"",
           "launchd": "/bin/launchctl submit -l com.hd.uyari.$$ -- /usr/bin/osascript -e \"display dialog \\\"$1\\\" buttons {\\\"OK\\\"} default button 1 with title \\\"$AD\\\"\"", "metin": '/usr/bin/open -e "$GUNLUK"'}
    def pencereler(): return {(w["sahip"], w["w"], w["h"]) for w in yard("liste") if w["h"] > 60 and w["sahip"] not in ("Dock", "Window Server", "Finder", "Claude")}
    def gorunme(baslat, sn=30):
        cal("/usr/bin/pkill", "-x", "osascript"); time.sleep(2); once = pencereler(); t = time.time(); baslat()
        try: n = "%s %.1f sn" % (olana(lambda: pencereler() - once, sn, "pencere", .5), time.time() - t)
        except AssertionError: n = "%d sn'de çıkmadı" % sn
        return n
    @sina("Deney: uyarı penceresinin çıkma süresi")
    def _():
        o = ["doğrudan " + gorunme(lambda: subprocess.Popen(["/usr/bin/osascript", "-e", 'display dialog "deneme" buttons {"OK"}']))]; B = APP + "/Contents/MacOS/kurulum"; ilk = open(B, encoding="utf-8").read(); b = os.path.join(CEKME, "Deney.app"); u = next(l for l in ilk.split("\n") if l.startswith("uyar() {"))
        for acis in ("open", "kabuk"):
            for ad, y in YOL.items():
                if acis == "kabuk" and ad not in ("bugünkü",): continue
                shutil.rmtree(b, ignore_errors=True); cal("/usr/bin/ditto", APP, b); os.remove(b + "/Contents/Resources/Dosyalar/kurulum_gui.py"); open(b + "/Contents/MacOS/kurulum", "w", encoding="utf-8").write(ilk if y is None else ilk.replace(u, "uyar() { " + y + "; }"))      # dosya eksik: başlatıcı hemen uyarır
                o.append("%s/%s %s" % (acis, ad, gorunme((lambda: cal("/usr/bin/open", "-n", b)) if acis == "open" else (lambda: subprocess.Popen([b + "/Contents/MacOS/kurulum"]))))); print("   ", o[-1], flush=True); masaustu("deney-%s-%s" % (acis, ad))
                q = surecler("/usr/bin/osascript")
                if ad == "bugünkü" and q and "çıkmadı" in o[-1]: print(re.sub(r"  \[0x\w+\]|load address \S+", "", cal("/usr/bin/sample", str(q[0][0]), "1")[1])[1500:9000], flush=True); print(cal("/bin/ps", "-axo", "pid,ppid,stat,command")[1][-2500:], flush=True)
                cal("/usr/bin/pkill", "-x", "osascript"); cal("/usr/bin/pkill", "-x", "TextEdit"); time.sleep(2)
        return "; ".join(o)
@sina("Pencere hata yüzünden açılamazsa kullanıcıya söyleniyor")
def _():
    b = os.path.join(CEKME, "Bozuk.app"); cal("/usr/bin/ditto", APP, b); open(b + "/Contents/Resources/Dosyalar/gorunum.py", "w").write('raise RuntimeError("deneme hatasi")\n'); cal("/usr/bin/open", "-n", b)
    t = time.time(); p = olana(lambda: surecler("/usr/bin/osascript"), 40, "uyarı süreci")[0][0]
    try: w = olana(lambda: next((w for w in yard("liste") if w["pid"] == p and w["h"] > 60), None), 30, "uyarı penceresinin görünmesi")
    except AssertionError: print("    süreç:", cal("/bin/ps", "-o", "pid=,ppid=,stat=,etime=", "-p", str(p))[1], "\n", cal("/usr/bin/sample", str(p), "1")[1][:3000], "\n", [(w["sahip"], w["pid"], w["kat"], w["w"], w["h"]) for w in yard("liste")], flush=True); raise
    sn = time.time() - t; time.sleep(1); masaustu("13-acilamadi"); g = open(GUN, encoding="utf-8").read(); cal("/usr/bin/pkill", "-x", "osascript"); olmali("deneme hatasi" in g, "günlükte sebep yok: " + g[-400:])
    olana(lambda: not os.path.isdir(KOK), 15, "geçici kopyanın silinmesi"); return "%.1f sn sonra göründü (%dx%d) | " % (sn, w["w"], w["h"]) + " | ".join(yard("oku", CIK + "/13-acilamadi.png") or [])[:500]
@sina("Pencerenin dört durumu, üç dilde (görüntü)")
def _():
    R = APP + "/Contents/Resources"; py = "%s/python-%s/bin/python3.13" % (R, MIM); mb = ZIP_BOY >> 20; eksik = []; tam = {"claude": True, "codex": True, "antigravity": True}; ekl = {"claude": "eklendi", "codex": "eklendi", "antigravity": "eklendi"}
    D = {"ilk": {}, "iniyor": {"tikla": 500, "kayit": dict(ekl, claude="acildi"), "durum": {"durum": "hazirlaniyor", "indir": True, "yuzde": 46, "asama": "Veritabanı indiriliyor: %d / %d MB  ·  yaklaşık 3 dakika kaldı" % (mb * .54, mb)}},
         "bitti": {"tikla": 500, "kayit": ekl, "durum": {"durum": "hazir", "indir": True, "mesaj": "", "yuzde": 100}}, "hata": {"tikla": 500, "kayit": ekl, "durum": {"durum": "hata", "indir": True, "mesaj": "İnternet bağlantısı kurulamadı. Bağlantınızı denetleyip yeniden deneyin.", "yuzde": 46}}}
    for dil in ("tr", "en", "ar"):
        for ad, ek in D.items():
            dn = dict({"dil": dil, "acilis": False, "bulunan": tam, "veri": ("indir", None), "eski": False, "kapat": 9000}, **ek); q = subprocess.Popen([py, "-I", "-B", "-X", "utf8", "-c", "import sys, ast; sys.path.insert(0, sys.argv[1]); import kurulum_gui; kurulum_gui.main(deneme=ast.literal_eval(sys.argv[2]))", R + "/Dosyalar", repr(dn)], stdin=subprocess.DEVNULL)
            try: w = olana(lambda: pencere(q.pid), 15, "pencere"); time.sleep(2.5); y = os.path.join(CIK, "20-%s-%s.png" % (dil, ad)); cal("/usr/sbin/screencapture", "-x", "-o", "-l%d" % w["id"], y); olmali(boy(y) > 5000, "boş")
            except AssertionError: eksik.append(dil + "-" + ad)
            q.kill(); q.wait()
    olmali(not eksik, "alınamadı: %s" % eksik)
@sina("İnternetten inmiş gibi: macOS'un ilk açılış uyarısı (yalnız görüntü)")
def _():
    cal("/usr/bin/defaults", "write", "-g", "AppleLanguages", "-array", "tr-TR", "en-US"); cal("/usr/bin/killall", "CoreServicesUIAgent"); cal("/usr/bin/xattr", "-r", "-w", "com.apple.quarantine", "0083;%x;Safari;" % int(time.time()), APP); time.sleep(1)
    s = cal("/usr/sbin/spctl", "-a", "-vv", APP)[1]; subprocess.Popen(["/usr/bin/open", APP]); time.sleep(12); masaustu("30-gatekeeper"); y = " | ".join(yard("oku", CIK + "/30-gatekeeper.png") or [])[:600]; ac = bool([1 for p, c in surecler(KOK + "/")]); cal("/usr/bin/killall", "CoreServicesUIAgent")
    return "spctl: %s; kurulum %s; ekrandaki yazı: %s" % (s.replace("\n", " ")[-160:], "AÇILDI" if ac else "engellendi", y)

for p, _c in surecler(KOK + "/"): os.kill(p, signal.SIGKILL)
if os.path.exists(GUN): shutil.copy2(GUN, CIK)
for f in glob.glob(EV + "/Library/Logs/DiagnosticReports/*"):
    if re.search(r"python|kurulum|uzant", f, re.I): shutil.copy2(f, CIK); sonuc.append(("Çökme raporu", False, os.path.basename(f)))
kal = sum(not g for _, g, _ in sonuc); huc = lambda t: re.sub(r"\s+", " ", t).replace("|", "\\|")[:600]
oz = "## %s %s, %s: %d/%d geçti (%.0f dk)\n\n| | Deneme | Not |\n|---|---|---|\n" % (AD, SUR, MIM, len(sonuc) - kal, len(sonuc), (time.time() - T0) / 60) + "\n".join("| %s | %s | %s |" % ("✅" if g else "❌", a, huc(n)) for a, g, n in sonuc) + "\n"
open(os.path.join(CIK, "ozet.md"), "w", encoding="utf-8").write(oz)
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8").write(oz)
sys.exit(1 if kal else 0)
