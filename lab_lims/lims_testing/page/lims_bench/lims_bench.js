frappe.pages["lims-bench"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Bench"), single_column: true });
	wrapper.bench = new lab_lims.Bench(page);
};

frappe.pages["lims-bench"].on_page_show = (wrapper) => {
	const b = wrapper.bench;
	if (!b) return;
	const opts = frappe.route_options || {};
	frappe.route_options = null;
	if (opts.worklist) b.worklist.set_value(opts.worklist);
	b.load();
};

lab_lims.Bench = class Bench {
	constructor(page) {
		this.page = page;
		this.department = page.add_field({ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "LIMS Department", change: () => this.load() });
		this.status = page.add_field({
			fieldname: "status",
			label: __("Show"),
			fieldtype: "Select",
			options: ["Open", "To Verify", "To Authorise"].map((v) => ({ value: v, label: __(v) })),
			default: "Open",
			change: () => this.load(),
		});
		this.worklist = page.add_field({ fieldname: "worklist", label: __("Worklist"), fieldtype: "Link", options: "LIMS Worklist", change: () => this.load() });
		this.instrument = page.add_field({ fieldname: "instrument", label: __("Instrument"), fieldtype: "Link", options: "LIMS Instrument" });
		page.set_primary_action(__("Verify Selected"), () => this.bulk("verify_many"));
		page.add_inner_button(__("Authorise Selected"), () => this.bulk("authorise_many"));
		page.add_inner_button(__("Refresh"), () => this.load());
		this.$root = $(`<div class="lims-bench"></div>`).appendTo(page.main);
	}

	load() {
		lab_lims
			.call("bench", { department: this.department.get_value() || null, worklist: this.worklist.get_value() || null, status: this.status.get_value() || "Open" })
			.then((d) => {
				this.data = d;
				this.render();
			});
	}

	render() {
		const e = lab_lims.e;
		const rows = this.data.results;
		if (!rows.length) return this.$root.html(`<div class="lims-empty">${__("Nothing waiting here.")}</div>`);
		const html = rows
			.map((r) => {
				const editable = ["Pending", "Entered", "Amended"].includes(r.status);
				const values = r.values
					.map((v) => {
						const opts = this.data.options[v.analyte];
						let input;
						if (!editable || v.result_type === "Calculated") input = `<b>${e(v.value || "")}</b>`;
						else if (opts && opts.length) input = `<select class="lims-val" data-a="${e(v.analyte)}"><option></option>${opts.map((o) => `<option ${o === v.value ? "selected" : ""}>${e(o)}</option>`).join("")}</select>`;
						else input = `<input class="lims-val" data-a="${e(v.analyte)}" value="${e(v.value || "")}">`;
						return `<div style="margin:2px 0">${e(v.analyte_name)}: ${input} ${e(v.unit || "")}${lab_lims.flag(v.flag)} <span class="lims-range">${e(v.reference || "")}${v.delta_pct ? " · Δ " + e(v.delta_pct) + "%" : ""}${v.previous ? " · " + __("prev {0}", [e(v.previous)]) : ""}</span></div>`;
					})
					.join("");
				const actions = [];
				if (editable) actions.push(`<button class="btn btn-xs btn-default lims-save" data-r="${e(r.name)}">${__("Save")}</button>`, `<button class="btn btn-xs btn-primary lims-enter" data-r="${e(r.name)}">${__("Save and Submit")}</button>`);
				if (r.has_critical && !r.critical_notified_to) actions.push(`<button class="btn btn-xs btn-danger lims-call" data-r="${e(r.name)}">${__("Record Call")}</button>`);
				return `<tr data-r="${e(r.name)}">
					<td><input type="checkbox" class="lims-pick" data-r="${e(r.name)}" ${["Entered", "Amended", "Verified"].includes(r.status) ? "" : "disabled"}></td>
					<td>${lab_lims.link("LIMS Result", r.name)}<div>${lab_lims.pill(r.status)} ${r.priority && r.priority !== "Routine" ? lab_lims.pill(r.priority, "red") : ""}</div><div class="text-muted">${e(r.sample || "")}</div></td>
					<td><b>${e(r.patient_name)}</b><div class="text-muted">${e(r.sex || "")} ${r.age_years ? Math.floor(r.age_years) + "y" : ""}</div><div class="text-muted">${e(r.test)}</div>${r.tat_status ? lab_lims.pill(r.tat_status) : ""}</td>
					<td>${values}</td>
					<td>${actions.join(" ")}</td>
				</tr>`;
			})
			.join("");
		this.$root.html(`<table><thead><tr><th></th><th>${__("Result")}</th><th>${__("Patient / Test")}</th><th>${__("Values")}</th><th></th></tr></thead><tbody>${html}</tbody></table>`);
		this.$root.find(".lims-save").on("click", (ev) => this.save($(ev.currentTarget).data("r"), 0));
		this.$root.find(".lims-enter").on("click", (ev) => this.save($(ev.currentTarget).data("r"), 1));
		this.$root.find(".lims-call").on("click", (ev) => {
			const name = $(ev.currentTarget).data("r");
			frappe.prompt({ fieldname: "told_to", fieldtype: "Data", label: __("Told to (name and role)"), reqd: 1 }, (v) =>
				lab_lims.doc_call("LIMS Result", name, "record_critical_call", v).then(() => this.load())
			, __("Critical Value Call"));
		});
	}

	values_of(name) {
		const out = {};
		this.$root.find(`tr[data-r="${name}"] .lims-val`).each((_i, el) => (out[$(el).data("a")] = $(el).val()));
		return out;
	}

	save(name, submit) {
		lab_lims
			.call("save_result", { result: name, values: JSON.stringify(this.values_of(name)), instrument: this.instrument.get_value() || null, submit })
			.then((r) => {
				frappe.show_alert({ message: r.has_critical ? __("Saved: critical value, call the requester") : __("Saved"), indicator: r.has_critical ? "red" : "green" });
				this.load();
			});
	}

	bulk(method) {
		const names = this.$root.find(".lims-pick:checked").map((_i, el) => $(el).data("r")).get();
		if (!names.length) return frappe.msgprint(__("Tick the results first."));
		const run = (extra) =>
			lab_lims.call(method, Object.assign({ names: JSON.stringify(names) }, extra || {})).then((r) => {
				if (r.failed.length) frappe.msgprint(r.failed.map((f) => `${lab_lims.e(f.name)}: ${lab_lims.e(f.error)}`).join("<br>"), __("Not done"));
				frappe.show_alert({ message: __("{0} done", [r.done.length]), indicator: "green" });
				this.load();
			});
		run();
	}
};
