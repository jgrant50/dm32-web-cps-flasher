// SPDX-License-Identifier: MIT
import assert from "node:assert/strict";
import test from "node:test";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { initialLanguage, languages, localizedRelease, matchesLanguage } from "../static/js/flasher/languages.js";
import { hasNoScreen } from "../static/js/flasher/radiotop.js";
import { verify } from "../static/js/flasher/manifest.js";
import { localBuildCommand, moduleOmissions, customFirmwareRelease } from "../static/js/flasher/custommodes.js";

const read = path => readFileSync(new URL("../" + path, import.meta.url));
const json = path => JSON.parse(read(path));
const codes = Object.keys(languages);
const packs = json("data/firmware-languages.json");
const { releases } = json("data/releases.json");
const { radios } = json("data/radios.json");

test("all localized images pass the same model, codec and memory checks as base releases", async () => {
	const fb = json("data/flash-boards.json");
	for (const base of releases) {
		const radio = radios.find(r => r.id === base.board);
		assert.ok(radio);
		if (hasNoScreen(radio)) {
			assert.equal(localizedRelease(base, null, packs), base);
			assert.equal(packs[base.sha256], undefined);
			continue;
		}
		const hashes = new Set();
		for (const code of codes) {
			const release = localizedRelease(base, code, packs, "../");
			assert.ok(release, [base.board, base.variant, code].join(" "));
			const m = json(release.manifest);
			const bytes = new Uint8Array(read(release.image));
			assert.equal(m.image.sha256, release.sha256);
			assert.equal(m.variant, base.variant);
			assert.equal(m.version, base.version);
			assert.ok(matchesLanguage(m, release));
			assert.equal(matchesLanguage({...m, language: "other"}, release), false);
			assert.equal(matchesLanguage({...m, base_sha256: "wrong"}, release), false);
			await verify(m, bytes, fb, radio.flash.board, radio.flash.fixed_options);
			hashes.add(release.sha256);
		}
		assert.equal(hashes.size, codes.length);
	}
});

test("no implicit fallback on missing packs or changed source releases", () => {
	const base = releases.find(r => r.board === "dm32");
	assert.equal(initialLanguage("es","ja"),"ja");
	assert.equal(initialLanguage("ko","xx"),"ko");
	assert.equal(initialLanguage("xx"),"en");
	for (const code of codes) {
		assert.equal(localizedRelease(base, code, {}), undefined);
		for (const key of ["version","board","sha256","variant"])
			assert.equal(localizedRelease({...base, [key]:"other"}, code, packs), undefined);
		assert.ok(localBuildCommand(new Set(["satellite"]),code).endsWith("--lang " + code + " --without satellite"));
	}
	assert.throws(() => localBuildCommand(new Set(), "bad"));
});

test("the custom picker reaches every mode combination in every language", () => {
	const dm32 = releases.filter(r => r.board === "dm32");
	for (const entry of dm32.filter(r => r.variant.startsWith("modes-"))) {
		const omitted = moduleOmissions(entry.off, entry.features);
		const selected = customFirmwareRelease(dm32, omitted);
		assert.equal(selected, entry);
		for (const code of codes) assert.equal(localizedRelease(selected, code, packs, "").language, code);
	}
});

test("the flasher page is English only", () => {
	// the site is English only: one flasher page, no language menu, no links to the Radtel installers
	const html = read("en/flash/index.html").toString();
	const messages = JSON.parse(html.match(/id="i18n">(.*?)<\/script>/)[1]);
	assert.ok(html.includes('<html lang="en"'));
	assert.ok(!html.includes("hreflang="));
	for (const [key, value] of Object.entries(messages)) assert.equal(typeof value, "string", key);
});

test("every legal DM32 digital-mode selection has a prebuilt image in each language", () => {
	const dm32 = releases.filter(r => r.board === "dm32");
	// Enumerate controls independently of the catalog. A missing preset must fail this test.
	let options = [new Set(["satellite"])];
	for (const mode of ["p25", "nxdn", "ysf", "m17", "dstar"])
		options = options.flatMap(off => [off, new Set([...off, mode])]);
	for (const off of options) {
		const selected = customFirmwareRelease(dm32, off);
		assert.ok(selected, "Missing combination omitting " + [...off]);
		for (const code of codes)
			assert.equal(localizedRelease(selected, code, packs, "")?.language, code, selected.variant + " " + code);
	}
});

test("the site offers only the DM-32", () => {
	assert.deepEqual(radios.map((r) => r.id), ["dm32"]);
	assert.deepEqual([...new Set(releases.map((r) => r.board))], ["dm32"]);
	assert.deepEqual([...new Set(Object.values(packs).map((p) => p.board))], ["dm32"]);
	const html = read("en/flash/index.html").toString();
	for (const other of ["DM-36", "DM-1701", "MD-UV390", "MD-9600", "MD-380", "RT-950", "RT-1000", "flash/rt950", "flash/rt1000"])
		assert.ok(!html.includes(other), other);
	const app = read("static/js/flasher/app.js").toString();
	assert.ok(!app.includes("rt950Card") && !app.includes("flash-dm36.json"));
});
