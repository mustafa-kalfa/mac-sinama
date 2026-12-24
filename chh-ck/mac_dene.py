"""CHH / CK Mac denemesinin yardımcıları (24 Aralık 2026). Yalnız standart kitaplık.
  python3 mac_dene.py durum                                    bilgisayardaki hâli yazar, hiçbir şeyi değiştirmez (denemeden önce ve sonra çalıştırılır)
  python3 mac_dene.py araclar <CHH|CK>                         Claude'da yüklü uzantının komutuyla sunucuyu açar, on aracı gerçek veritabanında çağırır
  python3 mac_dene.py araclar <CHH|CK> <python> <sunucu.py>    aynısı, verilen Python ve sunucu dosyasıyla
  python3 mac_dene.py guncelleme <CHH|CK> <eski zip> <yeni zip> <yeni sürüm>   eski sürümün kendi güncelleyicisi, geçici klasörde (gerçek kuruluma dokunmaz)"""
import sys, os, re, io, json, glob, time, hashlib, zipfile, tempfile, pathlib, platform, subprocess
EV = os.path.expanduser("~"); DESTEK = os.path.join(EV, "Library", "Application Support"); hata = 0
def kontrol(ad, ok, ek=""):
    global hata; hata += not ok; print("%-46s %s  %s" % (ad, "tamam" if ok else "HATA ", ek), flush=True)
def tanim(kisa):
    """Claude'da yüklü uzantının manifest.json dosyası (yoksa None)."""
    for m in glob.glob(os.path.join(DESTEK, "Claude", "Claude Extensions", "*", "manifest.json")):
        try: j = json.load(open(m, encoding="utf-8"))
        except (OSError, ValueError): continue
        if j.get("name") == kisa.lower() + "-extension": return m
def durum():
    print("sistem  ", platform.mac_ver()[0] or platform.platform(), platform.machine())
    for ad in ("CHH", "CK"):
        k = ad.lower(); d = os.path.join(DESTEK, ad); m = tanim(ad); print("\n==", ad)
        if m: j = json.load(open(m, encoding="utf-8")); print("  Claude'da  ", j["version"], j["server"]["type"], j["server"]["mcp_config"]["command"])
        else: print("  Claude'da   yok")
        if not os.path.isdir(d): print("  veri klasörü yok"); continue
        for f in sorted(os.listdir(d)):
            y = os.path.join(d, f)
            if os.path.isdir(y): print("  %-40s klasör, %.1f MB" % (f, sum(os.path.getsize(os.path.join(a, x)) for a, _, b in os.walk(y) for x in b if os.path.isfile(os.path.join(a, x))) / 2**20))
            else: print("  %-40s %d bayt" % (f, os.path.getsize(y)))
        try: print("  uygulama    ", re.search(r'^SURUM="([^"]+)"', open(os.path.join(d, "uygulama", k + "_mcp.py"), encoding="utf-8").read(), re.M).group(1))
        except (OSError, AttributeError): pass
    for ad, y in (("Codex", ".codex/config.toml"), ("Antigravity", ".gemini/config/mcp_config.json"), ("Claude ayar", "Library/Application Support/Claude/claude_desktop_config.json")):
        p = os.path.join(EV, *y.split("/"))
        if os.path.isfile(p): v = open(p, encoding="utf-8").read(); print("\n%-12s chh %s, ck %s" % (ad, "var" if "chh-extension" in v else "yok", "var" if "ck-extension" in v else "yok"), end="")
        else: print("\n%-12s dosya yok" % ad, end="")
    print()
def ortam(ek=None):
    """Claude'un verdiğinden de sade bir ortam: PATH'te yalnız sistemin klasörleri var, bilgisayardaki başka Python işe karışamaz."""
    e = {x: os.environ[x] for x in ("HOME", "TMPDIR", "SYSTEMROOT", "TEMP", "CHH_DB", "CK_DB") if x in os.environ}
    e["PATH"] = "/usr/bin:/bin"; e["HD_GUNCELLEME_ADRESI"] = "file:///yok/surum.json"; e.update(ek or {}); return e
