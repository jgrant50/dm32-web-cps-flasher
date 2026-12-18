// SPDX-License-Identifier: MIT
// Navy skin: groups the codeplug editor's section tabs under headers (Channels, Digital, Analog, Radio) and gives
// each an icon. The editor rebuilds its tab buttons on every refresh, so this re-applies after each rebuild.
// Classic script, no imports: the offline bundle inlines it as is.
(function () {
	"use strict";
	const editor = document.getElementById("editor");
	if (!editor) return;
	let dict = {};
	try { dict = JSON.parse(document.getElementById("i18n").textContent); } catch (e) { /* no labels: leave the tabs alone */ }
	const keyByLabel = {};
	for (const k of Object.keys(dict)) {
		const m = /^editor\.tab\.(\w+)$/.exec(k);
		if (m && m[1] !== "general") keyByLabel[dict[k]] = m[1];
	}
	const es = (document.documentElement.lang || "").startsWith("es");
	const GROUPS = [
		[es ? "Canales" : "Channels", ["channels", "zones"]],
		[es ? "Digital" : "Digital", ["contacts", "rxLists", "systems", "iddb"]],
		[es ? "Analógico" : "Analog", ["dtmfContacts"]],
		[es ? "Radio" : "Radio", ["radio", "aprs", "problems"]],
	];
	const P = {
		channels: '<path d="M6 4h8M6 8h8M6 12h8"/><circle cx="2.5" cy="4" r=".9"/><circle cx="2.5" cy="8" r=".9"/><circle cx="2.5" cy="12" r=".9"/>',
		zones: '<rect x="1.5" y="1.5" width="5" height="5" rx="1"/><rect x="9.5" y="1.5" width="5" height="5" rx="1"/><rect x="1.5" y="9.5" width="5" height="5" rx="1"/><rect x="9.5" y="9.5" width="5" height="5" rx="1"/>',
		contacts: '<circle cx="8" cy="5" r="3"/><path d="M2.5 14.5c.6-2.8 2.8-4.5 5.5-4.5s4.9 1.7 5.5 4.5"/>',
		rxLists: '<circle cx="5.5" cy="5.5" r="2.5"/><circle cx="11.5" cy="6" r="2"/><path d="M1 14c.4-2.4 2.2-4 4.5-4s4.1 1.6 4.5 4M10.5 10.2c2.1-.4 4 .9 4.5 3.3"/>',
		systems: '<rect x="5.5" y="1.5" width="5" height="4" rx="1"/><rect x="1" y="10.5" width="5" height="4" rx="1"/><rect x="10" y="10.5" width="5" height="4" rx="1"/><path d="M8 5.5v2.5M3.5 10.5V8h9v2.5"/>',
		iddb: '<ellipse cx="8" cy="3.5" rx="5.5" ry="2"/><path d="M2.5 3.5v9c0 1.1 2.5 2 5.5 2s5.5-.9 5.5-2v-9M2.5 8c0 1.1 2.5 2 5.5 2s5.5-.9 5.5-2"/>',
		dtmfContacts: '<circle cx="4" cy="3" r=".9"/><circle cx="8" cy="3" r=".9"/><circle cx="12" cy="3" r=".9"/><circle cx="4" cy="7" r=".9"/><circle cx="8" cy="7" r=".9"/><circle cx="12" cy="7" r=".9"/><circle cx="4" cy="11" r=".9"/><circle cx="8" cy="11" r=".9"/><circle cx="12" cy="11" r=".9"/><circle cx="8" cy="14.5" r=".9"/>',
		radio: '<path d="M2 4h7M12 4h2M2 12h2M7 12h7M2 8h3M8 8h6"/><circle cx="10.5" cy="4" r="1.5"/><circle cx="5.5" cy="12" r="1.5"/><circle cx="6.5" cy="8" r="1.5"/>',
		aprs: '<path d="M8 15s5-4.6 5-8.5a5 5 0 0 0-10 0C3 10.4 8 15 8 15z"/><circle cx="8" cy="6.5" r="1.8"/>',
		problems: '<path d="M8 1.8 15 14H1z"/><path d="M8 6.2v3.6M8 11.9v.1"/>',
	};
	const icon = (k) => '<svg class="ed-ico" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + (P[k] || "") + "</svg>";

	let busy = false;
	function decorate(tabs) {
		if (busy || tabs.querySelector(":scope > .ed-group-label")) return;
		const byKey = {};
		for (const b of tabs.querySelectorAll(":scope > button")) {
			const label = (b.firstChild && b.firstChild.nodeType === 3 ? b.firstChild.textContent : "").trim();
			const k = keyByLabel[label];
			if (!k) return;	// a tab this script does not know: keep the editor's own layout
			byKey[k] = b;
		}
		busy = true;
		const out = [];
		for (const [name, keys] of GROUPS) {
			const here = keys.filter((k) => byKey[k]);
			if (!here.length) continue;
			const h = document.createElement("div");
			h.className = "ed-group-label";
			h.setAttribute("aria-hidden", "true");
			h.textContent = name;
			out.push(h);
			for (const k of here) {
				const b = byKey[k];
				b.dataset.tab = k;
				if (!b.querySelector(".ed-ico")) b.insertAdjacentHTML("afterbegin", icon(k));
				const t = b.childNodes[1];
				if (t && t.nodeType === 3) {
					const s = document.createElement("span");
					s.className = "ed-tab-name";
					s.textContent = t.textContent;
					t.replaceWith(s);
				}
				out.push(b);
				delete byKey[k];
			}
		}
		for (const b of Object.values(byKey)) out.push(b);	// anything ungrouped stays, at the end
		tabs.replaceChildren(...out);
		tabs.classList.add("ed-grouped");
		busy = false;
	}

	let watched = null;
	const tabObserver = new MutationObserver(() => watched && decorate(watched));
	function attach() {
		const tabs = editor.querySelector(".ed-tabs");
		if (!tabs || tabs === watched) return;
		watched = tabs;
		tabObserver.disconnect();
		tabObserver.observe(tabs, { childList: true });
		decorate(tabs);
	}
	new MutationObserver(attach).observe(editor, { childList: true, subtree: true });
	attach();
})();
