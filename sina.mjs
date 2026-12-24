// Müstedrek'in Mac kurulumunu gerçek bir Mac oturumunda dener: node sina.mjs <açılmış paket klasörü> <çıktı klasörü>
// Pencereler Chromium'un hata ayıklama kapısından (CDP) gerçek fare olaylarıyla kullanılır; ek paket gerekmez.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync, spawnSync } from "node:child_process";

const [PAKET, CIKTI] = process.argv.slice(2).map((p) => path.resolve(p));
const AD = "Müstedrek";
const VERI = path.join(os.homedir(), "Library/Application Support/SamileKitapEkle");
const SAMILE = path.join(os.homedir(), "Library/Application Support/Shamela");
const PLIST = path.join(os.homedir(), "Library/LaunchAgents/com.mustafakalfa.samilekitapekle.bekci.plist");
const KURULU = `/Applications/${AD}.app`;
const KISAYOL = path.join(os.homedir(), "Desktop", AD);
const MIMARI = os.arch() === "arm64" ? "arm64" : "x64";
fs.mkdirSync(CIKTI, { recursive: true });

const bekle = (ms) => new Promise((r) => setTimeout(r, ms));
const calistir = (d, ...a) => { const r = spawnSync(d, a, { encoding: "utf8", timeout: 120000 }); return { kod: r.status, yazi: ((r.stdout || "") + (r.stderr || "")).trim() }; };
const varMi = (p) => { try { fs.lstatSync(p); return true; } catch { return false; } };
async function olana(is, sn, ad) {
  const son = Date.now() + sn * 1000;
  for (;;) {
    let v; try { v = await is(); } catch { v = null; }
    if (v) return v;
    if (Date.now() > son) throw new Error(`${sn} saniyede olmadı: ${ad}`);
    await bekle(300);
  }
}

const sonuclar = [];
async function sina(ad, is) {
  let gecti = true, not = "";
  try { not = (await is()) || ""; } catch (e) { gecti = false; not = String(e?.message || e); }
  sonuclar.push({ ad, gecti, not: String(not) });
  console.log(`${gecti ? "GEÇTİ " : "KALDI "} ${ad}${not ? "  — " + not : ""}`);
  if (!gecti) masaustu("hata-" + sonuclar.length);
  return gecti;
}
const olmali = (kosul, yazi) => { if (!kosul) throw new Error(yazi); };
const masaustu = (ad) => calistir("/usr/sbin/screencapture", "-x", path.join(CIKTI, ad + ".png"));

