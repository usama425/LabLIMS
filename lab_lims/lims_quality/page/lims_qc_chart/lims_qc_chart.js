frappe.pages["lims-qc-chart"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("QC Chart"), single_column: true });
	wrapper.qc = new lab_lims.QCChart(page);
};

frappe.pages["lims-qc-chart"].on_page_show = (wrapper) => {
	const opts = frappe.route_options || {};
	frappe.route_options = null;
	if (opts.material && wrapper.qc) wrapper.qc.material.set_value(opts.material);
};

lab_lims.QCChart = class QCChart {
	constructor(page) {
		this.page = page;
		this.material = page.add_field({ fieldname: "material", label: __("QC Material"), fieldtype: "Link", options: "LIMS QC Material", change: () => this.load() });
		this.limit = page.add_field({ fieldname: "limit", label: __("Last Runs"), fieldtype: "Int", default: 30, change: () => this.load() });
		page.set_primary_action(__("New QC Run"), () => frappe.new_doc("LIMS QC Run", { material: this.material.get_value() }), "add");
		this.$root = $(`<div><div class="lims-chart"></div><div class="lims-stats"></div></div>`).appendTo(page.main);
	}

	load() {
		const material = this.material.get_value();
		if (!material) return;
		lab_lims.call("qc_chart", { material, limit: this.limit.get_value() || 30 }).then((d) => this.render(d));
	}

	render(d) {
		const e = lab_lims.e;
		const labels = d.runs.map((r) => frappe.datetime.str_to_user(r.run_time).slice(0, 16));
		const line = (k) => ({ name: k === 0 ? __("Mean") : `${k > 0 ? "+" : ""}${k} SD`, chartType: "line", values: labels.map(() => d.lines[k]) });
		this.$root.find(".lims-chart").empty();
		if (!d.runs.length) {
			this.$root.find(".lims-chart").html(`<div class="lims-empty">${__("No QC runs yet.")}</div>`);
		} else {
			new frappe.Chart(this.$root.find(".lims-chart")[0], {
				title: `${d.material} · ${d.analyte} · ${__(d.level)}${d.lot ? " · " + __("lot {0}", [d.lot]) : ""}`,
				type: "axis-mixed",
				height: 320,
				data: { labels, datasets: [{ name: __("Value"), chartType: "line", values: d.runs.map((r) => r.value) }, line(3), line(2), line(0), line(-2), line(-3)] },
				colors: ["#7c3aed", "#dc2626", "#f59e0b", "#16a34a", "#f59e0b", "#dc2626"],
				lineOptions: { dotSize: 5, hideDots: 0 },
			});
		}
		const s = d.stats;
		const bad = d.runs.filter((r) => r.qc_status !== "Accepted");
		this.$root.find(".lims-stats").html(`
			<div class="lims-kpis" style="display:flex; gap:12px; margin:12px 0;">
				${lab_lims.kpi(__("Runs"), s.n, "blue")}
				${lab_lims.kpi(__("Mean"), s.mean == null ? "—" : s.mean, "purple")}
				${lab_lims.kpi(__("SD"), s.sd == null ? "—" : s.sd, "orange")}
				${lab_lims.kpi(__("CV %"), s.cv == null ? "—" : s.cv, "green")}
				${lab_lims.kpi(__("Bias %"), d.bias == null ? "—" : d.bias, "red")}
			</div>
			<p class="lims-chart-note">${__("Target {0} ± {1}", [d.target_mean, d.target_sd])}</p>
			${lab_lims.table(
				[
					{ label: __("Run"), html: (r) => lab_lims.link("LIMS QC Run", r.name) },
					{ label: __("Time"), html: (r) => e(frappe.datetime.str_to_user(r.run_time)) },
					{ label: __("Value"), field: "value", num: true },
					{ label: __("z"), field: "z_score", num: true },
					{ label: __("Status"), html: (r) => lab_lims.pill(r.qc_status) },
					{ label: __("Rules"), field: "violations" },
				],
				bad,
				__("Every run in this window was accepted.")
			)}
		`);
	}
};