class Sunucu:
    def __init__(s, komut, ort): s.p = subprocess.Popen(komut, env=ort, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); s.n = 0
    def yolla(s, m): s.p.stdin.write((json.dumps(m) + "\n").encode()); s.p.stdin.flush()
    def sor(s, yontem, par=None):
        s.n += 1; s.yolla({"jsonrpc": "2.0", "id": s.n, "method": yontem, "params": par or {}})
        while True:
            l = s.p.stdout.readline()
            if not l: raise RuntimeError("sunucu kapandı (kod %s)" % s.p.wait(10))
            m = json.loads(l.decode("utf-8"))
            if m.get("id") == s.n: return m
    def ac(s):
        r = s.sor("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "deneme", "version": "1"}}); s.yolla({"jsonrpc": "2.0", "method": "notifications/initialized"}); return r["result"]["serverInfo"]
    def kapat(s):
        s.p.stdin.close()
        try: s.p.wait(15)
        except subprocess.TimeoutExpired: s.p.kill()
def araclar(ad, py=None, sunucu=None):
    k = ad.lower()
    if py: komut = [py, "-I", "-X", "utf8", sunucu]
    else:
        m = tanim(ad)
        if not m: print("HATA: %s uzantısı Claude'da yüklü değil" % ad); return 1
        c = json.load(open(m, encoding="utf-8"))["server"]["mcp_config"]; komut = [c["command"]] + [a.replace("${__dirname}", os.path.dirname(m)) for a in c["args"]]
        kontrol("Claude uzantının kendi Python'ını çalıştırıyor", c["command"] == os.path.join(DESTEK, ad, "python", "bin", "python3.13"), c["command"])
    t = time.time(); s = Sunucu(komut, ortam()); b = s.ac(); n = len(s.sor("tools/list")["result"]["tools"]); kontrol("sunucu açıldı, 18 araç", n == 18, "%s, %d araç, %.1f sn" % (b, n, time.time() - t)); son = {}
    rid = lambda: int(re.search(r'"ravi_id"\s*:\s*(\d+)', son["ravi_ara"]).group(1))
    for a, arg in (("durum", {}), ("kitaplar", {}), ("ravi_ara", {"ad": "الزهري"}), ("ravi_bilgi", lambda: {"ravi_id": rid()}), ("hoca_talebe", lambda: {"ravi_id": rid(), "yon": "hocalar"}), ("cerh_tadil", lambda: {"ravi_id": rid()}),
                   ("metin_ara", {"ifade": "إنما الأعمال"}), ("alinti_denetle", {"ifade": "إنما الأعمال بالنيات"}), ("konular", {}), ("sema", {})):
        t = time.time()
        try:
            r = s.sor("tools/call", {"name": k + "_" + a, "arguments": arg() if callable(arg) else arg}); m = r.get("result", {}).get("content", [{}])[0].get("text", ""); son[a] = m
            iyi = bool(m) and not r.get("error") and not r["result"].get("isError") and not m.lstrip().startswith("HATA") and '"hata"' not in m[:200] and (a != "durum" or "hazir" in m)
            kontrol("araç " + a, iyi, "%.1f sn, %d harf" % (time.time() - t, len(m)) + ("" if iyi else ": " + (m or str(r))[:300]))
        except Exception as e: kontrol("araç " + a, False, repr(e)[:300])
    s.kapat()
def guncelleme(ad, eski, yeni, surum):
    k = ad.lower(); T = os.path.realpath(tempfile.mkdtemp(prefix="hd-guncelleme-")); des = os.path.join(T, "Library", "Application Support"); cl = os.path.join(des, "Claude", "Claude Extensions", "local.mcpb.x.%s-extension" % k); veri = os.path.join(des, ad)
    os.makedirs(cl); os.makedirs(veri); open(os.path.join(veri, "kaldirildi"), "w").close()      # sunucu veritabanı hazırlamaya kalkışmasın
    def paket(z): z = zipfile.ZipFile(z); return zipfile.ZipFile(io.BytesIO(z.read(next(n for n in z.namelist() if n.endswith("/Dosyalar/%s-Extension.mcpb" % ad) and "/Contents/" not in n))))
    duz = lambda p: {n: p.read(n) for n in p.namelist() if not n.endswith("/") and "/" not in n}
    e, y = duz(paket(eski)), duz(paket(yeni)); v = open(yeni, "rb").read(); sj = os.path.join(T, "surum.json"); uri = lambda p: pathlib.Path(os.path.abspath(p)).as_uri()
    json.dump({k: {"surum": surum, "zip": uri(yeni), "sha256": hashlib.sha256(v).hexdigest(), "boyut": len(v)}}, open(sj, "w"))
    ort = {x: os.environ[x] for x in ("SYSTEMROOT", "SYSTEMDRIVE") if x in os.environ}; ort.update(HOME=T, USERPROFILE=T, TMPDIR=T, TEMP=T, PATH="/usr/bin:/bin", HD_GUNCELLEME_ADRESI=uri(sj), PYTHONUTF8="1")
    if os.name == "nt": ort.update(APPDATA=des, LOCALAPPDATA=des)
    kod = "import sys,json,os; sys.path.insert(0,sys.argv[1]); import guncelle as g; h=g.hedefler(sys.argv[2],sys.argv[3]); assert h and all(os.path.realpath(x).startswith(sys.argv[4]) for x in h),h; print(json.dumps([h,g.guncelle(sys.argv[2],sys.argv[3])]))"
    def yaz(d):
        for n, b in d.items(): open(os.path.join(cl, n), "wb").write(b)
    def calistir(): return subprocess.run([sys.executable, "-B", "-c", kod, cl, k, veri, T], env=ort, capture_output=True, text=True, encoding="utf-8", timeout=120)
    yaz(e); r = calistir(); kontrol("eski sürüm kendini güncelledi", r.returncode == 0 and json.loads(r.stdout.splitlines()[-1])[1] == [surum, []], (r.stdout + r.stderr).strip()[-300:] if r.returncode else "")
    kontrol("dosyalar yeni paketle aynı", all(open(os.path.join(cl, n), "rb").read() == b for n, b in y.items()))
    s = Sunucu([sys.executable, "-B", os.path.join(cl, k + "_mcp.py")], dict(ort)); b = s.ac(); n = len(s.sor("tools/list")["result"]["tools"]); s.kapat(); kontrol("yeni sunucu açılıyor", b["version"] == surum and n == 18, "%s, %d araç" % (b, n))
    m = json.loads(y["manifest.json"]); m["version"] = "0.0.1"; m["server"]["type"] = "binary"; m["server"]["mcp_config"]["command"] = os.path.join(veri, "python", "bin", "python3.13"); m["server"]["mcp_config"].pop("platform_overrides", None); yaz(dict(y, **{"manifest.json": json.dumps(m).encode()}))
    r = calistir(); j = json.load(open(os.path.join(cl, "manifest.json"), encoding="utf-8")); kontrol("güncelleme uzantının kendi Python'ını koruyor", r.returncode == 0 and j["version"] == surum and j["server"] == m["server"], r.stderr[-300:])
    print("geçici klasör:", T)
if __name__ == "__main__":
    a = sys.argv[1:]
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
    if a[:1] == ["durum"]: durum()
    elif a[:1] == ["araclar"] and len(a) in (2, 4): araclar(*a[1:]); print("HATA SAYISI", hata)
    elif a[:1] == ["guncelleme"] and len(a) == 5: guncelleme(*a[1:]); print("HATA SAYISI", hata)
    else: print(__doc__); sys.exit(2)
    sys.exit(1 if hata else 0)
