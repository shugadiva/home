// Собирает home.dat: src/home.json + каталог UI (Workspace/Design/ui-catalog/catalog.json), шифрует ключом трекера.
// Ключ тот же, что у трекера: пароль ../tracker/.password, соль и число итераций из ../tracker/enc/meta.json.
// Поэтому в браузере, где трекер уже открывали, хаб открывается без пароля (ключ лежит в localStorage "tracker-key").
// Если сменить пароль трекера, пересобрать и трекер (node tools/encrypt.mjs), и хаб.
// Расписание недели: tools/week.py (таблица планирования, ID в src/home.json) → src/week.json → home.week.
// Запуск: node tools/build.mjs
import { pbkdf2Sync, randomBytes, createCipheriv } from "node:crypto";
import { readFileSync, writeFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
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
// неделя из таблицы планирования: tools/week.py обновляет src/week.json; не вышло — берём прошлый
const wk = spawnSync("python", ["-I", join(root, "tools", "week.py")], { stdio: "inherit" });
if (wk.status !== 0) console.warn("неделя: таблица не скачалась, оставляю прошлую");
const weekPath = join(root, "src", "week.json");
if (existsSync(weekPath)) home.week = JSON.parse(readFileSync(weekPath, "utf8"));
home.built = new Date().toISOString().slice(0, 10);

const iv = randomBytes(12), c = createCipheriv("aes-256-gcm", key, iv);
const data = Buffer.concat([iv, c.update(Buffer.from(JSON.stringify(home))), c.final(), c.getAuthTag()]);
writeFileSync(join(root, "home.dat"), data.toString("base64"));
console.log("home.dat ok,", home.catalog.items.length, "в каталоге");
