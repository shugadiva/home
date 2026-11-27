// Собирает home.dat: src/home.json + каталог UI (Workspace/Design/ui-catalog/catalog.json), шифрует ключом трекера.
// Ключ тот же, что у трекера: пароль ../tracker/.password, соль и число итераций из ../tracker/enc/meta.json.
// Поэтому в браузере, где трекер уже открывали, хаб открывается без пароля (ключ лежит в localStorage "tracker-key").
// Если сменить пароль трекера, пересобрать и трекер (node tools/encrypt.mjs), и хаб.
// Запуск: node tools/build.mjs
import { pbkdf2Sync, randomBytes, createCipheriv } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const tracker = join(root, "..", "tracker");
const catalogPath = "C:/Users/pakay/OneDrive/Desktop/Main/Workspace/Design/ui-catalog/catalog.json";

const meta = JSON.parse(readFileSync(join(tracker, "enc", "meta.json"), "utf8"));
const pass = readFileSync(join(tracker, ".password"), "utf8").trim();
const key = pbkdf2Sync(pass, Buffer.from(meta.salt, "base64"), meta.iter, 32, "sha256");

const home = JSON.parse(readFileSync(join(root, "src", "home.json"), "utf8"));
home.catalog = JSON.parse(readFileSync(catalogPath, "utf8"));
home.built = new Date().toISOString().slice(0, 10);

const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", key, iv);
const data = Buffer.concat([iv, c.update(Buffer.from(JSON.stringify(home))), c.final(), c.getAuthTag()]);
writeFileSync(join(root, "home.dat"), data.toString("base64"));
console.log("home.dat ok,", home.catalog.items.length, "в каталоге");