// ---- pencereye bağlanma
async function baglan(kapi, sayfa) {
  const h = await olana(async () => (await (await fetch(`http://127.0.0.1:${kapi}/json/list`)).json())
    .find((t) => t.type === "page" && t.url.includes(sayfa)), 90, sayfa + " penceresi");
  const ws = new WebSocket(h.webSocketDebuggerUrl);
  await new Promise((r, x) => { ws.onopen = r; ws.onerror = () => x(new Error("pencereye bağlanılamadı")); });
  let no = 0; const bekleyen = new Map(), hatalar = [];
  ws.onmessage = (m) => {
    const v = JSON.parse(m.data);
    if (v.id) { bekleyen.get(v.id)?.(v); bekleyen.delete(v.id); }
    else if (v.method === "Runtime.exceptionThrown") hatalar.push(v.params.exceptionDetails.exception?.description || v.params.exceptionDetails.text);
    else if (v.method === "Log.entryAdded" && v.params.entry.level === "error") hatalar.push(v.params.entry.text);
  };
  const cagir = (method, params = {}) => new Promise((r, x) => {
    const id = ++no, saat = setTimeout(() => { bekleyen.delete(id); x(new Error(method + " yanıt vermedi")); }, 30000);
    bekleyen.set(id, (v) => { clearTimeout(saat); v.error ? x(new Error(v.error.message)) : r(v.result); });
    ws.send(JSON.stringify({ id, method, params }));
  });
  await cagir("Runtime.enable"); await cagir("Log.enable");
  const js = async (expression) => {
    const r = await cagir("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
    return r.result.value;
  };
  return {
    js, hatalar,
    yazi: (s) => js(`document.querySelector(${JSON.stringify(s)}).textContent`),
    async tikla(s) {
      const k = await js(`(() => { const e = document.querySelector(${JSON.stringify(s)}), b = e.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
        const u = document.elementFromPoint(x, y); return { x, y, kapali: !!e.disabled, ustte: !!u && (e === u || e.contains(u)) }; })()`);
      olmali(!k.kapali, s + " düğmesi kapalı");
      olmali(k.ustte, s + " düğmesinin üstünü başka bir şey örtüyor");
      for (const type of ["mousePressed", "mouseReleased"]) await cagir("Input.dispatchMouseEvent", { type, x: k.x, y: k.y, button: "left", clickCount: 1 });
    },
    async goruntu(ad) { fs.writeFileSync(path.join(CIKTI, ad + ".png"), Buffer.from((await cagir("Page.captureScreenshot")).data, "base64")); },
    birak: () => ws.close(),
  };
}

// ---- paket
const kurulumApp = path.join(PAKET, "Müstedrek", "[MacOS] Müstedrek Kurulumu.app");
// Süreçler ps'ten okunur ve adlar NFC'ye çevrilir: macOS "ü" harfini süreç yolunda ayrışık (NFD) verebilir, pgrep o zaman eşleşmez.
const surecler = (bas) => calistir("/bin/ps", "-axww", "-o", "pid=,command=").yazi.split("\n").map((l) => l.trim().match(/^(\d+) (.*)$/))
  .filter((e) => e && e[2].normalize("NFC").startsWith(bas.normalize("NFC"))).map((e) => ({ pid: +e[1], komut: e[2] }));
const programSurecleri = () => surecler(`${KURULU}/Contents/MacOS/`);
const programAcik = () => programSurecleri().length > 0;
const oldur = (l) => { for (const s of l) try { process.kill(s.pid); } catch {} };
let kapi = 9300;
async function kurulumuAc() {
  kapi++;
  execFileSync("/usr/bin/open", ["-n", kurulumApp, "--args", `--remote-debugging-port=${kapi}`, "--remote-allow-origins=*"]);
  const p = await baglan(kapi, "kurulum-mac.html");
  await olana(() => p.js(`document.body.classList.contains("belir") && !document.querySelector(".k-acilis")`), 40, "açılış animasyonunun bitmesi");
  await p.tikla('#kDil [data-dil="tr"]');
  await bekle(600);
  return p;
}
async function kurulumuKapat(p) {
  // program tıklamanın yanıtını vermeden kapanabilir: yanıt beklenmez, sürecin bitmesine bakılır
  await Promise.race([p.tikla("#kKapat").catch(() => {}), bekle(3000)]); p.birak();
  await olana(() => !surecler(`${VERI}/kurulum/${AD}.app/Contents/MacOS/`).length, 20, "kurulum penceresinin kapanması");
}

console.log(`${MIMARI}, macOS ${calistir("/usr/bin/sw_vers", "-productVersion").yazi}`);

await sina("Paketin yapısı ve işlemci türleri", () => {
  olmali(varMi(kurulumApp), "kurulum uygulaması yok: " + kurulumApp);
  const kok = path.join(kurulumApp, "Contents/Resources/Dosyalar");
  const beklenen = { arm64: "arm64", x64: "x86_64" };
  for (const m of ["arm64", "x64"]) {
    const c = path.join(kok, m, AD + ".app/Contents");
    olmali(calistir("/usr/bin/plutil", "-lint", c + "/Info.plist").kod === 0, m + " Info.plist bozuk");
    const ana = calistir("/usr/bin/lipo", "-archs", c + "/MacOS/Samileye Kitap Ekle").yazi;
    olmali(ana === beklenen[m], `${m} programı ${ana} çıktı`);
    for (const y of ["samile-kopru", "samile-ocr"]) {
      const d = `${c}/Resources/motor/${y}`;
      fs.accessSync(d, fs.constants.X_OK);
      const a = calistir("/usr/bin/lipo", "-archs", d).yazi;
      olmali(a.includes(beklenen[m]), `${m} ${y}: ${a}`);
    }
  }
  return "sürüm " + calistir("/usr/bin/plutil", "-extract", "CFBundleShortVersionString", "raw", path.join(kok, MIMARI, AD + ".app/Contents/Info.plist")).yazi;
});

let p = null;
await sina("Kurulum penceresi açılıyor, Şâmile yokken Kur kapalı", async () => {
  p = await kurulumuAc();
  olmali(await p.js(`document.querySelector("#kKur").disabled`), "Kur açık kaldı");
  olmali(!(await p.js(`document.querySelector("#kSamile").hidden`)), "Şâmile klasörünü seç düğmesi görünmüyor");
  await p.goruntu("01-samile-yok"); masaustu("01-samile-yok-masaustu");
  return p.yazi("#kBilgi");
});
await sina("Parmak izi hesaplanıyor", async () => {
  const iz = await olana(async () => /^[0-9a-f]{64}$/.test(await p.yazi("#kIz")) && p.yazi("#kIz"), 20, "parmak izi");
  return iz;
});
await sina("Sonradan gelen Şâmile kendiliğinden bulunuyor", async () => {
  // taklit iskelet: samileMi() yalnız bu iki yola bakar
  fs.mkdirSync(path.join(SAMILE, "database"), { recursive: true });
  fs.mkdirSync(path.join(SAMILE, "app/mac", MIMARI === "arm64" ? "arm64" : "64", "bin/_internal"), { recursive: true });
  fs.writeFileSync(path.join(SAMILE, "database/master.db"), "");
  await olana(() => p.js(`!document.querySelector("#kKur").disabled`), 50, "Kur düğmesinin açılması");
  await p.goruntu("02-hazir");
  return p.yazi("#kBilgi");
});
await sina("Kur: kopyalama bitiyor", async () => {
  await p.tikla("#kKur");
  await bekle(1200); await p.goruntu("03-kuruluyor");
  await olana(async () => /Hazır/.test(await p.yazi("#kAdim")) || (await p.js(`document.querySelector("#kBilgi").classList.contains("kotu")`)), 180, "kurulumun bitmesi");
  await p.goruntu("04-kuruldu");
  olmali(/Hazır/.test(await p.yazi("#kAdim")), await p.yazi("#kBilgi"));
});
await sina("Uygulamalar klasörü, masaüstü kısayolu, imza", () => {
  olmali(varMi(KURULU + "/Contents/Info.plist"), KURULU + " yok");
  olmali(fs.readlinkSync(KISAYOL) === KURULU, "kısayol başka yeri gösteriyor");
  const i = calistir("/usr/bin/codesign", "--verify", "--deep", "--strict", KURULU);
  olmali(i.kod === 0, "imza: " + i.yazi);
  olmali(!varMi(KURULU + ".yeni") && !varMi(KURULU + ".eski"), "yarım kopya kalmış");
});
await sina("Program kendiliğinden açılıyor ve açık kalıyor", async () => {
  await olana(programAcik, 40, "programın açılması");
  await bekle(12000);
  olmali(programAcik(), "program açıldıktan sonra kapandı");
  masaustu("05-program-masaustu");
});
await sina("Kurulumun açık program araması (pgrep) eşleşiyor", () => {
  // kurulum-mac.js surecDeseni() ile aynı desen
  const desen = (y) => y.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "/Contents/MacOS/";
  const k = programSurecleri()[0]?.komut || "";
  const bicim = k.includes(AD.normalize("NFD")) ? "NFD" : k.includes(AD.normalize("NFC")) ? "NFC" : "?";
  const dene = (y, dil) => (spawnSync("/usr/bin/pgrep", ["-f", desen(y)], { env: dil ? { LC_ALL: dil } : {} }).status === 0 ? "evet" : "hayır");
  const not = `süreç yolu ${bicim}; NFC desen: ${dene(KURULU.normalize("NFC"))} (UTF-8 ortamda ${dene(KURULU.normalize("NFC"), "en_US.UTF-8")}); NFD desen: ${dene(KURULU.normalize("NFD"))} (UTF-8 ortamda ${dene(KURULU.normalize("NFD"), "en_US.UTF-8")})`;
  olmali(dene(KURULU.normalize("NFC")) === "evet", not);
  return not;
});
await sina("Arka plan koruması kayıtlı", async () => {
  await olana(() => varMi(PLIST), 15, "LaunchAgent dosyası");
  await olana(() => calistir("/bin/launchctl", "print", `gui/${os.userInfo().uid}/com.mustafakalfa.samilekitapekle.bekci`).kod === 0, 15, "launchd kaydı");
});
await sina("Kurulum penceresinin kapanması", () => kurulumuKapat(p));

await sina("Program penceresi, iki sekme, üç dil", async () => {
  oldur(programSurecleri());
  await olana(() => !programAcik(), 15, "programın kapanması");
  execFileSync("/usr/bin/open", ["-n", KURULU, "--args", "--remote-debugging-port=9290", "--remote-allow-origins=*"]);
  const u = await baglan(9290, "index.html");
  await bekle(4000);
  const diller = [];
  for (let i = 0; i < 3; i++) {
    const d = (await u.yazi("#dilDugme .simdi")).trim();
    diller.push(d);
    for (const s of ["ekle", "kitaplik"]) { await u.tikla(`[data-sekme="${s}"]`); await bekle(900); await u.goruntu(`06-program-${i + 1}-${s}`); }
    await u.tikla("#dilDugme"); await bekle(1200);
  }
  u.birak();
  olmali(new Set(diller).size === 3, "dil düğmesi üç dili dolaşmadı: " + diller.join(", "));
  olmali(!u.hatalar.length, "konsol hatası: " + u.hatalar.join(" | ").slice(0, 600));
  return diller.join(", ");
});

await sina("OCR yardımcısı (Apple Vision)", () => {
  const ocr = KURULU + "/Contents/Resources/motor/samile-ocr";
  const d = calistir(ocr, "diller").yazi;
  olmali(/ar-SA/.test(d), "Arapça yok: " + d.slice(0, 300));
  const tr = /tr-TR/.test(d);                               // macOS 15'in Vision'ında Türkçe yok, 26'da var
  const r = spawnSync(ocr, [], { input: `${tr ? "tr-TR" : "en-US"}\t${path.join(CIKTI, "04-kuruldu.png")}\n`, encoding: "utf8", timeout: 90000 });
  fs.writeFileSync(path.join(CIKTI, "ocr.json"), (r.stdout || "") + (r.stderr || ""));
  olmali(/kopyaland|masa|kapat|haz/i.test(r.stdout || ""), "kurulum penceresinin görüntüsünü okuyamadı: " + ((r.stdout || "") + (r.stderr || "")).slice(0, 300));
  return tr ? "Arapça ve Türkçe var" : "Arapça var, bu macOS'ta Türkçe yok (en-US ile okundu)";
});

await sina("Kaldır: program açıkken soruyor, sonra siliyor", async () => {
  olmali(programAcik(), "program açık değil");
  p = await kurulumuAc();
  await p.tikla("#kKaldir");
  await olana(() => p.js(`!document.querySelector("#kPerde").hidden`), 10, "onay kartı");
  await bekle(500); await p.goruntu("07-kaldir-onay");
  await p.tikla("#onayEvet");
  await olana(async () => /Kaldırıldı/.test(await p.yazi("#kAdim")) || (/açık/.test(await p.yazi("#onayBaslik")) && p.js(`!document.querySelector("#kPerde").hidden`)), 60, "program açık sorusu");
  if (/Kaldırıldı/.test(await p.yazi("#kAdim"))) { await p.goruntu("08-sormadan-kaldirdi"); throw new Error("açık programı fark etmedi, sormadan sildi"); }
  await bekle(500); await p.goruntu("08-program-acik");
  await p.tikla("#onayEvet");
  await olana(async () => /Kaldırıldı/.test(await p.yazi("#kAdim")), 60, "kaldırmanın bitmesi");
  await p.goruntu("09-kaldirildi");
});
await sina("Kaldırdıktan sonra artık yok, kitaplık yerinde", () => {
  const kalan = [KURULU, KISAYOL, PLIST].filter(varMi);
  olmali(!kalan.length, "kaldı: " + kalan.join(", "));
  olmali(!programAcik(), "program hâlâ çalışıyor");
  olmali(varMi(path.join(VERI, "ayar.json")) && varMi(path.join(VERI, "kitaplik")), "ayarlar ya da kitaplık silinmiş");
});
await sina("Kurulum penceresinin yedi durumu, üç dilde", () => {
  const exe = `${VERI}/kurulum/${AD}.app/Contents/MacOS/Samileye Kitap Ekle`;
  const eksik = [];
  for (const dil of ["tr", "en", "ar"]) for (const d of ["acilis", "samileyok", "kuruluyor", "bitti", "hata", "kaldir-onay", "kaldirildi"]) {
    const ekran = path.join(CIKTI, `10-${dil}-${d}.png`);
    calistir(exe, "--kurulum", `--deneme=${d}`, `--dil=${dil}`, `--ekran=${ekran}`);
    if (!varMi(ekran)) eksik.push(dil + "-" + d);
  }
  olmali(!eksik.length, "görüntü alınamadı: " + eksik.join(", "));
});
try { p?.birak(); } catch {}
oldur([...programSurecleri(), ...surecler(`${VERI}/kurulum/`)]);

// ---- çıktı
for (const ad of ["kurulum-hata.log", "ayar.json"]) if (varMi(path.join(VERI, ad))) fs.copyFileSync(path.join(VERI, ad), path.join(CIKTI, ad));
const cokme = path.join(os.homedir(), "Library/Logs/DiagnosticReports");
if (varMi(cokme)) for (const ad of fs.readdirSync(cokme)) if (/samile|kitap|kurulum/i.test(ad)) fs.copyFileSync(path.join(cokme, ad), path.join(CIKTI, "cokme-" + ad));
const kalan = sonuclar.filter((s) => !s.gecti).length;
const hucre = (t) => t.replace(/\|/g, "\\|").replace(/\s+/g, " ").slice(0, 300);
const ozet = `## ${MIMARI}: ${sonuclar.length - kalan}/${sonuclar.length} geçti\n\n| | Deneme | Not |\n|---|---|---|\n` + sonuclar.map((s) => `| ${s.gecti ? "✅" : "❌"} | ${s.ad} | ${hucre(s.not)} |`).join("\n") + "\n";
fs.writeFileSync(path.join(CIKTI, "ozet.md"), ozet);
if (process.env.GITHUB_STEP_SUMMARY) fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, ozet);
process.exit(kalan ? 1 : 0);
